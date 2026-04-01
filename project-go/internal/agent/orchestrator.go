package agent

import (
	"context"
	"errors"
	"fmt"
	"io"
	"strings"

	"github.com/travel-agent/agent-go/internal/intent"
	"github.com/travel-agent/agent-go/internal/llm"
	"github.com/travel-agent/agent-go/internal/memory"
	"github.com/travel-agent/agent-go/internal/rag"
	"github.com/travel-agent/agent-go/internal/trace"
	"github.com/sashabaranov/go-openai"
)

type Response struct {
	SessionID   string   `json:"session_id"`
	Reply       string   `json:"reply"`
	Intent      string   `json:"intent"`
	IntentLane  string   `json:"intent_lane"`
	References  []string `json:"references,omitempty"`
	TraceID     string   `json:"trace_id,omitempty"`
	ReActSteps  int      `json:"react_steps,omitempty"`
}

type StreamChunk struct {
	Delta string
	Err   error
	Done  bool
}

type Orchestrator struct {
	mem       *memory.Manager
	retriever *rag.Retriever
	intent    *intent.Recognizer
	router    *llm.Router
	react     *ReActAgent
	tracer    *trace.Tracer
	maxTokens int
	temp      float32
}

func NewOrchestrator(
	mem *memory.Manager,
	retriever *rag.Retriever,
	ir *intent.Recognizer,
	router *llm.Router,
	react *ReActAgent,
	tr *trace.Tracer,
	maxTokens int,
	temp float32,
) *Orchestrator {
	if maxTokens < 1 {
		maxTokens = 2048
	}
	return &Orchestrator{
		mem:       mem,
		retriever: retriever,
		intent:    ir,
		router:    router,
		react:     react,
		tracer:    tr,
		maxTokens: maxTokens,
		temp:      temp,
	}
}

func (o *Orchestrator) ProcessMessage(ctx context.Context, sessionID, userInput string) (*Response, error) {
	if o == nil {
		return nil, fmt.Errorf("orchestrator not initialized")
	}
	ctx, tr := o.tracer.StartTrace(ctx, "ProcessMessage")
	var traceID string
	if tr != nil {
		traceID = tr.ID
	}

	sp := o.tracer.StartSpan(tr, "intent", map[string]string{"session": sessionID})
	ir, err := o.intent.Recognize(ctx, userInput)
	if sp != nil {
		o.tracer.EndSpan(sp)
	}
	if err != nil {
		ir = intent.Result{Label: intent.LabelGeneral, Lane: "error"}
	}

	if err := o.mem.Append(ctx, sessionID, memory.Message{Role: "user", Content: userInput}); err != nil {
		return nil, err
	}

	ragSpan := o.tracer.StartSpan(tr, "rag.retrieve", nil)
	docs, rerr := o.retriever.Retrieve(ctx, sessionID, userInput)
	if ragSpan != nil {
		o.tracer.EndSpan(ragSpan)
	}
	if rerr != nil {
		docs = nil
	}
	lt, _ := o.mem.LongTermRecall(ctx, sessionID, userInput)
	docs = mergeUnique(docs, lt)

	win, err := o.mem.Window(ctx, sessionID)
	if err != nil {
		return nil, err
	}
	system := buildSystemPrompt(string(ir.Label), docs)

	var reply string
	var steps int
	if o.useReAct(ir.Label) {
		rs := o.tracer.StartSpan(tr, "agent.react", map[string]string{"intent": string(ir.Label)})
		out, trail, err := o.react.Run(ctx, system, userInput, nil)
		if rs != nil {
			o.tracer.EndSpan(rs)
		}
		if err != nil {
			return nil, err
		}
		reply = out
		steps = len(trail)
	} else {
		msgs := o.buildChatMessages(system, win)
		cs := o.tracer.StartSpan(tr, "llm.chat", nil)
		resp, err := o.router.ChatCompletion(ctx, openai.ChatCompletionRequest{
			Model:       o.router.PrimaryModel(),
			Messages:    msgs,
			MaxTokens:   o.maxTokens,
			Temperature: o.temp,
		})
		if cs != nil {
			o.tracer.EndSpan(cs)
		}
		if err != nil {
			return nil, err
		}
		if len(resp.Choices) == 0 {
			return nil, fmt.Errorf("empty completion")
		}
		reply = strings.TrimSpace(resp.Choices[0].Message.Content)
	}

	if err := o.mem.Append(ctx, sessionID, memory.Message{Role: "assistant", Content: reply}); err != nil {
		return nil, err
	}
	_ = o.mem.PersistImportant(ctx, sessionID, summarizeForLongTerm(userInput, reply))

	return &Response{
		SessionID:   sessionID,
		Reply:       reply,
		Intent:      string(ir.Label),
		IntentLane:  ir.Lane,
		References:  docs,
		TraceID:     traceID,
		ReActSteps:  steps,
	}, nil
}

func (o *Orchestrator) ProcessMessageStream(ctx context.Context, sessionID, userInput string) <-chan StreamChunk {
	out := make(chan StreamChunk, 32)
	if o == nil {
		go func() {
			out <- StreamChunk{Err: fmt.Errorf("orchestrator not initialized"), Done: true}
			close(out)
		}()
		return out
	}

	go func() {
		defer close(out)

		ctx, tr := o.tracer.StartTrace(ctx, "ProcessMessageStream")
		_ = tr

		ir, _ := o.intent.Recognize(ctx, userInput)
		if err := o.mem.Append(ctx, sessionID, memory.Message{Role: "user", Content: userInput}); err != nil {
			out <- StreamChunk{Err: err, Done: true}
			return
		}

		docs, _ := o.retriever.Retrieve(ctx, sessionID, userInput)
		lt, _ := o.mem.LongTermRecall(ctx, sessionID, userInput)
		docs = mergeUnique(docs, lt)

		win, err := o.mem.Window(ctx, sessionID)
		if err != nil {
			out <- StreamChunk{Err: err, Done: true}
			return
		}
		system := buildSystemPrompt(string(ir.Label), docs)

		if o.useReAct(ir.Label) {
			text, _, err := o.react.Run(ctx, system, userInput, nil)
			if err != nil {
				out <- StreamChunk{Err: err, Done: true}
				return
			}
			out <- StreamChunk{Delta: text}
			_ = o.mem.Append(ctx, sessionID, memory.Message{Role: "assistant", Content: text})
			_ = o.mem.PersistImportant(ctx, sessionID, summarizeForLongTerm(userInput, text))
			out <- StreamChunk{Done: true}
			return
		}

		msgs := o.buildChatMessages(system, win)
		stream, err := o.router.ChatCompletionStream(ctx, openai.ChatCompletionRequest{
			Model:       o.router.PrimaryModel(),
			Messages:    msgs,
			MaxTokens:   o.maxTokens,
			Temperature: o.temp,
			Stream:      true,
		})
		if err != nil {
			out <- StreamChunk{Err: err, Done: true}
			return
		}
		defer stream.Close()

		var full strings.Builder
		for {
			resp, err := stream.Recv()
			if err != nil {
				if errors.Is(err, io.EOF) {
					break
				}
				out <- StreamChunk{Err: err, Done: true}
				return
			}
			if len(resp.Choices) == 0 {
				continue
			}
			delta := resp.Choices[0].Delta.Content
			if delta == "" {
				continue
			}
			full.WriteString(delta)
			out <- StreamChunk{Delta: delta}
		}

		reply := strings.TrimSpace(full.String())
		if err := o.mem.Append(ctx, sessionID, memory.Message{Role: "assistant", Content: reply}); err != nil {
			out <- StreamChunk{Err: err, Done: true}
			return
		}
		_ = o.mem.PersistImportant(ctx, sessionID, summarizeForLongTerm(userInput, reply))
		out <- StreamChunk{Done: true}
	}()

	return out
}

func (o *Orchestrator) useReAct(l intent.Label) bool {
	if o.react == nil {
		return false
	}
	switch l {
	case intent.LabelFlight, intent.LabelHotel:
		return true
	default:
		return false
	}
}

func (o *Orchestrator) buildChatMessages(system string, win []memory.Message) []openai.ChatCompletionMessage {
	msgs := []openai.ChatCompletionMessage{
		{Role: openai.ChatMessageRoleSystem, Content: system},
	}
	for _, m := range win {
		role := m.Role
		if role != "assistant" && role != "user" && role != "system" {
			role = "user"
		}
		msgs = append(msgs, openai.ChatCompletionMessage{Role: role, Content: m.Content})
	}
	return msgs
}

func buildSystemPrompt(intentLabel string, docs []string) string {
	var b strings.Builder
	b.WriteString("你是企业商旅智能助手，回答简洁专业，优先引用知识片段。\n")
	if intentLabel != "" {
		b.WriteString("识别意图: ")
		b.WriteString(intentLabel)
		b.WriteByte('\n')
	}
	if len(docs) > 0 {
		b.WriteString("相关知识:\n")
		for _, d := range docs {
			b.WriteString("- ")
			b.WriteString(d)
			b.WriteByte('\n')
		}
	}
	return strings.TrimSpace(b.String())
}

func mergeUnique(a, b []string) []string {
	seen := make(map[string]struct{})
	var out []string
	for _, s := range append(append([]string{}, a...), b...) {
		s = strings.TrimSpace(s)
		if s == "" {
			continue
		}
		if _, ok := seen[s]; ok {
			continue
		}
		seen[s] = struct{}{}
		out = append(out, s)
	}
	return out
}

func summarizeForLongTerm(userIn, reply string) string {
	u := strings.TrimSpace(userIn)
	r := strings.TrimSpace(reply)
	if len(u)+len(r) < 400 {
		return ""
	}
	return "摘要: 用户关心 " + truncate(u, 120) + "；答复要点 " + truncate(r, 200)
}

func truncate(s string, n int) string {
	r := []rune(s)
	if len(r) <= n {
		return s
	}
	return string(r[:n]) + "…"
}
