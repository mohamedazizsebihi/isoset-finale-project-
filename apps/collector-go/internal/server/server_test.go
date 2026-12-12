package server_test

import (
	"context"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/mohamedazizsebihi/isoset-finale-project-/apps/collector-go/internal/server"
)

func newHandler() http.Handler {
	return server.New(slog.New(slog.DiscardHandler)).Handler()
}

func do(h http.Handler, method, path, contentType, body string) *httptest.ResponseRecorder {
	req := httptest.NewRequestWithContext(context.Background(), method, path, strings.NewReader(body))
	if contentType != "" {
		req.Header.Set("Content-Type", contentType)
	}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

func metrics(t *testing.T, h http.Handler) string {
	t.Helper()
	rec := do(h, http.MethodGet, "/metrics", "", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("/metrics status = %d", rec.Code)
	}
	return rec.Body.String()
}

func TestEventsAccepted(t *testing.T) {
	for _, typ := range []string{"LoginSucceeded", "LoginFailed", "OrderCreated"} {
		t.Run(typ, func(t *testing.T) {
			h := newHandler()
			body := `{"type":"` + typ + `","occurred_at":"2026-12-13T10:00:00Z"}`
			rec := do(h, http.MethodPost, "/events", "application/json; charset=utf-8", body)
			if rec.Code != http.StatusAccepted {
				t.Fatalf("status = %d, want 202", rec.Code)
			}
			want := `collector_events_total{type="` + typ + `"} 1`
			if m := metrics(t, h); !strings.Contains(m, want) {
				t.Fatalf("metrics missing %q", want)
			}
		})
	}
}

func TestEventsRejected(t *testing.T) {
	const valid = `{"type":"LoginFailed","occurred_at":"2026-12-13T10:00:00Z"}`
	tests := []struct {
		name        string
		method      string
		contentType string
		body        string
		status      int
		reason      string
	}{
		{"unknown type", "POST", "application/json", `{"type":"X","occurred_at":"2026-12-13T10:00:00Z"}`, 400, "invalid_type"},
		{"bad timestamp", "POST", "application/json", `{"type":"LoginFailed","occurred_at":"nope"}`, 400, "invalid_timestamp"},
		{"missing timestamp", "POST", "application/json", `{"type":"LoginFailed"}`, 400, "invalid_timestamp"},
		{"missing type", "POST", "application/json", `{"occurred_at":"2026-12-13T10:00:00Z"}`, 400, "invalid_type"},
		{"unknown field", "POST", "application/json", `{"type":"LoginFailed","occurred_at":"2026-12-13T10:00:00Z","ip":"1.2.3.4"}`, 400, "invalid_json"},
		{"trailing data", "POST", "application/json", valid + `{}`, 400, "invalid_json"},
		{"malformed", "POST", "application/json", `{"type"`, 400, "invalid_json"},
		{"empty body", "POST", "application/json", ``, 400, "invalid_json"},
		{"too large", "POST", "application/json", `{"type":"LoginFailed","occurred_at":"` + strings.Repeat("a", server.MaxBodyBytes) + `"}`, 413, "too_large"},
		{"wrong content type", "POST", "text/plain", valid, 415, "unsupported_media_type"},
		{"no content type", "POST", "", valid, 415, "unsupported_media_type"},
		{"wrong method", "GET", "", "", 405, "method_not_allowed"},
	}
	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			h := newHandler()
			rec := do(h, tc.method, "/events", tc.contentType, tc.body)
			if rec.Code != tc.status {
				t.Fatalf("status = %d, want %d", rec.Code, tc.status)
			}
			m := metrics(t, h)
			want := `collector_events_rejected_total{reason="` + tc.reason + `"} 1`
			if !strings.Contains(m, want) {
				t.Fatalf("metrics missing %q", want)
			}
			for _, typ := range []string{"LoginSucceeded", "LoginFailed", "OrderCreated"} {
				if !strings.Contains(m, `collector_events_total{type="`+typ+`"} 0`) {
					t.Fatalf("accepted counter for %s must stay 0", typ)
				}
			}
		})
	}
}

func TestMetricsPreInitialised(t *testing.T) {
	m := metrics(t, newHandler())
	for _, typ := range []string{"LoginSucceeded", "LoginFailed", "OrderCreated"} {
		if !strings.Contains(m, `collector_events_total{type="`+typ+`"} 0`) {
			t.Errorf("missing zero counter for %s", typ)
		}
	}
}

func TestRegistriesAreIsolated(t *testing.T) {
	a, b := newHandler(), newHandler()
	do(a, "POST", "/events", "application/json", `{"type":"LoginFailed","occurred_at":"2026-12-13T10:00:00Z"}`)
	if !strings.Contains(metrics(t, b), `collector_events_total{type="LoginFailed"} 0`) {
		t.Fatal("registries must not be shared")
	}
}

func TestHealthz(t *testing.T) {
	h := newHandler()
	rec := do(h, http.MethodGet, "/healthz", "", "")
	if rec.Code != http.StatusOK || rec.Body.String() != "ok" {
		t.Fatalf("got %d %q", rec.Code, rec.Body.String())
	}
	if rec := do(h, http.MethodPost, "/healthz", "", ""); rec.Code != http.StatusMethodNotAllowed {
		t.Fatalf("POST /healthz = %d, want 405", rec.Code)
	}
}
