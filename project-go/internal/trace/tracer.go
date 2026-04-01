package trace

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"sync"
	"time"
)

type Span struct {
	ID        string
	Name      string
	StartTime time.Time
	EndTime   time.Time
	Attrs     map[string]string
}

type Trace struct {
	ID       string
	RootSpan *Span
	Spans    []*Span
	mu       sync.Mutex
}

type Tracer struct {
	enabled bool
}

func NewTracer(enabled bool) *Tracer {
	return &Tracer{enabled: enabled}
}

func randomID() string {
	b := make([]byte, 16)
	_, _ = rand.Read(b)
	return hex.EncodeToString(b)
}

func (t *Tracer) StartTrace(ctx context.Context, name string) (context.Context, *Trace) {
	if t == nil || !t.enabled {
		return ctx, nil
	}
	tr := &Trace{
		ID:    randomID(),
		Spans: make([]*Span, 0, 4),
	}
	root := &Span{
		ID:        randomID(),
		Name:      name,
		StartTime: time.Now(),
		Attrs:     map[string]string{},
	}
	tr.RootSpan = root
	tr.Spans = append(tr.Spans, root)
	return context.WithValue(ctx, traceKey{}, tr), tr
}

func (t *Tracer) StartSpan(tr *Trace, name string, attrs map[string]string) *Span {
	if tr == nil || t == nil || !t.enabled {
		return nil
	}
	sp := &Span{
		ID:        randomID(),
		Name:      name,
		StartTime: time.Now(),
		Attrs:     attrs,
	}
	tr.mu.Lock()
	tr.Spans = append(tr.Spans, sp)
	tr.mu.Unlock()
	return sp
}

func (t *Tracer) EndSpan(sp *Span) {
	if sp == nil || t == nil || !t.enabled {
		return
	}
	sp.EndTime = time.Now()
}

type traceKey struct{}

func TraceFromContext(ctx context.Context) *Trace {
	v := ctx.Value(traceKey{})
	if v == nil {
		return nil
	}
	tr, _ := v.(*Trace)
	return tr
}
