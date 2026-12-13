// Package server wires the HTTP handlers, routing and Prometheus metrics of the collector.
package server

import (
	"encoding/json"
	"errors"
	"log/slog"
	"mime"
	"net/http"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promhttp"

	"github.com/mohamedazizsebihi/isoset-finale-project-/apps/collector-go/internal/events"
)

// MaxBodyBytes is the maximum accepted size of a request body (64 KiB).
const MaxBodyBytes = 64 << 10

// Reasons that are not produced by event validation.
const (
	reasonUnsupportedMediaType = "unsupported_media_type"
	reasonMethodNotAllowed     = "method_not_allowed"
)

// Server holds the dependencies of the HTTP handlers.
type Server struct {
	logger   *slog.Logger
	registry *prometheus.Registry
	accepted *prometheus.CounterVec
	rejected *prometheus.CounterVec
}

// New builds a Server with its own dedicated Prometheus registry.
func New(logger *slog.Logger) *Server {
	reg := prometheus.NewRegistry()
	accepted := prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "collector_events_total",
		Help: "Number of accepted events, by event type.",
	}, []string{"type"})
	rejected := prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "collector_events_rejected_total",
		Help: "Number of rejected requests on /events, by reason.",
	}, []string{"reason"})
	reg.MustRegister(accepted, rejected)

	// Pre-initialise every label value to 0 so series exist before the first event.
	for _, t := range events.AllTypes() {
		accepted.WithLabelValues(string(t))
	}
	for _, r := range []string{
		string(events.ReasonInvalidJSON),
		string(events.ReasonInvalidType),
		string(events.ReasonInvalidTimestamp),
		string(events.ReasonTooLarge),
		reasonUnsupportedMediaType,
		reasonMethodNotAllowed,
	} {
		rejected.WithLabelValues(r)
	}
	return &Server{logger: logger, registry: reg, accepted: accepted, rejected: rejected}
}

// Handler returns the routed HTTP handler.
func (s *Server) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/events", s.handleEvents)
	mux.HandleFunc("/healthz", s.handleHealthz)
	mux.Handle("/metrics", promhttp.HandlerFor(s.registry, promhttp.HandlerOpts{}))
	return mux
}

func (s *Server) reject(w http.ResponseWriter, status int, reason, msg string) {
	s.rejected.WithLabelValues(reason).Inc()
	// Only fixed values are logged: never the payload.
	s.logger.Warn("event rejected", "reason", reason, "status", status)
	writeJSON(w, status, map[string]string{"error": msg})
}

func (s *Server) handleEvents(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.Header().Set("Allow", http.MethodPost)
		s.reject(w, http.StatusMethodNotAllowed, reasonMethodNotAllowed, "method not allowed")
		return
	}
	mt, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
	if err != nil || mt != "application/json" {
		s.reject(w, http.StatusUnsupportedMediaType, reasonUnsupportedMediaType, "content type must be application/json")
		return
	}

	r.Body = http.MaxBytesReader(w, r.Body, MaxBodyBytes)
	ev, err := events.Decode(r.Body)
	if err != nil {
		var ve *events.Error
		if !errors.As(err, &ve) {
			s.reject(w, http.StatusBadRequest, string(events.ReasonInvalidJSON), "invalid request")
			return
		}
		status := http.StatusBadRequest
		if ve.Reason == events.ReasonTooLarge {
			status = http.StatusRequestEntityTooLarge
		}
		s.reject(w, status, string(ve.Reason), ve.Msg)
		return
	}

	s.accepted.WithLabelValues(string(ev.Type)).Inc()
	s.logger.Info("event accepted", "type", string(ev.Type))
	writeJSON(w, http.StatusAccepted, map[string]string{"status": "accepted"})
}

func (s *Server) handleHealthz(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet && r.Method != http.MethodHead {
		w.Header().Set("Allow", "GET, HEAD")
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		return
	}
	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	w.WriteHeader(http.StatusOK)
	if r.Method == http.MethodGet {
		_, _ = w.Write([]byte("ok"))
	}
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}
