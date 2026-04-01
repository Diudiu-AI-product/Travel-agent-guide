# AI Agent 零基础学习路线图

## 概述

本路线图面向**零基础或仅有少量编程/机器学习背景**的学习者，规划约 **7–9 个月**（可按每周 10–15 小时弹性调整）的系统学习路径：从理解大语言模型与 Prompt，到掌握 RAG、单 Agent 与多智能体架构，再到工程化落地与面试准备。学完应能**独立设计并实现中小型 AI Agent 系统**，并具备**通过 AI 应用/Agent 相关岗位初面**的表达与项目叙述能力。

学习顺序建议严格按阶段推进：前四阶段打牢「模型—提示—检索—Agent」主链路；第五阶段补企业级可靠性；第六阶段用本仓库 **商旅-agent-guide** 项目做闭环实战与面试输出。

![什么是Agent](../../comics/01-什么是Agent.png)

---

## 阶段一：大模型基础（第 1–4 周）

**目标：** 理解大语言模型基本原理，能读懂论文级概念与产品文档中的术语，为后续 Prompt、RAG、Agent 打地基。

**学习任务（具体可执行）：**

| 主题 | 做什么 |
|------|--------|
| Transformer 架构 | 精读《Attention Is All You Need》结构图：Encoder/Decoder、残差、LayerNorm、位置编码；能画出数据流 |
| Attention 机制 | 手推 Scaled Dot-Product Attention 与 Multi-Head Attention 维度；理解 Q/K/V 含义与复杂度 O(n²) |
| Token 与 Embedding | 用任一开源分词器观察中英文切分；理解 BPE/WordPiece；对比「词表大小—序列长度—显存」关系 |
| 主流模型对比 | 列表对比 GPT 类（Decoder-only）、LLaMA/Mistral 系列、多模态入口；了解上下文长度、开源协议、典型用途 |

**达标检查：**

- 能在白板或纸上**口述 Transformer 核心思想**（自注意力、并行、位置信息），并说明与 RNN/CNN 的差异。
- 能解释「为什么 Attention 需要除以 √d_k」与 Multi-Head 的作用（子空间、多关系）。

**推荐资源：**

- 课程：Stanford CS224N（NLP with Deep Learning）相关章节；李宏毅/台大机器学习课程中 Transformer 部分。
- 文档：Jay Alammar「The Illustrated Transformer」；Hugging Face 文档「Tokenizer」「Models」入门。
- 实践：用 `transformers` 加载一个小模型，打印一层 attention 形状，改 `max_length` 观察行为。

---

## 阶段二：Prompt 工程（第 5–8 周）

**目标：** 掌握 Prompt 设计与迭代方法，能把业务需求稳定映射为可测试的提示词与简单「状态机」，为 RAG/Agent 中的指令层做准备。

**学习任务（具体可执行）：**

| 主题 | 做什么 |
|------|--------|
| Zero-shot / Few-shot | 同一任务各写 3 版：无示例、1-shot、3-shot；固定评测集（20+ 条）对比准确率/一致性 |
| Chain-of-Thought | 对数学/逻辑题对比「直接答」与「Let's think step by step」；总结何时 CoT 反而有害 |
| Prompt 模板设计 | 抽象出「角色—约束—输入—输出格式—反例」五段式模板；用 JSON/XML 约束输出并做解析单元测试 |
| 动态 Prompt 状态机 | 用伪代码或简单脚本实现：根据用户轮次、槽位是否填满切换不同 system/user 片段（如订票多轮对话） |

**达标检查：**

- 给定一个开放域问答场景，能交付**可版本管理的 Prompt 模板** + **10 条以上 bad case 回归集**。
- 能说明温度、top_p、max_tokens 对「创意 vs 稳定」的影响，并给出默认建议区间。

**推荐资源：**

- 资料：OpenAI / Anthropic Prompt 指南；Lilian Weng「Prompt Engineering」综述类博客。
- 工具：任意 Chat 产品 API + 本地脚本批量调用；可选 LangChain/LlamaIndex 仅用于 Prompt 组合实验。

---

## 阶段三：RAG 技术（第 9–14 周）

**目标：** 掌握检索增强生成**全链路**：从文档进库到检索、重排、生成与评测，能对接向量库并排查常见问题。

**学习任务（具体可执行）：**

| 主题 | 做什么 |
|------|--------|
| 文档解析与分块 | PDF/HTML/Markdown 各选一类做解析；实现固定窗口、滑动窗口、语义分块（或调用库）对比召回 |
| Embedding 模型选型 | 在中文/英文各选 1–2 个开源向量模型做小集对比（MRR/nDCG 或人工打分表） |
| 向量数据库（Milvus） | 本地或 Docker 起 Milvus；完成 collection 设计、索引类型（IVF/HNSW）与参数含义、批量插入与查询 |
| 多路检索与重排序 | 实现「关键词（BM25）+ 向量」混合；接入 cross-encoder 或轻量 reranker 做 Top-K 重排 |
| 问题重写 | 实现 query expansion、HyDE 或简单「多查询融合」中的一种，并对比单 query 效果 |

**达标检查：**

- 能画出 RAG 数据流图，并说明**延迟出现在哪一环节**（解析、embedding、检索、LLM）。
- 能独立定位三类典型问题：**检索不到、检索到但不相关、检索对但生成胡编** 的改法各一条。

**推荐资源：**

- 框架：LlamaIndex / LangChain RAG 教程；Milvus 官方「Bootcamp」与 Python SDK。
- 论文/博客：RAG 综述；Dense Passage Retrieval；ColBERT 与 reranking 入门。

---

## 阶段四：Agent 核心技术（第 15–22 周）

**目标：** 掌握 Agent **架构设计与最小可运行实现**：感知—规划—行动—记忆闭环，以及工具协议与意图边界。

**学习任务（具体可执行）：**

| 主题 | 做什么 |
|------|--------|
| Agent 四大组件 | 用一页纸定义：Profile（角色）、Memory、Tools、Planner；对应到开源框架里的类/接口 |
| ReAct 循环 | 实现或改造示例：Thought → Action → Observation 多轮；限制最大步数与无效工具惩罚 |
| 工具调用与 MCP | 为 2–3 个 HTTP/本地函数写 JSON Schema；了解 MCP 资源/工具/提示的划分，跑通一个 MCP server 示例 |
| 记忆系统 | 区分短期（会话 buffer/summary）与长期（向量库/结构化表）；实现「摘要写入长期」的一条流水线 |
| 意图识别 | 用分类 Prompt 或小分类器做意图路由；与槽位填充结合，避免「一上来就调工具」 |

**达标检查：**

- 能**口述 ReAct 与纯 CoT、纯工具链**的适用边界，并各举一反例。
- 能手画序列图：用户请求 → 意图 → 工具选择 → 观测写回记忆 → 再规划。

![什么是Agent](../../comics/01-什么是Agent.png)

**推荐资源：**

- 论文：ReAct；Toolformer；综述类「LLM Agents」。
- 实践：LangGraph / AutoGen / 本仓库 Agent 模块阅读；OpenAI Function Calling 文档。

---

## 阶段五：多智能体与工程化（第 23–30 周）

**目标：** 掌握**企业级 Agent 系统**常见模式：多角色协作、模型路由、可观测、韧性（限流/熔断/降级）与部署。

**学习任务（具体可执行）：**

| 主题 | 做什么 |
|------|--------|
| 多智能体架构 | 实现或对比：Handoffs（交接）、Routing（路由器）、混合编排；定义消息总线与共享状态格式 |
| 模型路由与熔断 | 按任务类型/成本路由不同模型；实现超时、重试、熔断（连续失败切换备用模型或降级模板） |
| 全链路追踪 | 接入 OpenTelemetry 或框架自带 trace；为每次请求打上 session_id、span：retrieve / llm / tool |
| 限流降级 | API 网关或中间件限流；队列削峰；降级策略：缩短上下文、关闭 CoT、仅 RAG 不生成等 |
| Docker 部署 | 为多服务（API、向量库、可选 worker）写 `docker-compose`；环境变量与密钥不入镜像 |

**达标检查：**

- 能说明**单 Agent 与多 Agent**何时拆分（职责、成本、延迟），并给出一个商旅场景拆分例子。
- 演示一次**从 trace 定位**到「慢在 embedding 还是 LLM」的分析路径。

**推荐资源：**

- 文档：OpenTelemetry；Prometheus/Grafana 入门；Milvus/K8s 运维概览。
- 模式：Microsoft AutoGen / CrewAI 多智能体示例；生产环境 LLM 应用最佳实践类文章。

---

## 阶段六：项目实战与面试准备（第 31–36 周）

**目标：** **跑通商旅-agent-guide 项目**，理解差旅助手业务闭环，输出可投递的简历与 STAR 故事，并完成面试题巩固。

**学习任务（具体可执行）：**

| 主题 | 做什么 |
|------|--------|
| 跑通项目代码 | 按仓库 README 完成环境搭建；走通：文档入库 → 对话 → Agent/RAG 主路径；记录启动命令与端口 |
| 理解业务场景（差旅助手） | 梳理用户旅程：查询政策、行程建议、审批与异常；对应到模块：意图、工具、知识库、记忆 |
| 简历与 STAR | 每条项目经历写：背景—行动—技术栈—指标（延迟、准确率、bad case 收敛）；准备 3 个 STAR（故障排查、优化、协作） |
| 刷面试题 | 覆盖：Transformer、RAG、Agent、记忆、多智能体、工程化；口述+白板各过一遍 |

**达标检查：**

- **本地可演示**商旅相关对话流程，并能指出关键代码文件与扩展点（如新工具、新政策库）。
- 能完成一场 **45 分钟模拟面试**：项目深挖 + 八股各 50% 不卡壳。

**推荐资源：**

- 本仓库：`docs` 下各专题、项目源码；若有配套「面试八股/STAR/问答集」目录优先刷完。
- 外部：目标公司 JD 关键词反向补洞；一亩三分地/脉脉面经仅作补充，以原理与项目为准。

---

## 学习建议

1. **时间节奏：** 7 个月偏紧、9 个月更稳；每周至少保留 **1 次复盘**（错题、bad case、笔记索引），避免只看不练。
2. **输出物导向：** 每阶段产出一个可展示物（笔记、小 Demo、评测表、Docker  compose），第六阶段一次性打包成「作品集说明」。
3. **先跑通再优化：** RAG/Agent 先端到端可用，再谈毫秒级优化；过早调参会消耗信心。
4. **英文与中文：** 核心术语保留英文（RAG、embedding、rerank），读一手文档；中文用于体系化笔记与面试表达。
5. **健康与可持续：** 大段学习拆成 90 分钟块；阶段间可休息 3–5 天，避免 burnout。

祝学习顺利：从弄懂「一句话怎么进模型」开始，到你能说清「整个商旅 Agent 为什么这样设计」，这条路径是连贯且可检验的。
