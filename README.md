# 商旅-agent-guide

> 面向小白的企业级 AI Agent 学习 + 实战 + 面试一体化开源项目

<p align="center">
  <img src="comics/07-商旅场景.png" width="600" alt="商旅Agent漫画"/>
</p>

## 项目简介

**商旅-agent-guide** 以"智能商旅差旅助手"为业务场景，构建企业级多智能体系统。项目提供 **Python / Java / Go** 三语言实现，配套 **200+ 面试题**、**STAR 面试稿**、**简历模板**和**哆啦A梦风格漫画**，帮助你从零到一掌握 AI Agent 技术并拿到心仪的 offer。

### 为什么选择这个项目？

| 痛点 | 本项目解决方案 |
|------|--------------|
| 简历千篇一律（商城、外卖） | 企业级 AI Agent 项目，区分度拉满 |
| 面试被问 Agent 答不上来 | 200+ 八股文 + STAR 面试稿 + 100+ 深度问答 |
| Demo 级项目不敢写简历 | 多智能体编排、RAG、MCP、熔断降级，对标大厂生产系统 |
| 只会 Python 或只会 Java | 三语言对齐实现，按你的技术栈选择 |
| 技术文档看不懂 | 哆啦A梦漫画 + 零基础学习路线，小白友好 |

---

## 核心架构

```
用户输入
  │
  ▼
┌─────────────────────────────────────────────┐
│              API 网关 (FastAPI/Spring/Gin)    │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│              Agent 编排器                     │
│  ┌─────────────────────────────────────┐    │
│  │         意图识别引擎                   │    │
│  │  ┌──────────┐  ┌──────────────┐    │    │
│  │  │ 快车道    │  │  慢车道       │    │    │
│  │  │ 规则引擎  │  │  LLM 分类    │    │    │
│  │  └──────────┘  └──────────────┘    │    │
│  └─────────────────────────────────────┘    │
│                    │                         │
│     ┌──────┬──────┼──────┬──────┐           │
│     ▼      ▼      ▼      ▼      ▼           │
│  ┌─────┐┌─────┐┌─────┐┌─────┐┌─────┐       │
│  │行程  ││信息  ││差标  ││预订  ││知识库│       │
│  │规划  ││查询  ││管控  ││下单  ││RAG  │       │
│  │Agent││Agent││Agent││Agent││Agent│       │
│  └─────┘└─────┘└─────┘└─────┘└─────┘       │
└─────────────────────────────────────────────┘
        │              │              │
   ┌────┴────┐   ┌────┴────┐   ┌────┴────┐
   │工具注册表│   │记忆管理  │   │模型路由  │
   │ / MCP   │   │短期+长期 │   │熔断+降级│
   └─────────┘   └─────────┘   └─────────┘
```

### 核心技术亮点

| 模块 | 技术实现 | 面试考点 |
|------|----------|----------|
| 意图识别 | 快慢车道（规则引擎 + LLM 分类） | Multi-Agent 路由策略 |
| Agent 编排 | ReAct / Planner / Reflection 动态选择 | Agent Loop 设计模式 |
| RAG | 多通道并行检索 + 重排序流水线 | 检索策略、Chunk、Embedding |
| 记忆 | 短期滑动窗口 + 长期向量 + 摘要压缩 | Token 控制与上下文管理 |
| Prompt | 动态状态机驱动的 Prompt 组装 | 上下文工程 |
| 工具 | 工具注册表 + MCP 协议 | Function Calling |
| 模型 | 多供应商路由 + 三态熔断器 + 首包探测 | 高可用架构 |
| 可观测 | 全链路 Trace + 指标采集 | 生产级监控 |
| 商旅领域 | 出差申请、行程规划、差标管控 | 业务建模能力 |

---

## 项目导航

### 📖 学习资料

| 模块 | 内容 | 链接 |
|------|------|------|
| 学习路线图 | 零基础 → Agent 工程师（7-9 个月） | [docs/00-学习路线图](docs/00-学习路线图/README.md) |
| 面试八股文 | 九大模块 200+ 题 | [docs/01-面试八股文](docs/01-面试八股文/README.md) |
| 企业招聘分析 | 2026 大厂 JD 解读 | [docs/02-企业招聘分析](docs/02-企业招聘分析/README.md) |
| 开源项目笔记 | Claude Code / ragent 架构分析 | [docs/03-开源项目学习笔记](docs/03-开源项目学习笔记/README.md) |
| 简历模板 | Python / Java / Go 三版本 | [docs/04-简历模板](docs/04-简历模板/README.md) |
| STAR 面试稿 | 3 分钟项目介绍 + 技术难点 | [docs/05-STAR面试稿](docs/05-STAR面试稿/README.md) |
| 面试问答集 | 100+ 题 STAR 式深度回答 | [docs/06-面试问答集](docs/06-面试问答集/README.md) |
| 商旅业务知识 | 差旅行业 + 业务流程 + 差标管控 | [docs/07-商旅业务知识](docs/07-商旅业务知识/README.md) |

### 💻 实战项目

| 语言 | 技术栈 | 状态 | 链接 |
|------|--------|------|------|
| Python | FastAPI + AsyncIO + Pydantic | 完整实现 | [project-python](project-python/README.md) |
| Java | Spring Boot 3 + Spring AI + MyBatis Plus | 完整实现 | [project-java](project-java/README.md) |
| Go | Gin + Go 1.22 + Viper | 完整实现 | [project-go](project-go/README.md) |

### 🎨 漫画插图

哆啦A梦风格漫画穿插在各文档中，用生动形象的方式讲解技术概念：

| 漫画 | 讲解内容 |
|------|----------|
| [什么是Agent](comics/01-什么是Agent.png) | Agent 四大核心组件 |
| [ReAct循环](comics/02-ReAct循环.png) | 思考 → 行动 → 观察 |
| [RAG检索流程](comics/03-RAG检索流程.png) | 多路检索 + 重排序 |
| [工具调用与MCP](comics/04-工具调用与MCP.png) | Function Calling 与 MCP 协议 |
| [记忆系统](comics/05-记忆系统.png) | 短期记忆 + 长期记忆 |
| [多智能体协作](comics/06-多智能体协作.png) | Handoffs + Routing 模式 |
| [商旅场景](comics/07-商旅场景.png) | 差旅助手业务全景 |
| [快慢车道](comics/08-快慢车道.png) | 意图识别分层策略 |
| [面试场景](comics/09-面试场景.png) | Agent 面试现场 |
| [项目架构全景](comics/10-项目架构全景.png) | 系统架构全景图 |

---

## 快速开始

### Python 版本

```bash
cd project-python
cp .env.example .env
# 编辑 .env 填入你的 API Key
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Java 版本

```bash
cd project-java
# 编辑 application.yml 填入你的 API Key
mvn clean package -DskipTests
java -jar target/travel-agent-1.0.0.jar
```

### Go 版本

```bash
cd project-go
cp config.example.yaml config.yaml
# 编辑 config.yaml 填入你的 API Key
go build -o server ./cmd/server
./server
```

---

## 八股文速览

| 模块 | 核心知识点 | 题量 |
|------|-----------|------|
| 基础概念 | Agent 定义、ReAct、Planning、Reflection | 25+ |
| 核心框架 | AgentScope、LangGraph、LangChain 对比 | 20+ |
| RAG 技术 | 检索增强生成全链路 | 30+ |
| 工具调用 | MCP、Function Calling、Tool Use | 20+ |
| 记忆系统 | 短期/长期记忆、会话管理 | 20+ |
| 多智能体 | Handoffs、Routing、混合模式 | 25+ |
| 大模型基础 | Transformer、Attention、Embedding | 20+ |
| 工程化实践 | 熔断降级、限流、链路追踪 | 25+ |
| Prompt 工程 | 动态状态机、CoT、Few-shot | 20+ |

---

## 面试备考路径

```
第 1 周：阅读学习路线图，了解全貌
    │
第 2-3 周：精读八股文九大模块
    │
第 4-5 周：跑通项目代码（选一个语言版本）
    │
第 6 周：研读开源项目学习笔记
    │
第 7 周：准备简历 + 背 STAR 面试稿
    │
第 8 周：刷面试问答集 + 模拟面试
```

---

## 技术栈总览

| 层面 | Python 版 | Java 版 | Go 版 |
|------|-----------|---------|-------|
| Web 框架 | FastAPI | Spring Boot 3 | Gin |
| 异步/并发 | AsyncIO | CompletableFuture + @Async | Goroutine |
| 配置管理 | Pydantic Settings | Spring Config + YAML | Viper |
| 数据库 | PostgreSQL (asyncpg) | MySQL (MyBatis Plus) | PostgreSQL (pgx) |
| 缓存 | Redis (aioredis) | Redis (Redisson) | Redis (go-redis) |
| 向量库 | Milvus (pymilvus) | Milvus (Java SDK) | Milvus (milvus-sdk-go) |
| LLM 客户端 | OpenAI SDK | Spring AI | go-openai |
| 链路追踪 | OpenTelemetry | Spring AOP + Micrometer | OpenTelemetry |
| 容器化 | Docker + Compose | Docker + Compose | Docker + Compose |

---

## 项目结构

```
商旅-agent-guide/
├── README.md                 # 你正在看的这个文件
├── LICENSE                   # MIT License
├── docs/                     # 学习资料（八股文、简历、STAR、问答集）
├── comics/                   # 哆啦A梦风格漫画插图
├── project-python/           # Python 版本（FastAPI）
├── project-java/             # Java 版本（Spring Boot 3）
├── project-go/               # Go 版本（Gin）
└── assets/                   # 架构图、流程图
```

---

## 贡献指南

欢迎提交 Issue 和 PR！无论是修复错误、补充面试题、还是改进代码，都非常欢迎。

## 许可证

本项目采用 [MIT License](LICENSE) 开源。

学习资料部分仅供个人学习使用，请勿用于商业用途。

---

> 如果这个项目对你有帮助，请给个 Star 支持一下！
