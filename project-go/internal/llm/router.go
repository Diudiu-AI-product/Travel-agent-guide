package llm

import (
	"context"
	"errors"

	"github.com/sashabaranov/go-openai"
)

type ChatCompleter interface {
	CreateChatCompletion(ctx context.Context, req openai.ChatCompletionRequest) (openai.ChatCompletionResponse, error)
	CreateChatCompletionStream(ctx context.Context, req openai.ChatCompletionRequest) (*openai.ChatCompletionStream, error)
}

type Router struct {
	client        ChatCompleter
	primaryModel  string
	fallbackModel string
	primaryCB     *CircuitBreaker
	fallbackCB    *CircuitBreaker
}

func NewRouter(client ChatCompleter, primary, fallback string, primaryCB, fallbackCB *CircuitBreaker) *Router {
	return &Router{
		client:        client,
		primaryModel:  primary,
		fallbackModel: fallback,
		primaryCB:     primaryCB,
		fallbackCB:    fallbackCB,
	}
}

func (r *Router) ChatCompletion(ctx context.Context, req openai.ChatCompletionRequest) (openai.ChatCompletionResponse, error) {
	if r == nil || r.client == nil {
		return openai.ChatCompletionResponse{}, errors.New("llm router not initialized")
	}
	if r.tryPrimary() {
		req.Model = r.primaryModel
		resp, err := r.client.CreateChatCompletion(ctx, req)
		if err == nil {
			if r.primaryCB != nil {
				r.primaryCB.RecordSuccess()
			}
			return resp, nil
		}
		if r.primaryCB != nil {
			r.primaryCB.RecordFailure()
		}
	}
	if r.tryFallback() {
		req.Model = r.fallbackModel
		resp, err := r.client.CreateChatCompletion(ctx, req)
		if err == nil {
			if r.fallbackCB != nil {
				r.fallbackCB.RecordSuccess()
			}
			return resp, nil
		}
		if r.fallbackCB != nil {
			r.fallbackCB.RecordFailure()
		}
		return resp, err
	}
	return openai.ChatCompletionResponse{}, ErrCircuitOpen
}

func (r *Router) tryPrimary() bool {
	if r.primaryCB == nil {
		return true
	}
	return r.primaryCB.Allow()
}

func (r *Router) tryFallback() bool {
	if r.fallbackCB == nil {
		return true
	}
	return r.fallbackCB.Allow()
}

func (r *Router) PrimaryModel() string  { return r.primaryModel }
func (r *Router) FallbackModel() string { return r.fallbackModel }

func (r *Router) ChatCompletionStream(ctx context.Context, req openai.ChatCompletionRequest) (*openai.ChatCompletionStream, error) {
	if r == nil || r.client == nil {
		return nil, errors.New("llm router not initialized")
	}
	if r.tryPrimary() {
		req.Model = r.primaryModel
		stream, err := r.client.CreateChatCompletionStream(ctx, req)
		if err == nil {
			if r.primaryCB != nil {
				r.primaryCB.RecordSuccess()
			}
			return stream, nil
		}
		if r.primaryCB != nil {
			r.primaryCB.RecordFailure()
		}
	}
	if r.tryFallback() {
		req.Model = r.fallbackModel
		stream, err := r.client.CreateChatCompletionStream(ctx, req)
		if err == nil {
			if r.fallbackCB != nil {
				r.fallbackCB.RecordSuccess()
			}
			return stream, nil
		}
		if r.fallbackCB != nil {
			r.fallbackCB.RecordFailure()
		}
		return stream, err
	}
	return nil, ErrCircuitOpen
}
