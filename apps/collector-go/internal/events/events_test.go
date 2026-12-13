package events_test

import (
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/mohamedazizsebihi/isoset-finale-project-/apps/collector-go/internal/events"
)

func TestDecode(t *testing.T) {
	tests := []struct {
		name   string
		body   string
		reason events.Reason // empty means valid
	}{
		{"valid", `{"type":"LoginFailed","occurred_at":"2026-12-13T10:00:00Z"}`, ""},
		// Format written by api-python (app/events.py): microseconds and a "Z" suffix.
		{"valid as sent by api-python", `{"type":"LoginSucceeded","occurred_at":"2026-12-13T10:00:00.123456Z"}`, ""},
		{"valid with offset and whitespace", " {\"type\":\"OrderCreated\",\"occurred_at\":\"2026-12-13T10:00:00+01:00\"}\n", ""},
		{"empty", ``, events.ReasonInvalidJSON},
		{"malformed", `{"type":`, events.ReasonInvalidJSON},
		{"not an object", `[]`, events.ReasonInvalidJSON},
		{"unknown field", `{"type":"LoginFailed","occurred_at":"2026-12-13T10:00:00Z","email":"a@b.c"}`, events.ReasonInvalidJSON},
		{"trailing data", `{"type":"LoginFailed","occurred_at":"2026-12-13T10:00:00Z"}{}`, events.ReasonInvalidJSON},
		{"unknown type", `{"type":"Nope","occurred_at":"2026-12-13T10:00:00Z"}`, events.ReasonInvalidType},
		{"missing type", `{"occurred_at":"2026-12-13T10:00:00Z"}`, events.ReasonInvalidType},
		{"missing timestamp", `{"type":"LoginFailed"}`, events.ReasonInvalidTimestamp},
		{"bad timestamp", `{"type":"LoginFailed","occurred_at":"yesterday"}`, events.ReasonInvalidTimestamp},
		{"timestamp without zone", `{"type":"LoginFailed","occurred_at":"2026-12-13T10:00:00"}`, events.ReasonInvalidTimestamp},
	}
	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			ev, err := events.Decode(strings.NewReader(tc.body))
			if tc.reason == "" {
				if err != nil {
					t.Fatalf("unexpected error: %v", err)
				}
				if !ev.Type.Valid() || ev.OccurredAt.IsZero() {
					t.Fatalf("incomplete event: %+v", ev)
				}
				return
			}
			var ve *events.Error
			if !errors.As(err, &ve) || ve.Reason != tc.reason {
				t.Fatalf("got %v, want reason %q", err, tc.reason)
			}
		})
	}
}

func TestDecodeTooLarge(t *testing.T) {
	rec := httptest.NewRecorder()
	r := http.MaxBytesReader(rec, readerOf(strings.Repeat(" ", 100)), 10)
	_, err := events.Decode(r)
	var ve *events.Error
	if !errors.As(err, &ve) || ve.Reason != events.ReasonTooLarge {
		t.Fatalf("got %v, want too_large", err)
	}
}

func readerOf(s string) *readCloser { return &readCloser{strings.NewReader(s)} }

type readCloser struct{ *strings.Reader }

func (readCloser) Close() error { return nil }
