package intent

import (
	"context"
	"encoding/json"
	"strings"

	"github.com/sashabaranov/go-openai"
)

type Label string

const (
	LabelFlight      Label = "flight"
	LabelHotel       Label = "hotel"
	LabelExpense     Label = "expense"
	LabelPolicy      Label = "policy"
	LabelGeneral     Label = "general"
	LabelUnknown     Label = "unknown"
)

type Result struct {
	Label       Label   `json:"label"`
	Confidence  float64 `json:"confidence"`
	Lane        string  `json:"lane"`
	RawLLM      string  `json:"raw_llm,omitempty"`
}

type Recognizer struct {
	oai       *openai.Client
	model     string
	llmFallback bool
}

func NewRecognizer(oai *openai.Client, model string, llmFallback bool) *Recognizer {
	return &Recognizer{oai: oai, model: model, llmFallback: llmFallback}
}

func (r *Recognizer) Recognize(ctx context.Context, text string) (Result, error) {
	t := strings.TrimSpace(text)
	if t == "" {
		return Result{Label: LabelUnknown, Confidence: 0, Lane: "rule"}, nil
	}

	if res, ok := r.fastLane(t); ok {
		return res, nil
	}

	if !r.llmFallback || r.oai == nil {
		return Result{Label: LabelGeneral, Confidence: 0.4, Lane: "rule"}, nil
	}

	return r.slowLane(ctx, t)
}

func (r *Recognizer) fastLane(text string) (Result, bool) {
	lower := strings.ToLower(text)
	rules := []struct {
		label Label
		keys  []string
	}{
		{LabelFlight, []string{"航班", "机票", "起飞", "机场", "航司", "flight", "ticket"}},
		{LabelHotel, []string{"酒店", "住宿", "入住", "协议价", "hotel"}},
		{LabelExpense, []string{"报销", "发票", "超标", "费用", "expense"}},
		{LabelPolicy, []string{"政策", "制度", "审批", "流程", "policy"}},
	}
	for _, ru := range rules {
		for _, k := range ru.keys {
			if strings.Contains(lower, strings.ToLower(k)) {
				return Result{
					Label:      ru.label,
					Confidence: 0.92,
					Lane:       "rule",
				}, true
			}
		}
	}
	return Result{}, false
}

func (r *Recognizer) slowLane(ctx context.Context, text string) (Result, error) {
	prompt := `你是企业商旅意图分类器。仅从以下标签中选一个输出纯 JSON：{"label":"flight|hotel|expense|policy|general|unknown","confidence":0到1的小数}。用户说：` + text
	resp, err := r.oai.CreateChatCompletion(ctx, openai.ChatCompletionRequest{
		Model: r.model,
		Messages: []openai.ChatCompletionMessage{
			{Role: openai.ChatMessageRoleUser, Content: prompt},
		},
		Temperature: 0,
		MaxTokens:   120,
	})
	if err != nil {
		return Result{Label: LabelGeneral, Confidence: 0.35, Lane: "llm"}, err
	}
	if len(resp.Choices) == 0 {
		return Result{Label: LabelGeneral, Confidence: 0.35, Lane: "llm"}, nil
	}
	content := strings.TrimSpace(resp.Choices[0].Message.Content)
	var parsed struct {
		Label      string  `json:"label"`
		Confidence float64 `json:"confidence"`
	}
	if err := json.Unmarshal([]byte(content), &parsed); err != nil {
		return Result{
			Label:      LabelGeneral,
			Confidence: 0.5,
			Lane:       "llm",
			RawLLM:     content,
		}, nil
	}
	lbl := Label(strings.ToLower(parsed.Label))
	switch lbl {
	case LabelFlight, LabelHotel, LabelExpense, LabelPolicy, LabelGeneral, LabelUnknown:
	default:
		lbl = LabelGeneral
	}
	return Result{
		Label:      lbl,
		Confidence: parsed.Confidence,
		Lane:       "llm",
		RawLLM:     content,
	}, nil
}
