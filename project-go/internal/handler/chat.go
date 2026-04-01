package handler

import (
	"encoding/json"
	"net/http"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/travel-agent/agent-go/internal/agent"
	"github.com/redis/go-redis/v9"
)

type ChatHandler struct {
	orch *agent.Orchestrator
	rdb  *redis.Client
}

func NewChatHandler(orch *agent.Orchestrator, rdb *redis.Client) *ChatHandler {
	return &ChatHandler{orch: orch, rdb: rdb}
}

type chatRequest struct {
	SessionID string `json:"session_id" binding:"required"`
	Message   string `json:"message" binding:"required"`
}

type healthResponse struct {
	Status    string `json:"status"`
	Redis     string `json:"redis"`
	Timestamp string `json:"timestamp"`
}

func (h *ChatHandler) Health(c *gin.Context) {
	st := "ok"
	redisSt := "skipped"
	if h.rdb != nil {
		ctx := c.Request.Context()
		if err := h.rdb.Ping(ctx).Err(); err != nil {
			st = "degraded"
			redisSt = err.Error()
		} else {
			redisSt = "ok"
		}
	}
	c.JSON(http.StatusOK, healthResponse{
		Status:    st,
		Redis:     redisSt,
		Timestamp: time.Now().UTC().Format(time.RFC3339),
	})
}

func (h *ChatHandler) ProcessMessage(c *gin.Context) {
	if h.orch == nil {
		c.JSON(http.StatusServiceUnavailable, gin.H{"error": "orchestrator unavailable"})
		return
	}
	var req chatRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}
	resp, err := h.orch.ProcessMessage(c.Request.Context(), req.SessionID, req.Message)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}
	c.JSON(http.StatusOK, resp)
}

func (h *ChatHandler) ProcessMessageStream(c *gin.Context) {
	if h.orch == nil {
		c.JSON(http.StatusServiceUnavailable, gin.H{"error": "orchestrator unavailable"})
		return
	}
	var req chatRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	c.Header("Content-Type", "text/event-stream")
	c.Header("Cache-Control", "no-cache")
	c.Header("Connection", "keep-alive")
	c.Header("X-Accel-Buffering", "no")

	flusher, ok := c.Writer.(http.Flusher)
	if !ok {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "streaming unsupported"})
		return
	}

	ch := h.orch.ProcessMessageStream(c.Request.Context(), req.SessionID, req.Message)
	for ev := range ch {
		if ev.Err != nil {
			payload, _ := json.Marshal(gin.H{"error": ev.Err.Error(), "done": true})
			_, _ = c.Writer.Write([]byte("data: " + string(payload) + "\n\n"))
			flusher.Flush()
			return
		}
		if ev.Done {
			payload, _ := json.Marshal(gin.H{"done": true})
			_, _ = c.Writer.Write([]byte("data: " + string(payload) + "\n\n"))
			flusher.Flush()
			return
		}
		payload, _ := json.Marshal(gin.H{"delta": ev.Delta})
		_, _ = c.Writer.Write([]byte("data: " + string(payload) + "\n\n"))
		flusher.Flush()
	}
}
