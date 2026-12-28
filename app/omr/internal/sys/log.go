package sys

import (
	"bufio"
	"fmt"
	"io"
	"strings"
	"time"
)

//
// This file implements general logging functionality suitable for use across
// the entire application.
//

var logCache *RingBuffer[string]

func init() {
	logCache = NewRingBuffer[string](1 << 12)
}

type level int

const (
	levelMisc level = iota
	levelInfo
	levelDebug
	levelWarn
	levelError
)

func log(level level, msg string, args ...any) {

	t := time.Now().Local().Format("2006-01-02 15:04:05.000")

	s := strings.Builder{}
	s.WriteString(t)
	s.WriteString(" ")
	switch level {
	case levelMisc:
		s.WriteString("[LOG]   ")
	case levelInfo:
		s.WriteString("[INFO]  ")
	case levelDebug:
		s.WriteString("[DEBUG] ")
	case levelWarn:
		s.WriteString("[WARN]  ")
	case levelError:
		s.WriteString("[ERROR] ")
	}
	s.WriteString(msg)

	if len(args) == 1 {
		fmt.Fprintf(&s, " -- %v", args[0])
	}
	if len(args) >= 2 {
		for i := 0; i < len(args)-1; i += 2 {
			fmt.Fprintf(&s, " -- %v: %v", args[i], args[i+1])
		}
		if len(args)%2 == 1 {
			fmt.Fprintf(&s, " -- %v", args[len(args)-1])
		}
	}

	str := s.String()

	switch level {
	case levelMisc:
		fmt.Println(colorize(fgBrightBlack, str))
		logCache.Add(str)
	case levelInfo:
		fmt.Println(colorize(fgBrightCyan, str))
		logCache.Add(str)
	case levelDebug:
		fmt.Println(colorize(fgBrightBlue, str))
		logCache.Add(str)
	case levelWarn:
		fmt.Println(colorize(fgBrightYellow, str))
		logCache.Add(str)
	case levelError:
		fmt.Println(colorize(fgBrightRed, str))
		logCache.Add(str)
	}
}

// Writes a generic log to standard output and caches it in memory.
func Log(msg string, args ...any) { log(levelMisc, msg, args...) }

// Writes an info-level log to standard output and caches it in memory.
func Info(msg string, args ...any) { log(levelInfo, msg, args...) }

// Writes a debug-level log to standard output and caches it in memory.
func Debug(msg string, args ...any) { log(levelDebug, msg, args...) }

// Writes a warn-level log to standard output and caches it in memory.
func Warn(msg string, args ...any) { log(levelWarn, msg, args...) }

// Writes a error-level log to standard output and caches it in memory. Use
// this to log unexpected behavior.
func Error(msg string, args ...any) { log(levelError, msg, args...) }

// Writes up to n of the most recent logs (delimited by newlines) to the given
// writer.
func DumpLogs(w io.Writer, n int) {
	bw := bufio.NewWriter(w)
	for _, log := range logCache.Get(n) {
		bw.WriteString(log)
		bw.WriteString("\n")
	}
	bw.Flush()
}

// ANSI codes for the log colors.
const (
	fgBrightBlack  = "\u001B[90m"
	fgBrightRed    = "\u001B[91m"
	fgBrightYellow = "\u001B[93m"
	fgBrightBlue   = "\u001B[94m"
	fgBrightCyan   = "\u001B[96m"
	resetFg        = "\u001B[39m"
)

func colorize(color, s string) string { return color + s + resetFg }
