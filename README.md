# Diudiu Enterprise Travel Assistant

<p align="center">
  <img src="https://img.shields.io/badge/阶段-Production--Style%20Prototype-0f766e?style=for-the-badge" alt="stage badge" />
  <img src="https://img.shields.io/badge/后端-FastAPI-059669?style=for-the-badge&logo=fastapi&logoColor=white" alt="fastapi badge" />
  <img src="https://img.shields.io/badge/前端-React%2019-2563eb?style=for-the-badge&logo=react&logoColor=white" alt="react badge" />
  <img src="https://img.shields.io/badge/语言-TypeScript%20%2B%20Python-1d4ed8?style=for-the-badge" alt="language badge" />
  <img src="https://img.shields.io/badge/检索-RAG%20%2B%20Milvus-7c3aed?style=for-the-badge" alt="rag badge" />
</p>

<p align="center">
  <strong>面向企业差旅场景的 AI 助手，支持制度问答、行程建议、合规校验、票据解析与依据溯源。</strong>
</p>

<p align="center">
  <strong>Diudiu 企业差旅助手</strong> 是一个偏产品化展示的企业 AI 项目原型，目标不是做通用聊天页，而是把差旅制度理解、出行建议、合规提示和证据返回整合进一套可运行、可演示、可继续扩展的工作流。
</p>

---

## 项目简介

在企业差旅场景里，员工、行政和审批角色经常会反复遇到这些问题：

- 这次出差适用哪条制度？
- 当前行程是否可能超标或触发审批？
- 上传票据后，系统能否自动补全出行上下文？
- 回答能否附带真实制度依据，而不是只给一段结论？

`Diudiu Enterprise Travel Assistant` 就是围绕这条链路构建的。它把 `Policy Q&A`、`Itinerary Planning`、`Compliance Check`、`Ticket Parsing` 和 `Evidence Retrieval` 串成一个完整的企业差旅助手体验。

---

## 预览

![Diudiu Enterprise Travel Assistant](assets/screenshots/homepage.png)

---

## 核心能力

| 能力 | 说明 | 价值 |
|---|---|---|
| `Policy Q&A` | 基于企业制度文档回答差旅相关问题 | 降低人工查制度成本 |
| `Itinerary Planning` | 根据出差意图生成路线、住宿和后续建议 | 加快出差准备 |
| `Compliance Check` | 提示预算、审批、报销相关的合规风险 | 提高制度一致性 |
| `Ticket Parsing` | 从票据图片中提取路线和时间信息 | 让文档输入和行程建议联动 |
| `Evidence Retrieval` | 返回匹配到的制度片段作为依据 | 提高结果可追溯性 |

---

## 项目定位

这个项目最适合对外包装成：

> **一个面向企业内部差旅流程的 production-style AI assistant**

这意味着它的重点是：

- 更偏产品体验，而不是单纯模型调用
- 更偏垂直场景，而不是通用聊天
- 更偏证据驱动，而不是只给答案
- 更适合作品集与 GitHub 展示，同时对“原型阶段”保持诚实

推荐放在 GitHub 仓库描述里的文案：

> Enterprise-oriented AI assistant for policy-aware travel planning, compliance validation, and document-backed travel support.

---

## 业务流程

```mermaid
flowchart LR
    A["员工提问<br/>或上传票据图片"] --> B["提取出差意图<br/>补全票据信息"]
    B --> C["从知识库检索制度上下文"]
    C --> D["生成行程建议与合规提示"]
    D --> E["返回答案与匹配依据"]
    E --> F["在前端工作台展示结果"]
```

---

## 架构概览

```mermaid
flowchart TB
    UI["React 前端工作台"] --> API["FastAPI 后端接口"]
    API --> ORCH["Travel Orchestrator"]
    ORCH --> LLM["OpenAI-compatible LLM"]
    ORCH --> RAG["Embedding + Retrieval"]
    ORCH --> TOOL["Travel / Policy / Ticket Tools"]
    RAG --> MILVUS["Milvus Vector Store"]
    RAG --> DOCS["企业制度文档"]
    API --> OBS["Health Check / Logging / Auth"]
```

---

## 模块说明

### 前端工作台

前端不是单纯聊天页，而是偏产品化的演示工作台，当前主要承担：

- 快捷提问入口
- 票据上传入口
- 差旅问答展示
- 制度依据展示
- 健康状态与交互反馈

### 后端接口

后端当前暴露的核心接口包括：

- `/api/v1/chat`
- `/api/v1/health`
- `/api/v1/documents/ingest`
- `/api/v1/documents/ingest-file`
- `/api/v1/documents/search`
- `/api/v1/attachments/parse-ticket`

### 知识检索链路

检索链路负责：

- 文档解析
- 文本切分
- Embedding 生成
- Milvus 向量检索
- 轻量重排

### 票据解析链路

票据解析能力用于：

- 提取出发地 / 目的地线索
- 识别出行时间上下文
- 把票据结果回灌到后续差旅建议里

---

## 仓库结构

```text
travel-agent-guide/
├─ assets/
│  └─ screenshots/
│     └─ homepage.png
├─ docs/
│  └─ 08-企业知识库/
│     ├─ GG2020720135754154.pdf
│     └─ 6381820266236876091047531_pengh.pdf
├─ project-frontend/
│  ├─ src/
│  ├─ package.json
│  └─ README.md
├─ project-python/
│  ├─ app/
│  ├─ scripts/
│  ├─ tests/
│  ├─ requirements.txt
│  └─ README.md
└─ README.md
```

---

## 技术栈

### 后端

- Python 3.12
- FastAPI
- Pydantic
- SQLAlchemy / asyncpg
- Redis
- Milvus
- OpenAI-compatible API

### 前端

- React 19
- TypeScript
- Vite
- 原生 CSS 交互样式

### 工程化

- Pytest
- Docker Compose
- `.env` 配置

---

## 本地启动

### 环境要求

在本地运行前，建议准备：

- Python 3.12+
- Node.js 20+
- Docker Desktop
- 一个 OpenAI-compatible API 服务

环境变量模板位于：

- `project-python/.env.example`
- `project-frontend/.env.example`

### 启动后端

```powershell
cd project-python
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

### 启动前端

```powershell
cd project-frontend
npm install
npm run dev
```

### 默认访问地址

- 前端：`http://127.0.0.1:5173`
- 后端：`http://127.0.0.1:8001`
- API Docs：`http://127.0.0.1:8001/docs`

---

## 配置说明

后端常用配置包括：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`
- `DATABASE_URL`
- `REDIS_URL`
- `MILVUS_HOST`
- `MILVUS_PORT`

前端常用配置包括：

- `VITE_API_BASE_URL`
- `VITE_APP_API_KEY`

---

## 测试与校验

### 后端测试

```powershell
cd project-python
.venv\Scripts\python -m pytest
```

### 前端构建校验

```powershell
cd project-frontend
npm run build
```

当前后端测试主要覆盖：

- API 鉴权
- 文档入库
- 票据解析接口
- RAG 检索
- 编排与工具调用相关行为

---

## 演示范围说明

为了保证项目包装真实可信，这里明确当前边界：

- 这是一个 **production-style prototype**，不是对外宣称已正式商用的大规模系统
- 票务与酒店侧尚未接入真实供应商 API
- 检索效果依赖本地导入的制度文档
- 在本地演示模式下，Redis 或 Milvus 可以处于降级状态

---

## Roadmap

- [ ] 返回更结构化的差旅建议结果，方便前端分模块展示
- [ ] 增强合规判断与审批提示逻辑
- [ ] 扩展票据与更多出行文档的解析能力
- [ ] 接入真实票务 / 酒店供应商 API
- [ ] 提升制度检索与重排质量
- [ ] 继续打磨更像企业产品的工作台体验

---

## License

当前仓库遵循根目录中的 [LICENSE](LICENSE) 说明。
