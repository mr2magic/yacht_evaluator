import { useEffect, useRef, useState } from "react";
import { api, type Citation, type Collection } from "../api";

interface Message {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
}

export default function ChatPage() {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [collectionId, setCollectionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(
    () => localStorage.getItem("chat_conversation_id")
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.collections.list().then(setCollections).catch(console.error);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function send() {
    const text = input.trim();
    if (!text || loading) return;

    setInput("");
    setError(null);
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);

    try {
      const res = await api.chat.send(text, collectionId, conversationId);
      setConversationId(res.conversation_id);
      localStorage.setItem("chat_conversation_id", res.conversation_id);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.text, citations: res.citations },
      ]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
      setMessages((prev) => prev.slice(0, -1));
      setInput(text);
    } finally {
      setLoading(false);
    }
  }

  function clearChat() {
    if (conversationId) api.chat.clear(conversationId).catch(console.error);
    setMessages([]);
    setConversationId(null);
    localStorage.removeItem("chat_conversation_id");
    setError(null);
  }

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        height: "100%",
        padding: "1.5rem",
        gap: "1rem",
      }}
    >
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", gap: "1rem", flexShrink: 0 }}>
        <h1 style={{ margin: 0, fontSize: "1.4rem" }}>AI Chat</h1>
        <select
          value={collectionId ?? ""}
          onChange={(e) => setCollectionId(e.target.value ? Number(e.target.value) : null)}
          style={{
            padding: "0.4rem 0.6rem",
            borderRadius: 4,
            border: "1px solid #ccc",
            fontSize: 13,
          }}
        >
          <option value="">All collections</option>
          {collections.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        {messages.length > 0 && (
          <button
            onClick={clearChat}
            style={{
              marginLeft: "auto",
              padding: "0.4rem 0.8rem",
              borderRadius: 4,
              border: "1px solid #ccc",
              background: "#fff",
              cursor: "pointer",
              fontSize: 13,
            }}
          >
            New conversation
          </button>
        )}
      </div>

      {/* Messages */}
      <div
        style={{
          flex: 1,
          overflowY: "auto",
          display: "flex",
          flexDirection: "column",
          gap: "1rem",
          padding: "0.5rem 0",
        }}
      >
        {messages.length === 0 && (
          <div style={{ color: "#888", textAlign: "center", marginTop: "3rem", fontSize: 14 }}>
            Ask anything about your documents. Select a collection to narrow the context.
          </div>
        )}
        {messages.map((m, i) => (
          <MessageBubble key={i} message={m} />
        ))}
        {loading && (
          <div
            style={{ alignSelf: "flex-start", color: "#888", fontSize: 14, paddingLeft: "0.5rem" }}
          >
            Thinking…
          </div>
        )}
        {error && (
          <div
            style={{
              color: "#c0392b",
              fontSize: 13,
              padding: "0.5rem",
              background: "#fdecea",
              borderRadius: 4,
            }}
          >
            {error}
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div style={{ display: "flex", gap: "0.5rem", flexShrink: 0 }}>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              send();
            }
          }}
          placeholder="Ask about fuel range, engines, Great Loop suitability…"
          rows={2}
          style={{
            flex: 1,
            padding: "0.6rem 0.8rem",
            borderRadius: 4,
            border: "1px solid #ccc",
            fontSize: 14,
            resize: "none",
            fontFamily: "inherit",
          }}
        />
        <button
          onClick={send}
          disabled={!input.trim() || loading}
          style={{
            padding: "0 1.2rem",
            borderRadius: 4,
            border: "none",
            background: "#1a2940",
            color: "#fff",
            cursor: input.trim() && !loading ? "pointer" : "not-allowed",
            opacity: input.trim() && !loading ? 1 : 0.5,
            fontSize: 14,
            alignSelf: "stretch",
          }}
        >
          Send
        </button>
      </div>
    </div>
  );
}

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";
  return (
    <div
      style={{
        alignSelf: isUser ? "flex-end" : "flex-start",
        maxWidth: "75%",
        display: "flex",
        flexDirection: "column",
        gap: "0.4rem",
      }}
    >
      <div
        style={{
          padding: "0.7rem 1rem",
          borderRadius: isUser ? "12px 12px 2px 12px" : "12px 12px 12px 2px",
          background: isUser ? "#1a2940" : "#fff",
          color: isUser ? "#fff" : "#222",
          fontSize: 14,
          lineHeight: 1.55,
          whiteSpace: "pre-wrap",
          boxShadow: "0 1px 3px rgba(0,0,0,0.08)",
        }}
      >
        {message.content}
      </div>
      {message.citations && message.citations.length > 0 && (
        <CitationList citations={message.citations} />
      )}
    </div>
  );
}

function CitationList({ citations }: { citations: Citation[] }) {
  const [open, setOpen] = useState(false);
  return (
    <div style={{ fontSize: 12, color: "#666" }}>
      <button
        onClick={() => setOpen((v) => !v)}
        style={{
          background: "none",
          border: "none",
          cursor: "pointer",
          padding: 0,
          color: "#2d6a9f",
          fontSize: 12,
        }}
      >
        {open ? "▾" : "▸"} {citations.length} source{citations.length > 1 ? "s" : ""}
      </button>
      {open && (
        <div
          style={{ marginTop: "0.3rem", display: "flex", flexDirection: "column", gap: "0.3rem" }}
        >
          {citations.map((c, i) => (
            <div
              key={i}
              style={{
                padding: "0.4rem 0.6rem",
                background: "#f0f4f8",
                borderRadius: 4,
                borderLeft: "3px solid #2d6a9f",
              }}
            >
              <div style={{ color: "#2d6a9f", marginBottom: 2 }}>
                doc #{c.doc_id ?? "?"} · chunk {c.chunk_index} · {Math.round(c.score * 100)}% match
              </div>
              <div style={{ color: "#444", lineHeight: 1.4 }}>{c.text}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
