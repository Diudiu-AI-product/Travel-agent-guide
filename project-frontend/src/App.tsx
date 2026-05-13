import { ChangeEvent, CSSProperties, FormEvent, MouseEvent, useEffect, useRef, useState } from "react";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";
const DEMO_API_KEY = import.meta.env.VITE_APP_API_KEY ?? "";

type HealthStatus = {
  status: "ok" | "degraded" | "unhealthy";
  version: string;
  checks: Record<string, boolean>;
  detail?: string | null;
};

type Citation = {
  id?: string;
  score?: number;
  title?: string;
  doc_type?: string;
  content?: string;
};

type TicketParseResult = {
  summary: string;
  origin?: string;
  destination?: string;
  departure_time?: string;
  arrival_time?: string;
  transport?: string;
  confidence: number;
  raw_text: string;
};

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  attachment?: string;
};

type RequestState = "idle" | "loading" | "streaming" | "success" | "error";

type BrowserSpeechRecognition = {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onstart: (() => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  onresult: ((event: { results: { 0?: { 0?: { transcript?: string } } } }) => void) | null;
  start: () => void;
};

const quickPrompts = [
  "北京出差住宿与餐补标准",
  "北京到上海客户拜访行程建议",
  "机票与高铁方案对比及审批提醒",
  "上传票据后继续生成落地行程",
];

const featureChips = ["行程规划", "订票协助", "票据识别", "语音提问", "RAG 溯源"];

const mascotPalette = {
  small: "momo",
  tall: "bubu",
  medium: "nana",
} as const;

function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content:
        "你好，我是企业差旅 AI 助手。你可以直接问我制度标准、行程建议、审批要求、票据解析和依据来源，我会尽量给出可追溯的回答。",
    },
  ]);
  const [input, setInput] = useState("北京出差的住宿与餐补标准是什么？请给出制度依据。");
  const [chatState, setChatState] = useState<RequestState>("idle");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [lastError, setLastError] = useState("");
  const [attachmentName, setAttachmentName] = useState("");
  const [ticketParse, setTicketParse] = useState<TicketParseResult | null>(null);
  const [voiceState, setVoiceState] = useState<"idle" | "listening" | "unsupported">("idle");
  const [petFocus, setPetFocus] = useState({ x: 0, y: 0 });
  const [petsCelebrating, setPetsCelebrating] = useState(false);
  const [streamCursor, setStreamCursor] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const messageListRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    void refreshHealth();
  }, []);

  useEffect(() => {
    const node = messageListRef.current;
    if (!node) return;
    node.scrollTop = node.scrollHeight;
  }, [messages, chatState, streamCursor]);

  useEffect(() => {
    if (chatState !== "streaming") {
      setStreamCursor(false);
      return;
    }

    const timer = window.setInterval(() => {
      setStreamCursor((current) => !current);
    }, 420);

    return () => window.clearInterval(timer);
  }, [chatState]);

  async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const hasFormDataBody = options.body instanceof FormData;
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        ...(hasFormDataBody ? {} : { "Content-Type": "application/json" }),
        ...(DEMO_API_KEY ? { "X-API-Key": DEMO_API_KEY } : {}),
        ...options.headers,
      },
    });

    if (!response.ok) {
      const body = await response.text();
      throw new Error(`${response.status} ${response.statusText}${body ? `: ${body}` : ""}`);
    }

    return response.json() as Promise<T>;
  }

  async function refreshHealth() {
    try {
      const data = await request<HealthStatus>("/api/v1/health");
      setHealth(data);
    } catch {
      setHealth(null);
    }
  }

  function buildPrompt(text: string) {
    if (!ticketParse) return text;

    return `${text}

已解析行程票据：${ticketParse.summary}。出发地：${ticketParse.origin || "未知"}；目的地：${
      ticketParse.destination || "未知"
    }；出发时间：${ticketParse.departure_time || "未知"}；交通方式：${ticketParse.transport || "未知"}。请结合这些信息规划落地后的行程、餐饮和合规建议。`;
  }

  function trackPets(event: MouseEvent<HTMLElement>) {
    const rect = event.currentTarget.getBoundingClientRect();
    setPetFocus({
      x: ((event.clientX - rect.left) / rect.width - 0.5) * 10,
      y: ((event.clientY - rect.top) / rect.height - 0.5) * 8,
    });
  }

  function celebratePets() {
    setPetsCelebrating(true);
    window.setTimeout(() => setPetsCelebrating(false), 1500);
  }

  async function animateAssistantResponse(fullText: string) {
    setMessages((current) => [...current, { role: "assistant", content: "" }]);
    setChatState("streaming");

    const chunks = Array.from(fullText.matchAll(/.{1,8}/gs), (match) => match[0]);
    let assembled = "";

    for (const chunk of chunks) {
      assembled += chunk;
      setMessages((current) => {
        const next = [...current];
        const last = next[next.length - 1];
        if (last?.role === "assistant") {
          next[next.length - 1] = { ...last, content: assembled };
        }
        return next;
      });
      await new Promise((resolve) => window.setTimeout(resolve, 34));
    }
  }

  async function sendMessage(event?: FormEvent, quickPrompt?: string) {
    event?.preventDefault();
    const text = (quickPrompt ?? input).trim();
    if (!text || chatState === "loading" || chatState === "streaming") return;

    const enrichedText = buildPrompt(text);
    const nextMessages: ChatMessage[] = [
      ...messages,
      { role: "user", content: enrichedText, attachment: attachmentName || undefined },
    ];

    setMessages(nextMessages);
    setInput("");
    setAttachmentName("");
    setTicketParse(null);
    setChatState("loading");
    setLastError("");
    setCitations([]);

    try {
      const data = await request<{
        choices: { message: { content: string } }[];
        citations?: Citation[];
      }>("/api/v1/chat", {
        method: "POST",
        body: JSON.stringify({
          session_id: "frontend-demo",
          messages: nextMessages.map((message) => ({
            role: message.role,
            content: message.content,
          })),
        }),
      });

      const answer = data.choices[0]?.message.content ?? "没有收到有效回答。";
      await animateAssistantResponse(answer);
      setCitations((data.citations ?? []).slice(0, 1));
      setChatState("success");
      celebratePets();
    } catch (error) {
      console.error(error);
      setChatState("error");
      setLastError(
        DEMO_API_KEY
          ? "演示服务暂时没有响应。请确认后端服务已启动，稍后再试。"
          : "演示密钥尚未配置。请在本地环境中配置 VITE_APP_API_KEY 后再演示。",
      );
    }
  }

  function handleAttachmentChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    void parseAttachment(file);
  }

  async function parseAttachment(file: File) {
    setAttachmentName(file.name);
    setTicketParse(null);
    setLastError("");

    try {
      const formData = new FormData();
      formData.append("file", file);
      const parsed = await request<TicketParseResult>("/api/v1/attachments/parse-ticket", {
        method: "POST",
        body: formData,
      });
      setTicketParse(parsed);
      setInput((current) =>
        current.trim()
          ? current
          : `我上传了一张去${parsed.destination || "目的地"}的票据，请基于识别结果帮我规划落地行程并推荐合规酒店。`,
      );
    } catch (error) {
      console.error(error);
      setLastError("票据识别暂时失败，请确认后端视觉解析服务可用后再试。");
    }
  }

  function startVoiceInput() {
    const speechWindow = window as typeof window & {
      SpeechRecognition?: new () => BrowserSpeechRecognition;
      webkitSpeechRecognition?: new () => BrowserSpeechRecognition;
    };
    const SpeechRecognitionConstructor =
      speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;

    if (!SpeechRecognitionConstructor) {
      setVoiceState("unsupported");
      setLastError("当前浏览器暂不支持语音识别。展示时可说明这里预留了长按说话入口。");
      return;
    }

    const recognition = new SpeechRecognitionConstructor();
    recognition.lang = "zh-CN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognition.onstart = () => setVoiceState("listening");
    recognition.onerror = () => setVoiceState("idle");
    recognition.onend = () => setVoiceState("idle");
    recognition.onresult = (speechEvent) => {
      const transcript = speechEvent.results[0]?.[0]?.transcript;
      if (transcript) {
        setInput((current) => `${current ? `${current} ` : ""}${transcript}`);
      }
    };
    recognition.start();
  }

  const remoteKnowledgeReady = Boolean(health?.checks?.milvus);
  const knowledgeReady = remoteKnowledgeReady || citations.length > 0;
  const bestCitation = citations[0] ?? null;
  const stateLabel =
    chatState === "loading" ? "思考中" : chatState === "streaming" ? "输出中" : "就绪";
  const knowledgeSummary = remoteKnowledgeReady
    ? "企业知识已连接"
    : citations.length > 0
      ? "本地依据已启用"
      : "知识服务待确认";
  const knowledgeDescription = remoteKnowledgeReady
    ? "当前回答优先引用知识库制度片段，便于演示依据溯源。"
    : citations.length > 0
      ? "向量检索暂不可用时，系统会回退到内置演示制度摘录，保证回答依据可展示。"
      : "发送问题后，这里会显示当前回答最匹配的制度依据。";
  const mascotMood =
    chatState === "loading"
      ? "thinking"
      : chatState === "streaming"
        ? "guiding"
        : chatState === "error"
          ? "confused"
          : petsCelebrating
            ? "celebrating"
            : input.trim()
              ? "tracking"
              : "idle";

  return (
    <main className="app-shell" onMouseMove={trackPets}>
      <div className="aurora aurora-one" />
      <div className="aurora aurora-two" />
      <div className="aurora aurora-three" />

      <section className="hero-panel">
        <nav className="topbar">
          <div className="brand-lockup">
            <span className="brand-tag">Diudiu Travel Intelligence</span>
            <h1>Diudiu Enterprise Travel Assistant</h1>
          </div>
          <div className="status-pod">
            <span className={`status-dot ${knowledgeReady ? "online" : "pending"}`} />
            <div>
              <strong>{knowledgeReady ? "Knowledge Ready" : "Sync Pending"}</strong>
              <small>{chatState === "error" ? "Agent needs attention" : "Corporate travel cockpit"}</small>
            </div>
          </div>
        </nav>

        <div className="hero-content">
          <div className="hero-copy-block">
            <h2>制度心中记，行程一键替。</h2>
            <p className="hero-copy">
              专为企业出差打造的智能小助手，帮你快速摸清差旅规则，轻松选合规酒店，省心安排全程行程。
            </p>
            <div className="hero-feature-strip">
              {featureChips.map((feature) => (
                <span key={feature}>{feature}</span>
              ))}
            </div>
          </div>

          <div className={`pet-stage ${mascotMood} ${petsCelebrating ? "celebrating" : ""}`} onClick={celebratePets}>
            {[
              ["Momo", "small"],
              ["Bubu", "tall"],
              ["Nana", "medium"],
            ].map(([name, size]) => (
              <div className={`pet ${size} ${mascotPalette[size as keyof typeof mascotPalette]}`} key={name}>
                <div className="pet-signal">
                  {chatState === "loading" ? "..." : chatState === "error" ? "!" : chatState === "streaming" ? "~" : "·"}
                </div>
                <div className="ear left" />
                <div className="ear right" />
                <div className="face">
                  <div
                    className="eyes"
                    style={{ "--look-x": `${petFocus.x}px`, "--look-y": `${petFocus.y}px` } as CSSProperties}
                  >
                    <span />
                    <span />
                  </div>
                  <div className="mouth" />
                </div>
                <div className="paw left" />
                <div className="paw right" />
                <small>{name}</small>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="workspace-grid product-grid">
        <section className="glass-card chat-card">
          <div className="section-heading horizontal chat-heading">
            <div className="guide-cluster">
              <div className={`guide-avatar ${mascotMood}`}>
                <span />
                <span />
              </div>
              <div>
                <p className="eyebrow">Assistant</p>
                <h3>差旅智能助手</h3>
              </div>
            </div>
            <div className="heading-actions">
              <span className="subtle-chip">{bestCitation?.title ? "已有依据" : "等待提问"}</span>
              <span className={`pill ${chatState}`}>{stateLabel}</span>
            </div>
          </div>

          <div className="quick-prompts">
            {quickPrompts.map((prompt) => (
              <button type="button" key={prompt} onClick={() => void sendMessage(undefined, prompt)}>
                {prompt}
              </button>
            ))}
          </div>

          <div className="message-list" ref={messageListRef}>
            {messages.map((message, index) => {
              const isLatestAssistant =
                index === messages.length - 1 && message.role === "assistant" && chatState === "streaming";

              return (
                <article className={`message ${message.role}`} key={`${message.role}-${index}`}>
                  <span>{message.role === "assistant" ? "AI" : "You"}</span>
                  <p>
                    {message.content}
                    {isLatestAssistant && <i className={`stream-cursor ${streamCursor ? "visible" : ""}`} />}
                  </p>
                  {message.attachment && <small className="attachment-badge">附件：{message.attachment}</small>}
                </article>
              );
            })}
          </div>

          <form className="composer" onSubmit={(submitEvent) => void sendMessage(submitEvent)}>
            <input
              ref={fileInputRef}
              className="hidden-file-input"
              type="file"
              accept="image/*"
              onChange={handleAttachmentChange}
            />
            <button
              className="icon-button"
              type="button"
              aria-label="上传票据图片"
              onClick={() => fileInputRef.current?.click()}
            >
              +
            </button>
            <input
              value={input}
              onChange={(changeEvent) => setInput(changeEvent.target.value)}
              placeholder="询问差旅政策、上传票据规划行程，或长按语音提问..."
            />
            <button
              className={`icon-button voice-button ${voiceState === "listening" ? "listening" : ""}`}
              type="button"
              aria-label="语音输入"
              onMouseDown={startVoiceInput}
              onTouchStart={startVoiceInput}
            >
              {voiceState === "listening" ? "●" : "🎙"}
            </button>
            <button type="submit" disabled={chatState === "loading" || chatState === "streaming"}>
              Send
            </button>
          </form>

          {attachmentName && (
            <div className="composer-hint">
              已选择票据图片：<strong>{attachmentName}</strong>
              {ticketParse ? ` · ${ticketParse.summary}` : ""}
            </div>
          )}
        </section>

        <aside className="glass-card evidence-card">
          <div className="section-heading">
            <p className="eyebrow">Evidence</p>
            <h3>回答依据</h3>
          </div>

          <div className="trust-card">
            <div>
              <span className={knowledgeReady ? "status-dot online" : "status-dot pending"} />
              <strong>{knowledgeSummary}</strong>
            </div>
            <p>{knowledgeDescription}</p>
          </div>

          <div className="citation-window">
            {!bestCitation && (
              <div className="empty-evidence">
                <strong>等待本轮回答依据</strong>
                <p>发送问题后，这里会显示一张最匹配的依据卡片。内容较长时，可在卡片内部滚动查看。</p>
              </div>
            )}

            {bestCitation && (
              <article className="featured-citation">
                <div className="citation-topline">
                  <span className="citation-rank">#1</span>
                  <div>
                    <b>{bestCitation.title ?? "制度资料"}</b>
                    <small className={`citation-tag ${bestCitation.doc_type ?? "policy"}`}>
                      {bestCitation.doc_type ?? "policy"}
                    </small>
                  </div>
                </div>

                <div className="citation-meta">
                  <div>
                    <span className="meta-label">匹配判断</span>
                    <strong>当前最匹配依据</strong>
                  </div>
                  <div className="score-chip">匹配度 {Number(bestCitation.score ?? 0).toFixed(3)}</div>
                </div>

                <div className="citation-scroll">
                  <p>{bestCitation.content}</p>
                </div>
              </article>
            )}
          </div>

          {lastError && <div className="error-card">{lastError}</div>}
        </aside>
      </section>
    </main>
  );
}

export default App;
