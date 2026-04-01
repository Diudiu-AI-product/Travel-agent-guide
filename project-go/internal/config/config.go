package config

import (
	"fmt"
	"os"
	"time"

	"github.com/spf13/viper"
)

type Server struct {
	Host                string `mapstructure:"host"`
	Port                int    `mapstructure:"port"`
	Mode                string `mapstructure:"mode"`
	ReadTimeoutSeconds  int    `mapstructure:"read_timeout_seconds"`
	WriteTimeoutSeconds int    `mapstructure:"write_timeout_seconds"`
}

type Database struct {
	Driver                 string `mapstructure:"driver"`
	DSN                    string `mapstructure:"dsn"`
	MaxOpenConns           int    `mapstructure:"max_open_conns"`
	MaxIdleConns           int    `mapstructure:"max_idle_conns"`
	ConnMaxLifetimeMinutes int    `mapstructure:"conn_max_lifetime_minutes"`
}

type Redis struct {
	Addr                string `mapstructure:"addr"`
	Password            string `mapstructure:"password"`
	DB                  int    `mapstructure:"db"`
	PoolSize            int    `mapstructure:"pool_size"`
	DialTimeoutSeconds  int    `mapstructure:"dial_timeout_seconds"`
	ReadTimeoutSeconds  int    `mapstructure:"read_timeout_seconds"`
	WriteTimeoutSeconds int    `mapstructure:"write_timeout_seconds"`
}

type Milvus struct {
	Address        string `mapstructure:"address"`
	Username       string `mapstructure:"username"`
	Password       string `mapstructure:"password"`
	Database       string `mapstructure:"database"`
	Collection     string `mapstructure:"collection"`
	VectorField    string `mapstructure:"vector_field"`
	VectorDim      int    `mapstructure:"vector_dim"`
	TopK           int    `mapstructure:"top_k"`
	SearchMetric   string `mapstructure:"search_metric"`
	TimeoutSeconds int    `mapstructure:"timeout_seconds"`
}

type OpenAI struct {
	APIKey                string  `mapstructure:"api_key"`
	BaseURL               string  `mapstructure:"base_url"`
	PrimaryModel          string  `mapstructure:"primary_model"`
	FallbackModel         string  `mapstructure:"fallback_model"`
	EmbeddingModel        string  `mapstructure:"embedding_model"`
	MaxTokens             int     `mapstructure:"max_tokens"`
	Temperature           float32 `mapstructure:"temperature"`
	RequestTimeoutSeconds int     `mapstructure:"request_timeout_seconds"`
}

type Agent struct {
	SessionTTLMinutes int  `mapstructure:"session_ttl_minutes"`
	ShortTermMaxTurns int  `mapstructure:"short_term_max_turns"`
	ReActMaxSteps       int  `mapstructure:"react_max_steps"`
	IntentLLMFallback   bool `mapstructure:"intent_llm_fallback"`
	RAGParallelism      int  `mapstructure:"rag_parallelism"`
	EnableTracing       bool `mapstructure:"enable_tracing"`
}

type Logging struct {
	Level    string `mapstructure:"level"`
	Encoding string `mapstructure:"encoding"`
}

type Root struct {
	Server   Server   `mapstructure:"server"`
	Database Database `mapstructure:"database"`
	Redis    Redis    `mapstructure:"redis"`
	Milvus   Milvus   `mapstructure:"milvus"`
	OpenAI   OpenAI   `mapstructure:"openai"`
	Agent    Agent    `mapstructure:"agent"`
	Logging  Logging  `mapstructure:"logging"`
}

func expandOpenAIKey(s string) string {
	s = strings.TrimSpace(s)
	if s == "" || s == "${OPENAI_API_KEY}" {
		return os.Getenv("OPENAI_API_KEY")
	}
	return s
}

func Load(path string) (*Root, error) {
	v := viper.New()
	if path != "" {
		v.SetConfigFile(path)
	} else {
		v.SetConfigName("config")
		v.SetConfigType("yaml")
		v.AddConfigPath(".")
		v.AddConfigPath("./config")
	}
	v.SetEnvPrefix("TRAVEL_AGENT")
	v.AutomaticEnv()

	if err := v.ReadInConfig(); err != nil {
		return nil, fmt.Errorf("read config: %w", err)
	}
	var root Root
	if err := v.Unmarshal(&root); err != nil {
		return nil, fmt.Errorf("unmarshal: %w", err)
	}
	root.OpenAI.APIKey = expandOpenAIKey(root.OpenAI.APIKey)
	return &root, nil
}

func (r *Root) ServerAddr() string {
	return fmt.Sprintf("%s:%d", r.Server.Host, r.Server.Port)
}

func (r *Root) RedisOptions() *Redis {
	return &r.Redis
}

func (r *Root) SessionTTL() time.Duration {
	m := r.Agent.SessionTTLMinutes
	if m < 1 {
		m = 60
	}
	return time.Duration(m) * time.Minute
}
