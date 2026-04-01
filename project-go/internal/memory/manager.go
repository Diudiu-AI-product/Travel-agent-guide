package memory

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

type Message struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type LongTermBackend interface {
	Store(ctx context.Context, sessionID, text string) error
	Recall(ctx context.Context, sessionID, query string) ([]string, error)
}

type Manager struct {
	rdb          *redis.Client
	keyPrefix    string
	sessionTTL   time.Duration
	maxTurns     int
	longTerm     LongTermBackend
}

func NewManager(rdb *redis.Client, keyPrefix string, sessionTTL time.Duration, maxTurns int, lt LongTermBackend) *Manager {
	if keyPrefix == "" {
		keyPrefix = "agent:session:"
	}
	if maxTurns < 1 {
		maxTurns = 20
	}
	return &Manager{
		rdb:        rdb,
		keyPrefix:  keyPrefix,
		sessionTTL: sessionTTL,
		maxTurns:   maxTurns,
		longTerm:   lt,
	}
}

func (m *Manager) sessionKey(sessionID string) string {
	return fmt.Sprintf("%s%s:msgs", m.keyPrefix, sessionID)
}

func (m *Manager) Append(ctx context.Context, sessionID string, msg Message) error {
	if m == nil || m.rdb == nil {
		return errors.New("memory manager not configured")
	}
	data, err := json.Marshal(msg)
	if err != nil {
		return err
	}
	key := m.sessionKey(sessionID)
	pipe := m.rdb.Pipeline()
	pipe.RPush(ctx, key, data)
	pipe.Expire(ctx, key, m.sessionTTL)
	_, err = pipe.Exec(ctx)
	if err != nil {
		return err
	}
	return m.trim(ctx, key)
}

func (m *Manager) trim(ctx context.Context, key string) error {
	n, err := m.rdb.LLen(ctx, key).Result()
	if err != nil {
		return err
	}
	max := int64(m.maxTurns * 2)
	if n > max {
		excess := n - max
		return m.rdb.LTrim(ctx, key, excess, -1).Err()
	}
	return nil
}

func (m *Manager) Window(ctx context.Context, sessionID string) ([]Message, error) {
	if m == nil || m.rdb == nil {
		return nil, errors.New("memory manager not configured")
	}
	key := m.sessionKey(sessionID)
	raw, err := m.rdb.LRange(ctx, key, -int64(m.maxTurns*2), -1).Result()
	if err != nil {
		return nil, err
	}
	out := make([]Message, 0, len(raw))
	for _, s := range raw {
		var msg Message
		if err := json.Unmarshal([]byte(s), &msg); err != nil {
			continue
		}
		out = append(out, msg)
	}
	return out, nil
}

func (m *Manager) FormatWindow(msgs []Message) string {
	var b strings.Builder
	for _, msg := range msgs {
		b.WriteString(msg.Role)
		b.WriteString(": ")
		b.WriteString(msg.Content)
		b.WriteByte('\n')
	}
	return strings.TrimSpace(b.String())
}

func (m *Manager) PersistImportant(ctx context.Context, sessionID, summary string) error {
	if m.longTerm == nil || strings.TrimSpace(summary) == "" {
		return nil
	}
	return m.longTerm.Store(ctx, sessionID, summary)
}

func (m *Manager) LongTermRecall(ctx context.Context, sessionID, query string) ([]string, error) {
	if m.longTerm == nil {
		return nil, nil
	}
	return m.longTerm.Recall(ctx, sessionID, query)
}
