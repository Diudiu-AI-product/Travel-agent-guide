# 商旅 Agent Guide（Go）

基于 **Gin** 的企业级商旅 AI Agent 服务：意图识别（规则快车道 + LLM 慢车道）、ReAct 工具循环、多路并行 RAG、会话短期记忆（Redis 滑动窗口）与长期摘要（Redis 列表 + Milvus 向量检索可选）、LLM 路由与双路熔断、请求内 Trace/Span。

## 依赖说明

- **Go**：1.22+
- **Redis**：会话与 RAG 缓存（必填）
- **Milvus**（可选）：向量检索；未配置或连接失败时自动降级为规则 + Redis 通道
- **OpenAI 兼容 API**：聊天与 Embedding

`go.mod` 中 Redis 官方模块路径为 **`github.com/redis/go-redis/v9`**。若文档中写作 `github.com/go-redis/redis/v9`，请以上述可解析路径为准。

## 快速开始

```bash
cd project-go
cp config.example.yaml config.yaml
# 编辑 config.yaml，或设置环境变量 OPENAI_API_KEY
export OPENAI_API_KEY="sk-..."
go mod tidy
go run ./cmd/server
```

默认监听 `config.yaml` 中 `server.host` / `server.port`（示例为 `0.0.0.0:8080`）。

可选：通过 `CONFIG_PATH` 指定配置文件路径。

```bash
export CONFIG_PATH=/path/to/config.yaml
```

## API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查（含 Redis Ping） |
| POST | `/api/v1/chat` | JSON 对话 |
| POST | `/api/v1/chat/stream` | SSE 流式（`text/event-stream`） |

请求体：

```json
{
  "session_id": "user-123",
  "message": "帮我查一下北京到上海的协议价航班"
}
```

流式响应每行为 `data: {"delta":"..."}` 或 `data: {"done":true}`。

## Docker

```bash
cp config.example.yaml config.yaml
# 填写 openai、redis 等；compose 中 Redis 服务名为 redis
export OPENAI_API_KEY=...
docker compose up --build
```

将 `config.yaml` 中 `redis.addr` 设为 `redis:6379`（与 compose 内网络一致）。

## 项目结构（节选）

- `cmd/server`：入口、配置加载、依赖装配、优雅退出
- `internal/handler`：HTTP / SSE
- `internal/agent`：编排器、ReAct
- `internal/intent`：意图识别
- `internal/rag`：多通道检索
- `internal/memory`：短期窗口 + 长期后端接口
- `internal/tools`：工具注册表
- `internal/llm`：模型路由、熔断器
- `internal/trace`：Trace/Span
- `internal/config`：Viper 加载与类型

## 许可证

按项目需要自行补充。
