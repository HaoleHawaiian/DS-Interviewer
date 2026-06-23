"use client";

import { useEffect, useRef, useState } from "react";
import {
  api,
  Persona,
  SourceCitation,
} from "@/lib/api";
import { PersonaSelector } from "./PersonaSelector";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

interface ChatPanelProps {
  slug: string;
}

export function ChatPanel({ slug }: ChatPanelProps) {
  const [persona, setPersona] = useState<Persona>("recruiter");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [sources, setSources] = useState<SourceCitation[]>([]);
  const [showSources, setShowSources] = useState(false);
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendMessage = async (text: string) => {
    if (!text.trim() || loading) return;
    setLoading(true);
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setInput("");

    let assistantText = "";
    setMessages((prev) => [...prev, { role: "assistant", content: "" }]);

    try {
      for await (const event of api.chatStream(slug, {
        persona,
        message: text,
        session_id: sessionId,
      })) {
        if (event.type === "session") {
          setSessionId(event.session_id);
        } else if (event.type === "sources") {
          setSources(event.sources);
        } else if (event.type === "token") {
          assistantText += event.content;
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1] = {
              role: "assistant",
              content: assistantText,
            };
            return updated;
          });
        }
      }
    } catch (err) {
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: "assistant",
          content: `Error: ${err instanceof Error ? err.message : "Unknown error"}`,
        };
        return updated;
      });
    } finally {
      setLoading(false);
    }
  };

  const startInterview = () => {
    sendMessage("Please begin the interview.");
  };

  return (
    <div className="flex h-full flex-col gap-4">
      <PersonaSelector
        value={persona}
        onChange={(p) => {
          setPersona(p);
          setSessionId(undefined);
          setMessages([]);
          setSources([]);
        }}
      />

      <div className="flex items-center gap-3 text-sm">
        <label className="flex items-center gap-2 text-slate-600">
          <input
            type="checkbox"
            checked={showSources}
            onChange={(e) => setShowSources(e.target.checked)}
          />
          Show retrieved sources (debug)
        </label>
      </div>

      {showSources && sources.length > 0 && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
          <p className="mb-2 font-semibold">Retrieved context</p>
          {sources.map((s, i) => (
            <div key={i} className="mb-2 border-t border-amber-200 pt-2">
              <p>
                {s.filename} · chunk {s.chunk_index} · {s.doc_type} · score{" "}
                {s.score.toFixed(3)}
              </p>
              <p className="mt-1 text-amber-800">{s.preview}...</p>
            </div>
          ))}
        </div>
      )}

      <div className="min-h-[420px] flex-1 space-y-4 overflow-y-auto rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-4 text-center text-slate-500">
            <p>Select an interviewer persona and start your mock interview.</p>
            <button
              type="button"
              onClick={startInterview}
              disabled={loading}
              className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Start Interview
            </button>
          </div>
        ) : (
          messages.map((msg, i) => (
            <div
              key={i}
              className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-100 text-slate-800"
                }`}
              >
                {msg.content || (loading && i === messages.length - 1 ? "..." : "")}
              </div>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>

      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type your answer..."
          disabled={loading}
          className="flex-1 rounded-lg border border-slate-300 px-4 py-2.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </div>
  );
}
