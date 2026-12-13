// Package events defines the event contract accepted by the collector and its validation.
package events

import (
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"time"
)

// Type is the allow-listed kind of an event.
type Type string

// Allowed event types.
const (
	LoginSucceeded Type = "LoginSucceeded"
	LoginFailed    Type = "LoginFailed"
	OrderCreated   Type = "OrderCreated"
)

// AllTypes lists every accepted event type.
func AllTypes() []Type {
	return []Type{LoginSucceeded, LoginFailed, OrderCreated}
}

// Valid reports whether t belongs to the allow-list.
func (t Type) Valid() bool {
	for _, a := range AllTypes() {
		if t == a {
			return true
		}
	}
	return false
}

// Reason classifies why an event was rejected. Values are a small fixed set,
// safe to use as metric label values.
type Reason string

// Rejection reasons produced by Decode.
const (
	ReasonInvalidJSON      Reason = "invalid_json"
	ReasonInvalidType      Reason = "invalid_type"
	ReasonInvalidTimestamp Reason = "invalid_timestamp"
	ReasonTooLarge         Reason = "too_large"
)

// Error is a validation failure carrying a fixed reason.
type Error struct {
	Reason Reason
	Msg    string
}

func (e *Error) Error() string { return e.Msg }

// Event is a validated event. It deliberately holds no personal data.
type Event struct {
	Type       Type      `json:"type"`
	OccurredAt time.Time `json:"occurred_at"`
}

// wire is the raw payload; pointers detect missing fields.
type wire struct {
	Type       *string `json:"type"`
	OccurredAt *string `json:"occurred_at"`
}

// Decode strictly parses and validates exactly one JSON event from r.
// Unknown fields, trailing data and empty bodies are rejected.
func Decode(r io.Reader) (Event, error) {
	dec := json.NewDecoder(r)
	dec.DisallowUnknownFields()

	var w wire
	if err := dec.Decode(&w); err != nil {
		if isTooLarge(err) {
			return Event{}, &Error{Reason: ReasonTooLarge, Msg: "request body too large"}
		}
		if errors.Is(err, io.EOF) {
			return Event{}, &Error{Reason: ReasonInvalidJSON, Msg: "empty body"}
		}
		return Event{}, &Error{Reason: ReasonInvalidJSON, Msg: "malformed JSON"}
	}
	// Anything after the first object (other than whitespace) is rejected.
	if _, err := dec.Token(); !errors.Is(err, io.EOF) {
		if isTooLarge(err) {
			return Event{}, &Error{Reason: ReasonTooLarge, Msg: "request body too large"}
		}
		return Event{}, &Error{Reason: ReasonInvalidJSON, Msg: "trailing data after JSON object"}
	}

	if w.Type == nil {
		return Event{}, &Error{Reason: ReasonInvalidType, Msg: "missing field: type"}
	}
	t := Type(*w.Type)
	if !t.Valid() {
		return Event{}, &Error{Reason: ReasonInvalidType, Msg: "unknown event type"}
	}
	if w.OccurredAt == nil {
		return Event{}, &Error{Reason: ReasonInvalidTimestamp, Msg: "missing field: occurred_at"}
	}
	ts, err := time.Parse(time.RFC3339, *w.OccurredAt)
	if err != nil {
		return Event{}, &Error{Reason: ReasonInvalidTimestamp, Msg: "occurred_at must be an RFC 3339 timestamp"}
	}
	return Event{Type: t, OccurredAt: ts}, nil
}

func isTooLarge(err error) bool {
	var mbe *http.MaxBytesError
	return errors.As(err, &mbe)
}
