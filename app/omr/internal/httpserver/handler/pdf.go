package handler

import (
	"aperture/omr/internal/httpserver/dto"
	"aperture/omr/internal/pdf"
	"aperture/omr/internal/scanner"
	"aperture/omr/internal/sys"
	"errors"
	"fmt"
	"net/http"
	"strconv"
	"sync"
	"sync/atomic"

	"gocv.io/x/gocv"
)

// The maximum allowed size for a PDF file upload.
const maxPdfSize = 200 << 20     // 200 MB
const maxFileMemSize = 100 << 20 // 100 MB

func PostScanPdfSync(s ServerResources) http.HandlerFunc {
	fn := PostScanPdf(s)
	return func(w http.ResponseWriter, r *http.Request) {
		fn(w, r, nil)
	}
}

var inUse = sync.Mutex{}

func PostScanPdf(s ServerResources) JobHandlerFunc {
	return func(w http.ResponseWriter, r *http.Request, j JobResources) {

		//
		// We only permit one PDF operation at a time.
		//

		inUse.Lock()
		defer inUse.Unlock()

		//
		// Read and validate the body
		//

		defer sys.Tidy()
		defer r.Body.Close()

		r.Body = http.MaxBytesReader(w, r.Body, maxPdfSize)
		if err := r.ParseMultipartForm(maxFileMemSize); err != nil {

			var mbe *http.MaxBytesError
			if errors.As(err, &mbe) {
				dto.SendError(
					w,
					http.StatusRequestEntityTooLarge,
					dto.ErrContentTooLarge,
					fmt.Sprintf(
						"the attached pdf is larger than %.1fMB",
						float64(maxPdfSize)/(1024.0*1024.0),
					),
				)
				return
			}

			dto.SendError(
				w,
				http.StatusBadRequest,
				dto.ErrInvalidRequest,
				"invalid multipart form",
			)
			return
		}
		defer r.MultipartForm.RemoveAll()

		pTemplId := r.FormValue("preprocessingTemplate")
		if pTemplId == "" {
			dto.SendError(
				w,
				http.StatusBadRequest,
				dto.ErrInvalidRequest,
				"preprocessingTemplate is required",
			)
			return
		}

		dpiStr := r.FormValue("dpi")
		var explicitDpi int
		if dpiStr != "" {
			dpi, err := strconv.Atoi(dpiStr)
			if err != nil || dpi <= 0 {
				dto.SendError(
					w,
					http.StatusBadRequest,
					dto.ErrInvalidRequest,
					"dpi must be a positive integer",
				)
				return
			}
			explicitDpi = dpi
		}

		pdfFile, _, err := r.FormFile("pdf")
		if err != nil {
			dto.SendError(
				w,
				http.StatusBadRequest,
				dto.ErrInvalidRequest,
				err.Error(),
			)
			return
		}
		defer pdfFile.Close()

		//
		// Load the resources.
		//

		pTempl, err := s.LoadPreprocessingTemplate(pTemplId)
		if err != nil {
			dto.SendError(
				w,
				http.StatusNotFound,
				dto.ErrTemplateNotFound,
				err.Error(),
			)
			return
		}

		anchors, err := s.LoadAnchors(pTemplId)
		if err != nil {
			dto.SendError(
				w,
				http.StatusNotFound,
				dto.ErrMissingAnchor,
				err.Error(),
			)
			return
		}
		for i := range anchors {
			for j := range anchors[i] {
				defer anchors[i][j].Close()
			}
		}

		scannerTmpl, err := dto.AdaptScannerTemplate(pTempl, anchors)
		if err != nil {
			dto.SendError(
				w,
				http.StatusInternalServerError,
				dto.ErrInternal,
				err.Error(),
			)
			return
		}

		//
		// Pick the render DPI: an explicit request always wins, otherwise
		// fall back to the template's own calibration DPI so the service
		// stays correct even if a caller forgets to pass one, and only
		// fall back further to a fixed default for templates that predate
		// nativeDpi.
		//

		density := 300
		switch {
		case explicitDpi > 0:
			density = explicitDpi
		case pTempl.NativeDpi > 0:
			density = int(pTempl.NativeDpi + 0.5)
		}

		//
		// Start the PDF rendering.
		//

		pagesPerExam := len(pTempl.Pages)

		exams, nExams, err := pdf.RenderPageBlocks(
			pdfFile,
			uint(density),
			uint(pagesPerExam),
			0,
		)
		switch err {
		case nil:
			break
		case pdf.ErrMalformedPdf:
			dto.SendError(
				w,
				http.StatusBadRequest,
				dto.ErrMalformedPdf,
				err.Error(),
			)
			return
		case pdf.ErrPageCountMismatch:
			dto.SendError(
				w,
				http.StatusBadRequest,
				dto.ErrPageCountMismatch,
				err.Error(),
			)
			return
		default:
			dto.SendError(
				w,
				http.StatusInternalServerError,
				dto.ErrInternal,
				err.Error(),
			)
			return
		}

		SetNotes(j,
			fmt.Sprintf("rendering %d pages", nExams*uint(pagesPerExam)),
		)

		// Clean up the incoming file resources. These calls have already been
		// deferred, but that won't lead to any panics (the standard library
		// generally keeps close operations idempotent).
		r.MultipartForm.RemoveAll()
		pdfFile.Close()
		r.Body.Close()

		//
		// Process the exam scans as they're rendered.
		//

		scanIds, errorMsgs := scanExams(exams, nExams,
			func(exam *pdf.PageBlock) (string, error) {
				result, err := scanner.ScanExamMats(exam.Pages, scannerTmpl)
				if err != nil {
					return "", err
				}
				exam.Close()
				defer result.Close()

				pictures := make([]*gocv.Mat, pagesPerExam)
				binarized := make([]*gocv.Mat, pagesPerExam)
				for i := range result.Pages {
					binarized[i] = &result.Pages[i].Binary
					pictures[i] = &result.Pages[i].Picture
				}

				return s.SaveScan(binarized, pictures, pTemplId)
			},
			func(done float64) { SetProgress(j, done) },
		)

		//
		// Send the response.
		//

		results := dto.NewScanResult(scanIds, errorMsgs)

		switch {
		case len(results.ScanIds) == 0:
			// The PDF was well-formed, but none of the scanned exams passed
			// preprocessing.
			w.WriteHeader(http.StatusUnprocessableEntity)
			dto.SendJson(w, results.Errors)
			return
		case len(results.Errors) == 0:
			// All scans were successfully preprocessed.
			dto.SendJson(w, results)
		case len(results.Errors) != 0:
			// Some exams were preprocessed, others failed. We treat this the
			// same as the full-success case for now.
			dto.SendJson(w, results)
		}
	}
}

// Runs scan on every exam as it's rendered, a few at a time. The IDs and errors
// follow the PDF whatever order the exams arrive in, because the caller matches
// them to its pages. An exam that couldn't be scanned has an error and no ID.
func scanExams(
	exams <-chan pdf.PageBlock,
	nExams uint,
	scan func(*pdf.PageBlock) (string, error),
	setProgress func(done float64),
) ([]string, []*dto.ScanError) {
	scanIds := make([]string, nExams)
	errorMsgs := make([]*dto.ScanError, nExams)

	nDone := atomic.Uint32{}
	semaphore := make(chan struct{}, 4)

	wg := sync.WaitGroup{}
	for exam := range exams {
		// Waiting here also holds back the rendering, so a large PDF doesn't
		// pile up in memory.
		semaphore <- struct{}{}

		wg.Go(func() {
			defer func() {
				exam.Close()
				<-semaphore
				setProgress(float64(nDone.Add(1)) / float64(nExams))
			}()

			err := exam.Error
			var scanId string
			if err == nil {
				scanId, err = scan(&exam)
			}
			if err != nil {
				errorMsgs[exam.Index] = &dto.ScanError{
					From:  exam.From,
					Thru:  exam.Thru,
					Debug: err.Error(),
				}
				return
			}
			scanIds[exam.Index] = scanId
		})
	}
	wg.Wait()

	return scanIds, errorMsgs
}
