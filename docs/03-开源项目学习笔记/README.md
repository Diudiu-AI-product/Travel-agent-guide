# 开源项目学习笔记

## 概述

本目录汇总对 **5 类代表性开源/资料型项目** 的系统化阅读笔记，目标是把「工业级 Agent / CLI / RAG」在架构、工程实践与可运维性上的共性抽出来，并映射到 **商旅-agent-guide** 的设计取舍。

分析对象覆盖：

1. **Claude Code TypeScript 源码快照**（`claude-code-main`）：真实产品级 CLI 的模块划分、Query 主循环、工具与权限模型。
2. **Claude Code Python 移植**（`claude-code`）：洁净室式骨架移植、`QueryEnginePort` 与 **parity（对等性）** 审计思路。
3. **Claude Code Rust 重写**（`claude-code-rust`）：**规格驱动开发（SDD）**、`spec/` 与 `src-rust/` 双轨对照。
4. **HitCC 逆向文档**：针对特定版本 CLI 的 **行为级** 文档化，补足「仅有部分源码或版本不一致」时的认知盲区。
5. **nageoffer/ragent**（企业级 Agentic RAG，公开仓库）：多路检索、意图树、模型路由与全链路追踪等 **服务端 RAG 平台** 模式。

工作区根目录记为 **`{ROOT}`**，即本仓库克隆路径（例如包含 `商旅-agent-guide/`、`claude-code-main/`、`HitCC/` 等同级目录）。

---

## 项目列表

| 项目 | 语言 / 形态 | 学习重点 |
|------|----------------|----------|
| Claude Code TS 源码 | TypeScript + Bun + React/Ink | Agent Loop、QueryEngine、工具注册与发现、权限与 Feature Flag、Bridge |
| Claude Code Python 移植 | Python（+ 少量 Rust 子树） | 洁净室移植方法论、`PortManifest`、命令/工具 backlog、对照审计 |
| Claude Code Rust 重写 | Rust workspace 多 crate | `spec/` 规格先行、两阶段（契约→实现）、query/coordinator/bridge 映射 |
| HitCC 逆向文档 | Markdown + 辅助脚本 | CLI 行为分析、Prompt 分层、TUI/审批、生态（MCP/Plugin/Plan） |
| nageoffer/ragent | Java + Spring Boot + React + Milvus | 企业级 RAG 三层架构、多通道检索、意图树、熔断与追踪 |

---

## 本目录文档索引

| 文件 | 内容概要 |
|------|----------|
| [README.md](./README.md) | 总览、项目表、通用模式、阅读顺序 |
| [claude-code-ts-分析.md](./claude-code-ts-分析.md) | TS 源码架构深度导读 |
| [claude-code-python-分析.md](./claude-code-python-分析.md) | Python 移植层设计与 parity |
| [claude-code-rust-分析.md](./claude-code-rust-分析.md) | Rust 重写与 spec 体系 |
| [HitCC-逆向文档分析.md](./HitCC-逆向文档分析.md) | 逆向文档方法论与主题地图 |
| [ragent-企业级分析.md](./ragent-企业级分析.md) | 企业级 RAG 与商旅-agent-guide 对照 |

建议阅读顺序：**总览（本文）→ TS（建立「主循环+工具」心智模型）→ Rust spec（抽象边界）或 Python（移植策略）→ HitCC（行为细节）→ ragent（企业 RAG 互补视角）**。

---

## 各项目与商旅-agent-guide 的关系（一句话）

- **TS / Rust / Python 三条线** 共同说明：同一产品能力可以落在 **不同语言与运行时**，但 **Query 编排、工具契约、权限外置、可观测性** 的分层应保持一致。
- **HitCC** 提醒我们：交付给业务方时，**「一次请求里上下文如何叠层、Hook 何时触发」** 往往比「某个函数怎么写」更难讲清，需要文档化。
- **ragent** 代表 **B 端知识库 + 检索编排** 的另一极；商旅-agent-guide 若涉及 **规则校验、审批、多数据源**，可借鉴其 **意图树、追踪 ID、ETL** 等工程化手段，而非照搬 CLI 结构。

---

## 通用架构模式总结

### 分层架构

典型分层可概括为：

1. **接入层**：CLI 参数解析、`main.tsx` / `main.rs` / `main.py`、OAuth、Bootstrap。
2. **编排层**：`query.ts`、Rust `query` crate、`QueryEnginePort` —— 负责多轮对话、流式事件、工具调度前后处理。
3. **工具与命令层**：`tools/*`、斜杠命令、`findToolByName` 映射；命令偏会话控制，工具偏副作用操作。
4. **服务与横切层**：API 客户端、SessionMemory、compact、analytics、MCP 客户端等 —— **主循环瘦、服务胖**。
5. **持久化与远程面**：会话存储、Bridge、团队记忆同步。

### 工具注册 / 发现模式

- **统一抽象**：TS 侧 `Tool.ts` 定义基类与 `findToolByName`；模型输出 `tool_use` 名称映射到具体实现。
- **权限前置**：`CanUseToolFn`、审批 UI 与执行路径解耦，避免在工具内部散落策略。
- **扩展协议**：MCP 将工具能力 **进程外化**，缩小核心崩溃面。

### MCP 协议

- 在 TS 实现中，`MCPTool` 与 `services/mcp/` 协同，完成服务发现、传输与权限边界。
- 与企业 RAG（如 ragent）中的 MCP 工具调用 **概念对齐**：便于 IDE、CLI、Web 管理台 **共用同一工具抽象**。

### 记忆管理

- **工作记忆**：当前会话消息 + token 预算；`compact`、自动摘要、Reactive 特性开关。
- **长期 / 团队记忆**：SessionMemory、团队同步（具体实现随版本演进）。
- **与 RAG 的区别**：CLI 侧重 **会话与代码上下文**；RAG 平台侧重 **文档块、向量索引与业务过滤**，但「摘要一致性」「窗口边界」问题同源。

### 错误处理与恢复

- API 层：`withRetry`、Fallback、限流与模型切换。
- 用户可见错误与调试日志分流，避免把堆栈直接暴露给终端最终用户。
- **可恢复路径**：重试、跳过非关键工具、降级模型 —— 需在 SLA 层面定义默认策略。

---

## 横切关注点清单（面试与架构评审可用）

| 关注点 | 在 TS 快照中的典型落点 | 在 spec/Rust 中的落点 | 备注 |
|--------|------------------------|------------------------|------|
| Token 与压缩 | `query.ts`、`services/compact`、`tokenBudget` | `01_core_entry_query.md`、`compact` 模块 | 200K 级窗口与产品策略强相关 |
| Feature Flag | `bun:bundle` 的 `feature()` | 规范中 beta / 行为差异 | 多 SKU / 内测能力 |
| Bridge | `src/bridge/`、`09_bridge_cli_remote.md` | `bridge` crate | 远程控制与 JWT |
| 权限模型 | `types/permissions.ts` | `05_components_agents_permissions_design.md` | 与设置、审批后端联动 |
| Coordinator | UI/服务中的协调模式 | `query/coordinator.rs` | 多 Worker 编排提示词 |

---

## 学习成果如何落到商旅-agent-guide

1. **架构文档先行**：参考 `claude-code-rust/spec/INDEX.md`，为团队维护 **单一索引**，避免新人从任意文件切入导致误解。
2. **Query 与 Tool 边界写死**：编排留在引擎层，工具保持单职责；商旅场景则对应 **编排层 vs 供应链 API 适配层**。
3. **权限与审计一等公民**：不仅「能否调用模型」，还要记录 **谁在何时批准了哪类操作**（订改签、支付、超标审批）。
4. **多语言栈时维护 parity 表**：借鉴 `claude-code` 的 `port_manifest.py` / `parity_audit.py` 思路，控制语义漂移。
5. **可观测性**：TraceId、检索决策日志、模型路由状态；企业交付常因缺观测而被拒收。

---

## 版本与免责声明

- 工作区内 **TS 快照、Python 移植、Rust 重写** 可能对应 **不同上游版本**，阅读时请以 **目录内 README / spec 为准**，勿假设与线上闭源产品逐字节一致。
- **HitCC** 为社区逆向资料，用于 **学习行为边界与设计启发**，不构成官方说明。
- **ragent** 分析基于公开架构描述与常见模式，若需源码级引用请克隆官方仓库后自行对照。

---

## 附录：工作区快速路径

| 项目 | 根路径（相对 `{ROOT}`） |
|------|-------------------------|
| TS 源码快照 | `claude-code-main/` |
| Python 移植 | `claude-code/src/` |
| Rust 规范与实现 | `claude-code-rust/spec/`、`claude-code-rust/src-rust/` |
| HitCC 文档 | `HitCC/docs/`、`HitCC/recovery_tools/` |
| 商旅-agent-guide 主文档 | `商旅-agent-guide/docs/` |

---

## 术语与缩写（阅读各分册前可速览）

| 术语 | 含义 |
|------|------|
| Query / QueryEngine | 与模型交互的一轮或多轮编排主路径，含流式响应、工具结果回灌、compact 等 |
| tool_use / tool_result | 模型侧「调用工具」与运行侧「返回结果」的成对消息，构成 Agent 闭环 |
| compact | 上下文压缩：在 token 预算压力下对历史消息做摘要或裁剪 |
| Bridge | 本地 CLI/REPL 与远程控制端之间的受控通道（JWT、SSE/WebSocket 等） |
| MCP | Model Context Protocol，工具与资源的外置协议化集成方式 |
| Feature Flag | 编译期或运行时开关，用于裁剪 SKU、内测能力或降低攻击面 |
| Parity / 对等性 | 多语言移植时，TS↔Py↔Rust 行为与文件映射的可追溯对齐 |
| SDD | Spec-Driven Development，先写可读规范再写实现 |
| RAG | Retrieval-Augmented Generation，检索增强生成 |
| Coordinator | 多 Worker/子 Agent 编排模式，主会话负责任务分解与汇总 |

---

## 分册文档章节导航（便于检索）

### claude-code-ts-分析.md

- 入口与冷启动优化侧效应
- Query 主循环与 `query/` 子目录职责
- 工具系统：`Tool.ts`、Bash/MCP/Agent 子目录
- 命令聚合与 Feature Flag
- 服务层：API、SessionMemory、compact
- Bridge 与权限类型
- 对商旅-agent-guide 的可迁移结论

### claude-code-python-分析.md

- `QueryEngineConfig` / `QueryEnginePort` / `TurnResult`
- `PortManifest` 与模块统计逻辑
- 命令与工具 backlog 的「清单式」移植
- `parity_audit` 与文件名映射
- Rust 子树 `rusty-claude-cli`、`compat-harness` 的定位
- 与 TS 全量实现的差异与取舍

### claude-code-rust-分析.md

- `spec/INDEX.md` 与 15 份规范文档的阅读顺序
- `src-rust` 多 crate：`cli`、`core`、`query`、`tools`、`mcp`、`bridge`、`tui` 等
- `coordinator.rs` 与并行 Worker 语义
- 规格与代码的 parity 检查方法
- 关键 Rust 惯用法（错误类型、异步边界等摘要）

### HitCC-逆向文档分析.md

- 文档树：`01-runtime` / `02-execution` / `03-ecosystem` / `04-rewrite` / `05-appendix`
- Prompt 组装与上下文分层（精读建议）
- TUI、审批、Plan、MCP、Plugin、Skill 子主题
- `recovery_tools` 脚本与证据链
- 与源码快照交叉验证的注意点

### ragent-企业级分析.md

- framework / infra-ai / bootstrap 三层（概念）
- 多通道检索与意图树
- 模型路由与熔断
- 入库 ETL 与全链路追踪
- 设计模式映射
- **ragent vs 商旅-agent-guide** 对照表

---

## 学习检查清单（自测）

在阅读完本分册后，可尝试 **闭卷回答** 以下问题：

1. 从用户输入到 `tool_result` 再进入下一轮模型请求，**数据流**经过哪些主要模块？
2. **权限**是在哪一层决策的？工具内部与服务层如何分工？
3. **compact** 与 **SessionMemory** 分别解决什么问题？能否互相替代？
4. 若要把 CLI Agent 能力接到 **Web 管理台**，Bridge 或类 Bridge 方案要解决哪些 **安全与状态** 问题？
5. 企业 RAG（ragent 类）与 **代码助手 CLI** 在 **检索对象、记忆形态、合规重点** 上有何本质不同？

---

## 维护说明

- 新增工作区项目时：在本 README **项目列表** 与 **附录路径** 中各增一行，并考虑是否新增独立 `*-分析.md`。
- 上游大版本升级时：在分册文首更新 **适用版本/日期**，并在 HitCC 相关章节标注 **是否与当前源码快照一致**。
- 避免在笔记中粘贴 **密钥、内网 endpoint、客户数据**；示例用占位符。

---

## 延伸阅读（概念层，非强制）

- Agent 分层与「编排 vs 工具」边界，可与经典 **ReAct / Plan-and-Execute** 文献对照，但工业代码中往往 **更细粒度**（Hook、审批、多模态附件）。
- **商旅** 领域可补充阅读：差标规则引擎、审批流（BPMN）、企业支付与发票接口的 **幂等与对账** —— 与 Agent 的「可恢复错误处理」同一脉络。

---

*本索引与分册笔记同步维护；深入细节请参阅同目录下各 `*-分析.md` 专文。*
