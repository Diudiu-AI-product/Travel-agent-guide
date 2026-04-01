package rag

import (
	"context"
	"errors"
	"strings"
	"sync"

	"github.com/milvus-io/milvus-sdk-go/v2/client"
	"github.com/milvus-io/milvus-sdk-go/v2/entity"
	"github.com/redis/go-redis/v9"
	"github.com/sashabaranov/go-openai"
)

type Retriever struct {
	rdb           *redis.Client
	milvus        client.Client
	collection    string
	vectorField   string
	topK          int
	metric        entity.MetricType
	embedModel    string
	oai           *openai.Client
	cachePrefix   string
	ltPrefix      string
}

type Config struct {
	RedisCachePrefix string
	LongTermPrefix   string
	Collection       string
	VectorField      string
	TopK             int
	EmbeddingModel   string
	SearchMetric     string
}

func NewRetriever(rdb *redis.Client, milvus client.Client, oai *openai.Client, cfg Config) *Retriever {
	if cfg.TopK < 1 {
		cfg.TopK = 8
	}
	if cfg.RedisCachePrefix == "" {
		cfg.RedisCachePrefix = "agent:rag:cache:"
	}
	if cfg.LongTermPrefix == "" {
		cfg.LongTermPrefix = "agent:lt:"
	}
	if cfg.VectorField == "" {
		cfg.VectorField = "vector"
	}
	metric := entity.IP
	switch strings.ToUpper(cfg.SearchMetric) {
	case "L2":
		metric = entity.L2
	case "COSINE":
		metric = entity.COSINE
	case "IP":
		metric = entity.IP
	}
	return &Retriever{
		rdb:           rdb,
		milvus:        milvus,
		collection:    cfg.Collection,
		vectorField:   cfg.VectorField,
		topK:          cfg.TopK,
		metric:        metric,
		embedModel:    cfg.EmbeddingModel,
		oai:           oai,
		cachePrefix:   cfg.RedisCachePrefix,
		ltPrefix:      cfg.LongTermPrefix,
	}
}

func (r *Retriever) Retrieve(ctx context.Context, sessionID, query string) ([]string, error) {
	if r == nil {
		return nil, errors.New("retriever not initialized")
	}
	q := strings.TrimSpace(query)
	if q == "" {
		return nil, nil
	}

	type chunk struct {
		doc []string
	}
	ch := make(chan chunk, 3)
	var wg sync.WaitGroup

	wg.Add(1)
	go func() {
		defer wg.Done()
		ch <- chunk{doc: r.ruleChannel(q)}
	}()

	wg.Add(1)
	go func() {
		defer wg.Done()
		doc, err := r.redisChannel(ctx, q)
		if err != nil {
			ch <- chunk{doc: nil}
			return
		}
		ch <- chunk{doc: doc}
	}()

	wg.Add(1)
	go func() {
		defer wg.Done()
		doc, err := r.vectorChannel(ctx, sessionID, q)
		if err != nil {
			ch <- chunk{doc: nil}
			return
		}
		ch <- chunk{doc: doc}
	}()

	go func() {
		wg.Wait()
		close(ch)
	}()

	seen := make(map[string]struct{})
	var merged []string
	for c := range ch {
		for _, s := range c.doc {
			s = strings.TrimSpace(s)
			if s == "" {
				continue
			}
			if _, ok := seen[s]; ok {
				continue
			}
			seen[s] = struct{}{}
			merged = append(merged, s)
		}
	}
	return merged, nil
}

func (r *Retriever) ruleChannel(query string) []string {
	kb := []string{
		"企业差旅需优先选择协议价酒店与航司舱位。",
		"超标费用需事前申请或事后说明审批流程。",
		"国际行程请确认护照签证有效期与中转时间。",
		"报销需保留电子行程单与发票抬头一致。",
	}
	var out []string
	lower := strings.ToLower(query)
	for _, line := range kb {
		if strings.Contains(lower, "差") || strings.Contains(lower, "酒店") ||
			strings.Contains(lower, "航班") || strings.Contains(lower, "报销") ||
			strings.Contains(lower, "签证") || strings.Contains(lower, "travel") {
			out = append(out, line)
		}
	}
	if len(out) == 0 {
		out = append(out, kb...)
	}
	return out
}

func (r *Retriever) redisChannel(ctx context.Context, query string) ([]string, error) {
	if r.rdb == nil {
		return nil, nil
	}
	key := r.cachePrefix + query
	s, err := r.rdb.Get(ctx, key).Result()
	if err == redis.Nil || s == "" {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	return []string{s}, nil
}

func (r *Retriever) vectorChannel(ctx context.Context, sessionID, query string) ([]string, error) {
	if r.milvus == nil || r.oai == nil || r.collection == "" {
		return nil, nil
	}
	ok, err := r.milvus.HasCollection(ctx, r.collection)
	if err != nil || !ok {
		return nil, err
	}
	vec, err := r.embed(ctx, query)
	if err != nil {
		return nil, err
	}
	_ = sessionID
	return r.searchMilvus(ctx, vec)
}

func (r *Retriever) embed(ctx context.Context, text string) ([]float32, error) {
	resp, err := r.oai.CreateEmbeddings(ctx, openai.EmbeddingRequest{
		Input: []string{text},
		Model: openai.EmbeddingModel(r.embedModel),
	})
	if err != nil {
		return nil, err
	}
	if len(resp.Data) == 0 {
		return nil, errors.New("empty embedding")
	}
	out := make([]float32, len(resp.Data[0].Embedding))
	for i, v := range resp.Data[0].Embedding {
		out[i] = float32(v)
	}
	return out, nil
}

func (r *Retriever) searchMilvus(ctx context.Context, vec []float32) ([]string, error) {
	sp, err := entity.NewIndexFlatSearchParam()
	if err != nil {
		sp, err = entity.NewIndexHNSWSearchParam(32)
		if err != nil {
			return nil, err
		}
	}
	_ = r.milvus.LoadCollection(ctx, r.collection, false)

	searchRes, err := r.milvus.Search(
		ctx,
		r.collection,
		[]string{},
		"",
		[]string{"content"},
		[]entity.Vector{entity.FloatVector(vec)},
		r.vectorField,
		r.metric,
		r.topK,
		sp,
	)
	if err != nil {
		return nil, err
	}
	return extractSearchTexts(searchRes), nil
}

func extractSearchTexts(results []client.SearchResult) []string {
	var out []string
	for _, sr := range results {
		if sr.Err != nil {
			continue
		}
		col := sr.Fields.GetColumn("content")
		if col == nil {
			continue
		}
		switch v := col.(type) {
		case *entity.ColumnVarChar:
			out = append(out, v.Data()...)
		}
	}
	return out
}

func (r *Retriever) Store(ctx context.Context, sessionID, text string) error {
	if r == nil || r.rdb == nil {
		return nil
	}
	t := strings.TrimSpace(text)
	if t == "" {
		return nil
	}
	key := r.ltPrefix + sessionID
	return r.rdb.RPush(ctx, key, t).Err()
}

func (r *Retriever) Recall(ctx context.Context, sessionID, query string) ([]string, error) {
	if r == nil {
		return nil, errors.New("retriever not initialized")
	}
	var out []string
	if r.rdb != nil {
		key := r.ltPrefix + sessionID
		vals, err := r.rdb.LRange(ctx, key, 0, -1).Result()
		if err == nil {
			out = append(out, vals...)
		}
	}
	vecDocs, err := r.vectorChannel(ctx, sessionID, query)
	if err == nil && len(vecDocs) > 0 {
		out = append(out, vecDocs...)
	}
	seen := make(map[string]struct{})
	var deduped []string
	for _, s := range out {
		s = strings.TrimSpace(s)
		if s == "" {
			continue
		}
		if _, ok := seen[s]; ok {
			continue
		}
		seen[s] = struct{}{}
		deduped = append(deduped, s)
	}
	return deduped, nil
}
