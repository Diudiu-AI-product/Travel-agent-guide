# Diudiu Company Travel Agent Guide

企业差旅 AI Agent 项目，围绕真实出差场景构建，聚焦制度问答、RAG 检索、行程规划、差标校验与产品化前端展示。

## Overview

这个项目的目标不是单纯做一个聊天页面，而是打通一条完整的企业差旅助手链路：

- 理解企业差旅制度
- 结合用户出差信息生成建议
- 返回可追溯的制度依据
- 通过前端工作台完成可视化展示

## Preview

![Diudiu Company Travel Agent Guide](assets/screenshots/homepage.png)

## Core Features

- **Policy Q&A**
  - 基于企业差旅制度完成检索增强问答
- **RAG Retrieval**
  - 支持文档切分、向量化、Milvus 检索与轻量重排
- **Agent Tooling**
  - 支持行程草案生成、差旅政策校验、订票候选搜索与预订草案生成
- **Frontend Workspace**
  - 提供流式回答体验、单条依据卡片与产品化 UI 展示
- **Engineering**
  - 包含 API Key 鉴权、健康检查、自动化测试与 Docker Compose 环境

## Tech Stack

### Backend

- Python 3.12
- FastAPI
- Pydantic
- SQLAlchemy / asyncpg
- PostgreSQL
- Redis
- Milvus

### Frontend

- React 19
- TypeScript
- Vite
- Native CSS motion and glassmorphism UI

## Repository Structure

```text
travel-agent-guide/
├─ project-python/       # FastAPI backend
├─ project-frontend/     # React frontend workspace
├─ docs/
│  └─ 08-企业知识库/      # enterprise travel policy PDFs and source docs
├─ assets/
│  └─ screenshots/       # project screenshots used in README
├─ README.md
└─ .gitignore
```

## Requirements

在本地运行或二次开发前，建议准备以下环境：

- Python 3.12+
- Node.js 20+
- Docker Desktop
- 一个兼容 OpenAI API 的模型服务

## Setup Notes

项目包含两个主要子模块：

- `project-python`
  - 负责对话编排、知识库检索、工具调用与后端接口
- `project-frontend`
  - 负责产品化工作台界面与交互展示

如果你要在本地运行、安装依赖或调整环境变量，建议分别查看这两个目录中的说明文件与配置示例：

- `project-python/.env.example`
- `project-frontend/.env.example`

## Knowledge Base

当前仓库保留了企业知识库目录：

- `docs/08-企业知识库`

可用于制度文档入库、向量检索和差旅问答验证。

## Testing

项目已包含后端测试与前端构建校验能力，适合继续扩展和部署。

## Roadmap

- 部署在线演示版
- 接入真实票务 / 酒店供应商 API
- 增强多文档证据融合与重排
- 将前端流式展示升级为后端真实 token 流式
