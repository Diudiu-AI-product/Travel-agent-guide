# Claude Code Rust 重写分析

> 分析对象：工作区内 `{ROOT}/claude-code-rust/`，包含 **Markdown 规格目录 `spec/`** 与 **Rust 工作区 `src-rust/`**。该工程体现 **规格驱动开发（SDD）**：先以人类可读、可检索的文档固定边界与契约，再在多 crate 结构中实现，便于 **parity 检查** 与 **新人 onboarding**。

---

## 1. 为什么需要「规范先行」

TypeScript 产品快照体量巨大（可达百万行级），直接「对照抄 Rust」会导致：

- 模块边界在实现中途反复推翻；
- 工具入参与权限语义 **口头传递**，评审无法对齐；
- Ink/TUI、Bridge、OAuth 等 **横切能力** 与核心循环纠缠。

`spec/` 目录将 **入口、Query、命令、工具、UI、Bridge、常量类型** 等分卷成 **15 个 Markdown 文件**（`INDEX.md` 统计总篇幅约 **990KB** 量级），形成 **唯一真相源（SSOT）** 的文本层。Rust 代码则作为 **可执行投影**。

商旅-agent-guide 若有多团队并行（Java 后端、Python 模型、前端控制台），可借鉴：**先冻结架构说明与 API 契约**，再允许实现分叉。

---

## 2. `spec/INDEX.md`：阅读地图

索引表列出每份 spec 的 **文件名、大小、主题**。核心条目包括：

| 编号 | 文件 | 主题摘要 |
|------|------|----------|
| — | `00_overview.md` | 总览、仓库结构、数据流、权限与设置分层 |
| 01 | `01_core_entry_query.md` | `main.tsx`、`query.ts`、`QueryEngine`、历史、费用、token 预算 |
| 02 | `02_commands.md` | 100+ 斜杠命令 |
| 03 | `03_tools.md` | 40+ 工具：入参 schema、权限、输出 |
| 04 | `04_components_core_messages.md` | UI 组件与消息渲染 |
| 05 | `05_components_agents_permissions_design.md` | Agent 向导、权限对话框、设计系统 |
| 06 | `06_services_context_state.md` | 服务、上下文、状态、bootstrap |
| 07 | `07_hooks.md` | React hooks 行为 |
| 08 | `08_ink_terminal.md` | 终端框架、布局、缓冲 |
| 09 | `09_bridge_cli_remote.md` | Bridge、JWT、SSE/WebSocket |
| 10–12 | `10_utils` ~ `12_constants_types` | 工具函数与类型常量 |
| 13 | `13_rust_codebase.md` | **Rust 侧** crate、工具列表、query 循环、TUI、Bridge |

**Quick Lookup** 表支持「Where is X documented?」式检索 —— 与优秀内部 Wiki 的 **锚点索引** 同级。

---

## 3. 两阶段方法：spec → implementation

### 阶段 A：冻结契约

在 `03_tools.md` 中，每个工具都有 **输入 schema、权限、输出形状**；在 `01_core_entry_query.md` 中定义 **回合边界、历史记录、费用追踪**。未完成 spec 前，不讨论 **具体 Rust trait 名称**。

### 阶段 B：映射到 crate

`13_rust_codebase.md` 描述 Rust 工作区：**9 个 crate**、**33 个工具**（数量以 spec 为准）、query 循环、TUI、Bridge 等。实现者做 **表格对照**：spec 章节 ↔ `src-rust/crates/*/src`。

**商旅映射**：需求评审先产出 **「契约章节」**（消息 schema、审批状态机），再开 **接口 ticket**。

---

## 4. Rust 工作区结构：`src-rust/Cargo.toml`

工作区 `members` 定义多 crate，典型包括（以仓库为准）：

| Crate | 职责摘要 |
|-------|----------|
| `cli` | 进程入口、`main.rs`、OAuth 流程等 |
| `core` | 系统提示词、团队记忆同步、OAuth 配置、迁移等核心域 |
| `api` | 对外 Claude/API 抽象 |
| `query` | 查询循环、compact、协调模式、定时任务等 |
| `tools` | bash、file_read/edit、grep、mcp、agent_tool 等 |
| `commands` | 命名命令注册 |
| `mcp` | MCP 协议与资源 |
| `bridge` | 远程桥接 |
| `tui` | 终端 UI |
| `buddy` | 规范 `11_special_systems` 中的扩展向能力 |

**依赖方向** 应保证：`cli` → `query` / `tui` → `tools` / `core`，避免 **循环依赖** —— 与整洁架构 **由外向内** 一致。

---

## 5. Query 与 Coordinator：`query` crate

### 5.1 主循环

`query` crate 承载 **与 TS `query.ts` 同源** 的职责：流式响应、工具调度、compact、环境变量控制的子模式等。阅读 `lib.rs` 可把握模块拆分。

### 5.2 `coordinator.rs`：多 Worker 编排

`coordinator.rs` 定义 **Coordinator 模式**：

- 环境变量 `CLAUDE_CODE_COORDINATOR_MODE` 控制是否启用。
- `coordinator_system_prompt()` 注入 **编排者** 系统提示：并行 spawn 子 Agent、SendMessage、TaskStop、合成结果。
- `INTERNAL_COORDINATOR_TOOLS` 列出 **不得下放给 Worker** 的工具（Agent、SendMessage、TaskStop），防止 **递归失控**。

**设计启示**：商旅 **多供应商并行询价**、**多任务子会话** 可借用同一 **「编排者 vs 工作者」** 分离，但需在 **数据隔离与权限** 上额外加固。

### 5.3 其他模块

- `compact.rs`：上下文压缩。
- `cron_scheduler.rs` / `auto_dream.rs`：与规范中 **自动摘要、定时任务** 等对应（名称以源码为准）。

---

## 6. 工具 crate：一致性与扩展

`tools/src/` 下按 **一文件一工具** 或 **少数工具成组** 组织，例如 `bash.rs`、`file_read.rs`、`grep_tool.rs`、`mcp_resources.rs`、`agent_tool.rs`。

**Rust 惯用法**：

- 用 **强类型** 表达工具输入，减少 JSON 解析散落。
- 错误用 **`Result` + 具体错误枚举**，便于在上层区分 **可重试 vs 致命**。

与 TS 侧 **动态 schema** 相比，Rust 更偏 **编译期保证**；团队需在 **灵活性** 与 **严格性** 间折中。

---

## 7. Bridge 与 `bridge` crate

`09_bridge_cli_remote.md` 描述协议与传输；`bridge` crate 实现 **JWT、会话、消息路由** 等。学习重点：**Bridge 不是「多一个 HTTP 接口」**，而是 **能力矩阵 + 鉴权 + 会话粘性** 的组合。

商旅 **移动端审批** 若复用会话，需定义 **与桌面端一致的会话 ID 与审批 token 语义**。

---

## 8. TUI：`tui` crate

终端 UI 在 Rust 中独立成 crate，避免 **核心逻辑依赖 UI 细节**。spec `08_ink_terminal.md` 可与 TS Ink 实现 **对照阅读**，理解 **布局、缓冲、ANSI** 等成本。

---

## 9. 关键 Rust 模式（摘要）

1. **分 crate 隔离**：减少编译单元耦合，并行编译友好。
2. **`Result` 链**：工具失败可上传为 `tool_result` 中的 **错误内容**，供模型自我修复。
3. **环境变量特性开关**：与 TS `feature()` 不同，Rust 常用 **运行时 env**；需注意 **测试可重复性**（在测试中 `set_var` / 隔离环境）。
4. **静态字符串提示词**：`coordinator_system_prompt` 使用 `r#"..."#`，便于 **版本管理** 与 **代码审阅**。

---

## 10. 规格驱动开发的团队流程（可落地）

1. **变更先改 spec**：新工具先出现在 `03_tools.md`，含 schema 与权限。
2. **Rust PR 必须引用章节**：PR 描述链接到 spec 锚点。
3. **parity 检查**：`13_rust_codebase.md` 中的工具列表与 `tools/src` 对齐。
4. **定期合并 TS 快照与 spec**：上游产品演进时，spec 先于 Rust 更新。

---

## 11. 与 TS / Python 的三角关系

| 能力 | TS | Python 移植 | Rust |
|------|-----|-------------|------|
| 主循环 | `query.ts` | `QueryEnginePort` | `query` crate |
| 工具清单 | `Tool.ts` + 实现 | `DEFAULT_TOOLS` 等 | `tools` crate |
| 远程 | `bridge/` | 通常缺省 | `bridge` crate |

Rust 实现 **不要求** 与 Python 移植 **行级一致**，但应与 **同一 spec** 一致。

---

## 12. 性能与运维视角

- **冷启动**：Rust 二进制可显著快于 **Node/Bun + 巨型依赖图**，适合 **CI 内 Agent**、**sidecar**。
- **静态链接与分发**：单文件 CLI 更易 **企业内网下发**。
- **观测**：需在 `api` / `query` 层统一 **tracing span**（若项目已集成），与 TS `analytics` 对齐语义。

---

## 13. 对商旅-agent-guide 的启发

1. **维护一份中文/英文双语的 `ARCHITECTURE.md` + 分域 spec**，规模可小于 Claude Code，但 **结构同构**。
2. **编排模式**（Coordinator）可用于 **差旅申请拆分**：子任务查航班、子任务查酒店，主会话汇总 **政策合规性**。
3. **工具内部错误枚举** 映射为 **供应商错误码表**，便于 **客服与重试策略**。

---

## 14. 阅读顺序建议

1. `spec/INDEX.md` → `00_overview.md`
2. `01_core_entry_query.md`（前半：入口与循环）
3. `03_tools.md`（任选一工具精读）
4. `13_rust_codebase.md`
5. `src-rust/crates/query/src/coordinator.rs`
6. `src-rust/crates/tools/src/lib.rs` 与单工具文件

---

## 15. 常见误区

- **误以为 spec 是翻译文档** —— 实为 **设计权威**，代码是派生物。
- **忽略 env 开关的测试隔离** —— Coordinator 模式在 CI 中可能 **非预期开启**。
- **在 `tools` 内直接 HTTP 调模型** —— 应经 `api`/`query` 统一限流与计费。

---

## 16. 小结

`claude-code-rust` 的核心价值不在「Rust 比 TS 快」，而在 **规格驱动 + 多 crate 映射** 的 **可重复工程流程**。商旅-agent-guide 处于 **强业务规则 + 多外部系统** 环境，采用相同纪律能显著降低 **联调成本与语义纠纷**。

---

## 17. 附录：`spec` 关键数字（摘自 INDEX，供建立心理预期）

| 指标 | 量级（以 INDEX 为准） |
|------|------------------------|
| TS 文件数 | ~1,902 |
| 斜杠命令 | 100+ |
| 工具数 | 40+ |
| React hooks | 104 |
| Rust crates | 9 |
| Spec 文档总大小 | ~990 KB |

这些数字说明：**自动化索引与分卷 spec** 是 **人手管理不了的代码库** 的必要条件；商旅项目若膨胀到 **数十微服务 + 多套适配器**，同样需要 **指标化文档**。

---

*文档类型：Rust 重写与 SDD 导读；实现细节以 `claude-code-rust/` 仓库为准。*
