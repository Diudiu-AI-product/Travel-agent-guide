# Diudiu Company Travel Agent Guide

企业差旅 AI Agent 项目，面向真实出差场景，支持制度问答、知识库检索、行程规划、差标校验、票据 OCR 识别、语音输入与预订协助。

这个项目的目标不是做一个普通聊天页面，而是把企业差旅中的核心链路打通：

- 先理解公司差旅制度
- 再结合用户行程信息生成建议
- 同时返回可追溯的制度依据
- 在前端以产品化工作台形式完成展示

## 项目预览

![Diudiu Company Travel Agent Guide](assets/screenshots/homepage.png)

## 项目亮点

- **RAG 知识库问答**
  - 支持制度文档切分、向量化、Milvus 检索、轻量重排与引用溯源
- **Agent 工具调用**
  - 支持行程草案生成、差旅政策校验、订票候选搜索与预订草案生成
- **多模态输入**
  - 支持票据图片 OCR 解析与语音输入入口
- **企业级后端结构**
  - FastAPI + PostgreSQL + Redis + Milvus + Docker Compose
- **产品化前端工作台**
  - React + Vite + TypeScript，支持流式回答体验、证据卡片、Glassmorphism UI
- **工程化能力**
  - API Key 鉴权、健康检查、自动化测试、可扩展文档入库脚本

## 适用场景

你可以把它理解成一个企业内部的差旅助手：

1. 员工先问清楚公司制度，比如飞机标准、酒店标准、补贴和报销要求。
2. 再告诉系统自己的出差目的地、时间和票据。
3. 系统结合知识库与工具，输出行程建议、酒店推荐方向、预订候选与制度依据。

## 当前能力

### 1. 企业制度问答

- 支持对差旅制度进行检索增强问答
- 回答时展示最匹配的一条制度依据
- 对住宿标准、交通工具、补贴、报销时限等问题做了轻量优化

### 2. OCR 票据识别

- 上传出行票据图片
- 自动提取出发地、目的地、时间、交通方式等结构化信息
- 识别结果可继续带入后续行程规划

### 3. 差旅 Agent 能力

- 行程草案生成
- 差旅政策校验
- 票务候选搜索
- 预订草案生成

### 4. 前端展示工作台

- 产品化聊天界面
- 流式回答体验
- 单条最匹配依据卡片
- 萌宠交互角色与状态反馈
- 暗黑模式支持

## 技术栈

### 后端

- Python 3.12
- FastAPI
- Pydantic
- SQLAlchemy / asyncpg
- Redis
- Milvus
- OpenAI-compatible LLM API
- Docker Compose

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
│  ├─ 07-商旅业务知识/    # 基础差旅知识文档
│  └─ 08-企业知识库/      # 企业制度 PDF / 文档
├─ comics/               # 项目配图素材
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

后端文档地址：

```text
http://127.0.0.1:8001/docs
```

### 3. 启动前端

```powershell
cd project-frontend
npm install
npm run dev
```

前端地址：

```text
http://127.0.0.1:5173
```

## 环境变量

### 后端 `project-python/.env`

至少需要这些配置：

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

### 方式 1：通过接口入库文本

接口：

```text
POST /api/v1/documents/ingest
```

### 方式 2：导入本地 PDF

```powershell
cd project-python
$env:PYTHONPATH="D:\AI_Study\travel-agent-guide\project-python"
.venv\Scripts\python.exe scripts\ingest_local_document.py "你的PDF路径" --title "制度标题" --doc-type policy
```

### 方式 3：重建纯差旅知识库

```powershell
cd project-python
$env:PYTHONPATH="D:\AI_Study\travel-agent-guide\project-python"
.venv\Scripts\python.exe scripts\rebuild_travel_knowledge.py
```

## 测试

### 后端测试

```powershell
cd project-python
.venv\Scripts\Activate.ps1
pytest
```

### 前端构建验证

```powershell
cd project-frontend
npm run build
```

## 后续可继续演进的方向

- 把当前演示版部署到线上，支持外部直接访问
- 将伪流式前端展示升级为后端真实 token 流式
- 增加更完整的审批流与多角色权限
- 接入真实酒店 / 票务供应商 API
- 提供更细粒度的多文档证据融合与重排

## GitHub 展示建议

如果你准备把它当作简历项目展示，建议仓库首页重点突出这几类信息：

- 项目定位：企业差旅 AI Agent
- 核心能力：RAG、OCR、语音、工具调用、前端工作台
- 技术栈：FastAPI / React / Milvus / Redis / PostgreSQL
- 截图：首页、聊天页、证据卡片、票据识别
- 演示方式：本地启动 / 在线演示地址

---

如果这个项目对你有帮助，欢迎点个 Star。
