# Diudiu Company Travel Agent Guide

企业差旅 AI Agent 项目，聚焦制度问答、RAG 检索、行程规划、差标校验与产品化前端展示。

## 项目概述

这个项目面向企业出差场景，目标是把一条完整的差旅智能助手链路跑通：

- 先理解企业差旅制度
- 再结合用户的出差信息生成建议
- 同时返回可追溯的制度依据
- 在前端以工作台形式完成展示

## 项目预览

![Diudiu Company Travel Agent Guide](assets/screenshots/homepage.png)

## 核心能力

- **制度问答**
  - 基于企业差旅制度进行检索增强问答
- **RAG 检索**
  - 支持文档切分、向量化、Milvus 检索与轻量重排
- **Agent 工具调用**
  - 支持行程草案生成、差旅政策校验、订票候选搜索与预订草案生成
- **前端工作台**
  - 提供流式回答体验、单条依据卡片与产品化 UI 展示
- **工程化支撑**
  - 包含 API Key 鉴权、健康检查、自动化测试与 Docker Compose 环境

## 技术栈

### 后端

- Python 3.12
- FastAPI
- Pydantic
- SQLAlchemy / asyncpg
- Redis
- PostgreSQL
- Milvus

### 前端

- React 19
- TypeScript
- Vite
- 原生 CSS 动效与玻璃态 UI

## 项目结构

```text
travel-agent-guide/
├─ project-python/       # FastAPI 后端
├─ project-frontend/     # React 前端工作台
├─ docs/
│  └─ 08-企业知识库/      # 企业制度 PDF / 文档
├─ README.md
└─ .gitignore
```

## 本地启动

### 1. 启动依赖服务

```powershell
cd project-python
docker compose up -d postgres redis etcd minio milvus-standalone
```

### 2. 启动后端

```powershell
cd project-python
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8001
```

后端接口文档：

```text
http://127.0.0.1:8001/docs
```

### 3. 启动前端

```powershell
cd project-frontend
npm install
npm run dev
```

前端页面：

```text
http://127.0.0.1:5173
```

## 环境变量

### 后端 `project-python/.env`

```env
APP_API_KEY=your-demo-key
OPENAI_API_KEY=your-model-key
OPENAI_BASE_URL=your-compatible-base-url
OPENAI_MODEL=your-chat-model
EMBEDDING_MODEL=your-embedding-model
VISION_MODEL=your-vision-model
DATABASE_URL=postgresql+asyncpg://travel:travel@localhost:5432/travel
REDIS_URL=redis://localhost:6379/0
MILVUS_HOST=localhost
MILVUS_PORT=19530
```

### 前端 `project-frontend/.env.local`

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
VITE_APP_API_KEY=your-demo-key
```

## 知识库导入

### 导入本地 PDF

```powershell
cd project-python
$env:PYTHONPATH="D:\AI_Study\travel-agent-guide\project-python"
.venv\Scripts\python.exe scripts\ingest_local_document.py "你的PDF路径" --title "制度标题" --doc-type policy
```

### 重建纯差旅知识库

```powershell
cd project-python
$env:PYTHONPATH="D:\AI_Study\travel-agent-guide\project-python"
.venv\Scripts\python.exe scripts\rebuild_travel_knowledge.py
```

## 测试

### 后端

```powershell
cd project-python
.venv\Scripts\Activate.ps1
pytest
```

### 前端

```powershell
cd project-frontend
npm run build
```

## 后续可演进方向

- 将本地演示版部署到线上
- 接入真实票务 / 酒店供应商 API
- 增强多文档证据融合与重排
- 将当前前端流式展示升级为后端真实 token 流式
