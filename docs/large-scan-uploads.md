# Large scan uploads

Most scans go to the backend in one request, `POST /api/scans/pdf`. That covers
anything up to 200,000,000 bytes. Bigger ones, up to the 195 MiB limit, go
straight to storage in 5 MiB pieces, so they never pass through the backend.

## How it works

1. The website asks for an upload session with `POST /api/scans/initiate`.
2. The backend opens a multipart upload in Garage and returns one pre-signed URL
   for each piece.
3. The website sends each piece to its URL with `PUT`, up to four at a time, and
   keeps the `ETag` header from each response.
4. The website calls `POST /api/scans/finalize-pdf` with the list of pieces.
5. The backend tells Garage to join them, saves the scan and starts reading the
   PDF in the background.

Both endpoints are for professors and admins only.

In development the pieces go to Garage's own port, 3900. On a server only the
website's port is open, so they go to `/aperture-storage/` on the website's
address, and nginx passes them on.

## Start the upload

`POST /api/scans/initiate`

```json
{
  "exam_id": "UUID",
  "exam_template_id": "UUID",
  "filename": "scans.pdf",
  "total_chunks": 39
}
```

39 pieces is the most it accepts. The response:

```json
{
  "upload_id": "string",
  "storage_path": "string",
  "urls": [{ "part_number": 1, "url": "https://..." }]
}
```

## Finish the upload

`POST /api/scans/finalize-pdf`

```json
{
  "upload_id": "string",
  "storage_path": "string",
  "exam_id": "UUID",
  "exam_template_id": "UUID",
  "parts": [
    { "PartNumber": 1, "ETag": "\"string\"" },
    { "PartNumber": 2, "ETag": "\"string\"" }
  ]
}
```

The response is the new scan. Its progress is at
`GET /api/scans/{scan_id}/job-status`.
