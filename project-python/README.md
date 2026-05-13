# Diudiu Enterprise Travel Assistant Backend

后端服务基于 FastAPI，负责承接企业差旅助手的问答编排、知识检索、票据解析和相关 API 输出。

## 后端能力

- `Chat API`：处理差旅问答与助手输出
- `Policy Retrieval`：从制度文档中检索相关依据
- `Document Ingestion`：支持制度文档入库
- `Ticket Parsing`：解析票据图片并提取出行上下文
- `Health Check`：暴露依赖健康状态

## 架构角色

后端在整条链路中主要承担：

- 接收前端请求
- 编排 LLM、检索层与工具调用
- 管理制度检索与答案生成
- 统一返回问答结果、依据和接口状态

## 运行环境

- Python 3.12+
- PostgreSQL
- Redis
- Milvus
- OpenAI-compatible API

其中 Redis 与 Milvus 在本地演示模式下可以降级，接口会通过 `health` 或错误信息体现状态。

## 启动方式

```powershell
cd project-python
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

接口文档地址：

- Swagger UI：`http://127.0.0.1:8001/docs`
- ReDoc：`http://127.0.0.1:8001/redoc`

## 主要接口

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/` | 服务基础信息 |
| `GET` | `/api/v1/health` | 依赖健康状态 |
| `POST` | `/api/v1/chat` | 差旅问答接口 |
| `POST` | `/api/v1/documents/ingest` | 纯文本制度入库 |
| `POST` | `/api/v1/documents/ingest-file` | 文件制度入库 |
| `GET` | `/api/v1/documents/search` | 检索制度片段 |
| `POST` | `/api/v1/attachments/parse-ticket` | 解析票据图片 |

## 配置说明

建议参考 `.env.example`，常用配置包括：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`
- `VISION_MODEL`
- `DATABASE_URL`
- `REDIS_URL`
- `MILVUS_HOST`
- `MILVUS_PORT`
- `LOG_LEVEL`

## 测试

```powershell
cd project-python
.venv\Scripts\python -m pytest
```

当前测试覆盖：

- API 鉴权
- 票据解析接口
- 文档解析与入库
- RAG 检索
- 工具参数校验
- 编排相关行为
