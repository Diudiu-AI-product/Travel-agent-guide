# Claude Code Python 移植分析

> 分析对象：工作区内 `{ROOT}/claude-code/`，以 Python 为主的 **洁净室式（clean-room）移植/骨架工程**，常与社区所称 **Claw Code** 类命名一并讨论。目标是在 **不依赖完整 TS 栈** 的前提下复现「入口 → QueryEngine → 工具/命令」的主骨架，并保留 **TS↔Py 文件名与行为** 的可追溯对照能力。

---

## 1. 洁净室移植方法论：我们在学什么

**洁净室** 在软件工程里通常指：在 **不直接复制受版权保护的源码** 的前提下，通过 **规格、行为描述、公开接口** 重新实现。本仓库的 Python 侧并非简单 `transpile`，而是：

1. **显式列出移植范围**（哪些模块已有 Python 对应物、哪些仍是 backlog）。
2. **用数据结构表达「编排结果」**（如一轮对话的 `TurnResult`），而不是隐式散落在 print 语句里。
3. **维护 manifest / audit**，让「覆盖率」与 **文件级映射** 可被脚本检查。

对商旅-agent-guide 的启示：若存在 **Java 主服务 + Python 侧模型编排** 或 **多团队并行迁移**，同样需要 **清单 + 自动化审计**，否则语义漂移不可避免。

---

## 2. 入口与运行时组装

### 2.1 `src/main.py`

CLI 入口负责 **参数解析** 并构造或恢复 **QueryEnginePort**（见下节）。阅读时应关注：默认配置从何处注入、会话如何从磁盘恢复、与 `TranscriptStore` 的衔接。

### 2.2 `src/runtime.py`

运行时模块将 **`QueryEngineConfig`** 与 **`QueryEnginePort`** 组装起来，是 **依赖注入的粗粒度入口**。工业项目里，这一层往往还承担 **日志上下文、租户 ID、特性开关** 的绑定 —— Python 移植里若未展开，可在自家项目中补足。

---

## 3. Query 引擎核心：`query_engine.py`

### 3.1 `QueryEngineConfig`

配置项（摘自实现思路，具体默认值以源码为准）包括：

- `max_turns`：最大对话轮数防护，避免死循环消耗配额。
- `max_budget_tokens`：与 TS 侧 token 预算 **概念对齐** 的简化版。
- `compact_after_turns`：触发压缩策略的阈值（若实现完整 compact，会与 TS `services/compact` 对应）。
- `structured_output` / `structured_retry_limit`：结构化输出与重试 —— 企业场景中常用于 **JSON schema 工具结果**。

商旅-agent-guide 在 **订票/改签** 场景可映射：**最大重试、单次会话最大步数、结构化供应商响应**，均属同类配置。

### 3.2 `QueryEnginePort`

`QueryEnginePort` 是 Python 侧的 **编排门面**，字段包括：

- `manifest: PortManifest`：移植清单（见第 4 节）。
- `config: QueryEngineConfig`。
- `session_id`：会话标识。
- `mutable_messages`：可变消息列表。
- `permission_denials`：权限拒绝记录，便于审计与对模型反馈。
- `total_usage: UsageSummary`：token 用量累计。
- `transcript_store: TranscriptStore`：转写/持久化存储。

**工厂方法**：

- `from_workspace()`：基于当前工作区构建 `build_port_manifest()`。
- `from_saved_session(session_id)`：从 `load_session` 恢复历史，重建 `TranscriptStore`。

这体现了 **「Port」** 一词的含义：**对外暴露的稳定接口**，底层实现可替换（内存 vs 磁盘、真实 API vs mock）。

### 3.3 `TurnResult` 与 `submit_message`

`submit_message` 接收用户 `prompt` 以及本轮匹配到的 **命令、工具、被拒绝的工具**，返回 **`TurnResult`**：包含输出文本、匹配项、拒绝项、用量与 `stop_reason`。

**学习重点**：把 **一轮交互的产出** 凝成 **不可变结果对象**，便于：

- 单测断言；
- 与上游 TS 行为 diff；
- 接入日志与 **TraceId**（可自行扩展）。

---

## 4. 移植清单：`port_manifest.py`

`PortManifest` 由 `build_port_manifest()` 生成：

- 扫描 `src_root` 下所有 `.py` 文件计数。
- 按 **顶层包名** 聚合文件数量，形成 `Subsystem` 列表。
- `to_markdown()` 输出人类可读的 **移植报告**。

`notes` 字典为关键模块提供 **固定注释**（如 `main.py` → CLI 入口、`query_engine.py` → 编排摘要层）。这是 **自文档化移植范围** 的轻量实现 —— 无需外部 Wiki 即可在 CI 中生成报表。

**商旅-agent-guide 可复用**：对 `adapter/`、`policy/`、`supplier/` 等包做同样统计，生成 **「模块成熟度」看板**。

---

## 5. 工具与命令：`tools.py`、`commands.py`、`command_graph.py`

Python 侧 `Tool.py` 往往采用 **清单式 `ToolDefinition`**（如 `DEFAULT_TOOLS`），与 TS 侧 **完整 Tool 基类 + 重型运行时** 不同。这是 **刻意的范围控制**：

- 先对齐 **名称、schema、文档字符串**；
- 再逐步填充 **真实执行逻辑**。

`command_graph.py` 表达 **命令之间的图结构或分发关系**（具体以源码为准），便于后续扩展 **斜杠命令** 或 **子命令 CLI**。

---

## 6. 对等性审计：`parity_audit.py`

`parity_audit.py` 与 TS 文件名建立映射（例如 `QueryEngine.ts` ↔ `QueryEngine.py`），用于：

1. **检查遗漏**：TS 已存在而 Py 未建文件的模块。
2. **版本升级**：上游重命名文件时，映射表冲突可被发现。
3. **团队沟通**：评审时可说「parity 表第 N 行仍为空」。

企业多语言栈中，这是 **比口头承诺更可靠** 的契约。

---

## 7. 兼容别名：`QueryEngine.py`

若存在 `QueryEngineRuntime` 对 `QueryEnginePort` 的 **薄封装**，其目的通常是：

- 兼容旧 import 路径；
- 或提供 **同步/异步** 两套外观。

阅读时确认 **哪一个是推荐入口**，避免双轨长期分裂。

---

## 8. Rust 子树：`rust/crates/`

仓库内常见两个方向：

### 8.1 `rusty-claude-cli`

偏 **CLI/TUI 实验或性能路径**：`main.rs`、`app.rs`、`args.rs`、`input.rs`、`render.rs`。与 Python 并存说明：**热路径可用 Rust 重写**，而编排逻辑仍留在 Python —— 与 manycodebases 的 **混合运行时** 策略一致。

### 8.2 `compat-harness`

**兼容性测试 harness**：对行为对齐做自动化断言。商旅-agent-guide 在对接 **供应商沙箱 vs 生产** 时，同样需要 **契约测试** 套件。

---

## 9. 与 TypeScript 全量实现的差异

| 维度 | TS 产品快照 | Python 移植 |
|------|-------------|-------------|
| UI | 完整 Ink/React | 通常简化或缺失 |
| 工具实现 | 40+ 工具完整逻辑 | 清单 + backlog 为主 |
| 服务层 | analytics、voice、bridge 全量 | 选做 |
| 权限 UI | 完整对话框 | 可能简化为记录 `PermissionDenial` |
| 目标 | 可发布产品 | 架构学习与 parity |

**结论**：Python 移植的价值 **不在于功能 parity**，而在于 **过程 parity** —— 证明团队能 **系统化复刻骨架**。

---

## 10. 错误处理与测试

`tests/` 下若有 `test_porting_workspace.py` 等，通常验证：

- manifest 生成是否稳定；
- 会话恢复是否 **幂等**；
- `submit_message` 在边界条件下（`max_turns`）是否 **可预测**。

商旅-agent-guide 应要求：**任何编排 API** 在非法状态下返回 **明确 `stop_reason`**，而非抛未捕获异常。

---

## 11. 安全与依赖

Python 侧若执行外部命令或读写文件，需单独评估 **与 TS 侧 BashTool 对等的沙箱策略**。移植工程可能 **故意不实现** 危险路径 —— 部署时 **切勿** 假设与 TS 默认安全策略一致。

---

## 12. 对商旅-agent-guide 的可迁移经验

1. **先冻结 `TurnResult` 类消息结构**，再填充供应商适配。
2. **PortManifest 式报表**：让业务方看见 **哪些能力已上线**。
3. **parity_audit**：Java/Python/Go 多实现时 **唯一映射表**。
4. **Rust 子树**：仅当 **性能或终端体验** 成为瓶颈时引入，避免过早分裂。

---

## 13. 阅读顺序建议

1. `query_engine.py`（核心类型）
2. `port_manifest.py`（方法论载体）
3. `parity_audit.py`（映射哲学）
4. `main.py` → `runtime.py`（组装）
5. `tools.py` / `commands.py`（范围）
6. `rust/crates/*/src/lib.rs`（可选）

---

## 14. 小结

`claude-code` Python 移植是一堂 **「如何用少量模块表达最大架构信息」** 的课：**QueryEnginePort** 抽象、`PortManifest` 透明度、**parity** 可追溯性，比「复制更多行代码」更能支撑长期演进。商旅-agent-guide 在 **多团队、多运行时** 条件下，应优先投资 **契约与审计**，再扩展功能覆盖面。

---

## 15. 附录：模块角色速查

| 模块 | 角色 |
|------|------|
| `query_engine.py` | 编排门面、回合结果 |
| `port_manifest.py` | 移植范围统计与 Markdown 报告 |
| `parity_audit.py` | TS↔Py 文件名映射与检查 |
| `tools.py` / `tool_pool.py` | 工具 backlog 与池化 |
| `commands.py` / `command_graph.py` | 命令 backlog 与图分发 |
| `session_store.py` | 会话持久化 |
| `transcript.py` | 转写存储 |
| `models.py` | 共享数据类 |

---

## 16. 与 Rust spec 的衔接

当 Python 骨架稳定后，可对照 `claude-code-rust/spec/01_core_entry_query.md` 核对：

- **会话生命周期** 是否一致；
- **compact 触发条件** 是否需对齐；
- **工具名称常量** 是否与 spec 中 **§tools** 一致。

三方（TS / Py / Rust spec）对齐后，**面试叙事** 可完整表述为：**「契约在 spec，实现可多语言」**。

---

*文档类型：移植方法论与模块导读；以工作区 `claude-code/` 为准。*
