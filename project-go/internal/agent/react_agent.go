package agent

import (
	"context"
	"encoding/json"
	"errors"
	"strings"

	"github.com/travel-agent/agent-go/internal/llm"
	"github.com/travel-agent/agent-go/internal/tools"
	"github.com/sashabaranov/go-openai"
)

type ReActAgent struct {
	router *llm.Router
	reg    *tools.Registry
	maxSteps int
}

func NewReActAgent(router *llm.Router, reg *tools.Registry, maxSteps int) *ReActAgent {
	if maxSteps < 1 {
		maxSteps = 6
	}
	return &ReActAgent{router: router, reg: reg, maxSteps: maxSteps}
}

type ReActStep struct {
	Thought  string `json:"thought"`
	Action   string `json:"action"`
	Input    string `json:"input"`
	Observe  string `json:"observe"`
}

func (a *ReActAgent) Run(ctx context.Context, systemPrompt, userMessage string, _ []openai.ChatCompletionMessage) (string, []ReActStep, error) {
	if a == nil || a.router == nil {
		return "", nil, errors.New("react agent not initialized")
	}

	var steps []ReActStep
	observation := ""
	for step := 0; step < a.maxSteps; step++ {
		prompt := buildReActPrompt(systemPrompt, userMessage, observation, a.toolDescriptions())
		req := openai.ChatCompletionRequest{
			Model: a.router.PrimaryModel(),
			Messages: []openai.ChatCompletionMessage{
				{Role: openai.ChatMessageRoleSystem, Content: "你是企业商旅助理，按 ReAct 协议只输出一行 JSON：{\"thought\":\"\",\"action\":\"tool_name|finish\",\"input\":\"\"}。action 为 finish 时给出最终中文答复放入 input。"},
				{Role: openai.ChatMessageRoleUser, Content: prompt},
			},
			Temperature: 0.2,
			MaxTokens:   512,
		}
		resp, err := a.router.ChatCompletion(ctx, req)
		if err != nil {
			return "", steps, err
		}
		if len(resp.Choices) == 0 {
			return "", steps, errors.New("empty completion")
		}
		raw := strings.TrimSpace(resp.Choices[0].Message.Content)
		var parsed struct {
			Thought string `json:"thought"`
			Action  string `json:"action"`
			Input   string `json:"input"`
		}
		if err := json.Unmarshal([]byte(raw), &parsed); err != nil {
			return raw, steps, nil
		}
		st := ReActStep{Thought: parsed.Thought, Action: parsed.Action, Input: parsed.Input}
		if strings.EqualFold(parsed.Action, "finish") {
			st.Observe = "done"
			steps = append(steps, st)
			return parsed.Input, steps, nil
		}
		tool, err := a.reg.Get(parsed.Action)
		if err != nil {
			st.Observe = "工具未找到: " + parsed.Action
			observation = st.Observe
			steps = append(steps, st)
			continue
		}
		args := map[string]any{"query": parsed.Input}
		out, err := tool.Execute(ctx, args)
		if err != nil {
			st.Observe = "执行错误: " + err.Error()
		} else {
			st.Observe = out
		}
		observation = st.Observe
		steps = append(steps, st)
	}
	final := "已达到最大推理步数，请简化问题后重试。"
	return final, steps, nil
}

func (a *ReActAgent) toolDescriptions() string {
	if a.reg == nil {
		return ""
	}
	var b strings.Builder
	for _, t := range a.reg.List() {
		b.WriteString(t.Name)
		b.WriteString(": ")
		b.WriteString(t.Description)
		b.WriteByte('\n')
	}
	b.WriteString("finish: 结束并输出最终答案\n")
	return b.String()
}

func buildReActPrompt(system, user, observation, toolsDesc string) string {
	var b strings.Builder
	b.WriteString(system)
	b.WriteString("\n可用工具:\n")
	b.WriteString(toolsDesc)
	b.WriteString("\n用户问题: ")
	b.WriteString(user)
	if observation != "" {
		b.WriteString("\n上一轮观察: ")
		b.WriteString(observation)
	}
	return b.String()
}
