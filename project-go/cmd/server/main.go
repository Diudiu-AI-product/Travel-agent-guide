package main

import (
	"context"
	"fmt"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/milvus-io/milvus-sdk-go/v2/client"
	"github.com/redis/go-redis/v9"
	"github.com/sashabaranov/go-openai"
	"github.com/travel-agent/agent-go/internal/agent"
	"github.com/travel-agent/agent-go/internal/config"
	"github.com/travel-agent/agent-go/internal/handler"
	"github.com/travel-agent/agent-go/internal/llm"
	"github.com/travel-agent/agent-go/internal/memory"
	"github.com/travel-agent/agent-go/internal/rag"
	"github.com/travel-agent/agent-go/internal/tools"
	"github.com/travel-agent/agent-go/internal/trace"
	"go.opentelemetry.io/otel"
	nooptrace "go.opentelemetry.io/otel/trace/noop"
	"go.uber.org/zap"
)

func main() {
	logger, err := zap.NewProduction()
	if err != nil {
		fmt.Fprintf(os.Stderr, "logger: %v\n", err)
		os.Exit(1)
	}
	defer func() { _ = logger.Sync() }()

	cfgPath := os.Getenv("CONFIG_PATH")
	cfg, err := config.Load(cfgPath)
	if err != nil {
		logger.Fatal("load config", zap.Error(err))
	}
	if cfg.OpenAI.APIKey == "" {
		logger.Fatal("OPENAI_API_KEY is required")
	}

	otel.SetTracerProvider(nooptrace.NewTracerProvider())

	rdb := mustRedis(cfg, logger)
	defer func() {
		if rdb != nil {
			_ = rdb.Close()
		}
	}()

	milvusClient := mustMilvus(cfg, logger)
	if milvusClient != nil {
		defer func() { _ = milvusClient.Close() }()
	}

	oaiCfg := openai.DefaultConfig(cfg.OpenAI.APIKey)
	if cfg.OpenAI.BaseURL != "" {
		oaiCfg.BaseURL = cfg.OpenAI.BaseURL
	}
	oai := openai.NewClientWithConfig(oaiCfg)

	primaryCB := llm.NewCircuitBreaker("primary", 5, 30*time.Second, 1)
	fallbackCB := llm.NewCircuitBreaker("fallback", 5, 30*time.Second, 1)
	router := llm.NewRouter(oai, cfg.OpenAI.PrimaryModel, cfg.OpenAI.FallbackModel, primaryCB, fallbackCB)

	reg := tools.NewRegistry()
	registerTravelTools(reg)

	vf := cfg.Milvus.VectorField
	if vf == "" {
		vf = "vector"
	}
	retriever := rag.NewRetriever(rdb, milvusClient, oai, rag.Config{
		Collection:     cfg.Milvus.Collection,
		VectorField:    vf,
		TopK:           cfg.Milvus.TopK,
		EmbeddingModel: cfg.OpenAI.EmbeddingModel,
		SearchMetric:   cfg.Milvus.SearchMetric,
	})

	mem := memory.NewManager(rdb, "agent:session:", cfg.SessionTTL(), cfg.Agent.ShortTermMaxTurns, retriever)

	ir := intent.NewRecognizer(oai, cfg.OpenAI.PrimaryModel, cfg.Agent.IntentLLMFallback)
	react := agent.NewReActAgent(router, reg, cfg.Agent.ReActMaxSteps)
	tr := trace.NewTracer(cfg.Agent.EnableTracing)

	orch := agent.NewOrchestrator(mem, retriever, ir, router, react, tr, cfg.OpenAI.MaxTokens, cfg.OpenAI.Temperature)
	h := handler.NewChatHandler(orch, rdb)

	if cfg.Server.Mode == "release" {
		gin.SetMode(gin.ReleaseMode)
	}
	engine := gin.New()
	engine.Use(gin.Recovery(), gin.Logger())
	engine.GET("/health", h.Health)
	engine.POST("/api/v1/chat", h.ProcessMessage)
	engine.POST("/api/v1/chat/stream", h.ProcessMessageStream)

	readTO := time.Duration(cfg.Server.ReadTimeoutSeconds) * time.Second
	writeTO := time.Duration(cfg.Server.WriteTimeoutSeconds) * time.Second
	if readTO <= 0 {
		readTO = 120 * time.Second
	}
	if writeTO <= 0 {
		writeTO = 120 * time.Second
	}

	srv := &http.Server{
		Addr:         cfg.ServerAddr(),
		Handler:      engine,
		ReadTimeout:  readTO,
		WriteTimeout: writeTO,
	}

	go func() {
		logger.Info("http listening", zap.String("addr", srv.Addr))
		if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			logger.Fatal("listen", zap.Error(err))
		}
	}()

	quit := make(chan os.Signal, 1)
	signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
	<-quit

	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	if err := srv.Shutdown(ctx); err != nil {
		logger.Error("shutdown", zap.Error(err))
	}
	logger.Info("server stopped")
}

func mustRedis(cfg *config.Root, log *zap.Logger) *redis.Client {
	o := cfg.Redis
	if o.Addr == "" {
		log.Fatal("redis addr is required (see config.redis.addr)")
	}
	rdb := redis.NewClient(&redis.Options{
		Addr:         o.Addr,
		Password:     o.Password,
		DB:           o.DB,
		PoolSize:     o.PoolSize,
		DialTimeout:  time.Duration(o.DialTimeoutSeconds) * time.Second,
		ReadTimeout:  time.Duration(o.ReadTimeoutSeconds) * time.Second,
		WriteTimeout: time.Duration(o.WriteTimeoutSeconds) * time.Second,
	})
	if err := rdb.Ping(context.Background()).Err(); err != nil {
		log.Fatal("redis ping", zap.Error(err))
	}
	return rdb
}

func mustMilvus(cfg *config.Root, log *zap.Logger) client.Client {
	if cfg.Milvus.Address == "" {
		log.Warn("milvus address empty; vector RAG disabled")
		return nil
	}
	to := cfg.Milvus.TimeoutSeconds
	if to < 1 {
		to = 30
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Duration(to)*time.Second)
	defer cancel()
	cli, err := client.NewClient(ctx, client.Config{
		Address:  cfg.Milvus.Address,
		Username: cfg.Milvus.Username,
		Password: cfg.Milvus.Password,
		DBName:   cfg.Milvus.Database,
	})
	if err != nil {
		log.Warn("milvus connect failed; vector RAG disabled", zap.Error(err))
		return nil
	}
	return cli
}

func registerTravelTools(reg *tools.Registry) {
	_ = reg.Register(&tools.Tool{
		Name:        "search_flight",
		Description: "查询协议价航班与舱位可用性",
		Execute: func(ctx context.Context, args map[string]any) (string, error) {
			q, _ := args["query"].(string)
			return fmt.Sprintf("[航班工具] 已检索: %s — 建议优先选择企业协议舱位并预留中转时间。", q), nil
		},
	})
	_ = reg.Register(&tools.Tool{
		Name:        "search_hotel",
		Description: "查询企业协议酒店与入住政策",
		Execute: func(ctx context.Context, args map[string]any) (string, error) {
			q, _ := args["query"].(string)
			return fmt.Sprintf("[酒店工具] 已检索: %s — 建议确认发票抬头与取消规则。", q), nil
		},
	})
}
