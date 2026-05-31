import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/api/client";
import { useAppStore } from "@/store/appStore";
import { useChatSocket, type ChatMessage } from "@/hooks/useChatSocket";
import MessageBubble from "./MessageBubble";

interface Conversation {
  id: string;
  title: string | null;
}

export default function ChatPage() {
  const { user, token, toggleTheme, theme } = useAppStore();
  const queryClient = useQueryClient();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);

  const { connect, sendMessage, stop, regenerate, typing } = useChatSocket(
    activeConvId,
    user?.id ?? null
  );

  const { data: conversations } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => apiFetch<Conversation[]>("/api/v1/conversations"),
    enabled: !!token,
  });

  const createConv = useMutation({
    mutationFn: () =>
      apiFetch<Conversation>("/api/v1/conversations", {
        method: "POST",
        body: JSON.stringify({ title: "New Chat" }),
      }),
    onSuccess: (c) => {
      setActiveConvId(c.id);
      setMessages([]);
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  useEffect(() => {
    if (activeConvId && user) connect();
  }, [activeConvId, user, connect]);

  const loadConversation = async (id: string) => {
    const detail = await apiFetch<{
      messages: { id: string; role: ChatMessage["role"]; content: string }[];
    }>(`/api/v1/conversations/${id}`);
    setActiveConvId(id);
    setMessages(detail.messages.map((m) => ({ ...m, role: m.role as ChatMessage["role"] })));
  };

  const handleSend = () => {
    if (!input.trim() || !activeConvId || generating) return;
    const text = input.trim();
    setInput("");
    const userMsg: ChatMessage = {
      id: `tmp-${Date.now()}`,
      role: "user",
      content: text,
    };
    const asstId = `stream-${Date.now()}`;
    setMessages((m) => [
      ...m,
      userMsg,
      { id: asstId, role: "assistant", content: "", streaming: true },
    ]);
    setGenerating(true);

    sendMessage(text, (event, buffer) => {
      if (event.type === "chunk" || event.type === "done") {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === asstId
              ? { ...msg, content: buffer, streaming: event.type !== "done" }
              : msg
          )
        );
      }
      if (event.type === "done" || event.type === "error") {
        setGenerating(false);
      }
    }, "");
  };

  const handleRegenerate = () => {
    if (!activeConvId || generating) return;
    setGenerating(true);
    const asstId = `stream-${Date.now()}`;
    setMessages((m) => {
      const filtered = m.filter((x, i) => !(x.role === "assistant" && i === m.length - 1));
      return [...filtered, { id: asstId, role: "assistant", content: "", streaming: true }];
    });
    regenerate((event, buffer) => {
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === asstId
            ? { ...msg, content: buffer, streaming: event.type !== "done" }
            : msg
        )
      );
      if (event.type === "done" || event.type === "error") setGenerating(false);
    });
  };

  const handleExport = async () => {
    if (!activeConvId) return;
    const data = await fetch(`/api/v1/conversations/${activeConvId}/export`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const blob = await data.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `conversation-${activeConvId}.json`;
    a.click();
  };

  if (!user || !token) {
    return <Navigate to="/welcome" replace />;
  }

  return (
    <div className="flex h-screen">
      <aside className="w-64 border-r border-slate-500/20 flex flex-col bg-[var(--surface-elevated)]">
        <div className="p-4 font-semibold border-b border-slate-500/20">Chats</div>
        <button
          type="button"
          onClick={() => createConv.mutate()}
          className="m-3 py-2 rounded-lg border border-dashed border-[var(--accent)] text-[var(--accent)] text-sm"
        >
          + New chat
        </button>
        <div className="flex-1 overflow-y-auto">
          {conversations?.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => loadConversation(c.id)}
              className={`w-full text-left px-4 py-2 text-sm truncate hover:bg-black/5 ${
                activeConvId === c.id ? "bg-black/10" : ""
              }`}
            >
              {c.title || "Chat"}
            </button>
          ))}
        </div>
        <div className="p-3 text-xs text-[var(--muted)] border-t">
          {user.name} · {user.email}
        </div>
      </aside>

      <main className="flex-1 flex flex-col">
        <header className="flex items-center justify-between px-4 py-3 border-b border-slate-500/20">
          <span className="font-medium">Claude Assistant</span>
          <div className="flex gap-2 items-center">
            {typing && (
              <span className="text-xs text-[var(--muted)] animate-pulse">Assistant typing…</span>
            )}
            <button type="button" onClick={toggleTheme} className="text-sm px-2 py-1 rounded border">
              {theme === "dark" ? "Light" : "Dark"}
            </button>
            <button type="button" onClick={handleRegenerate} disabled={generating} className="text-sm px-2 py-1 rounded border">
              Regenerate
            </button>
            <button type="button" onClick={handleExport} className="text-sm px-2 py-1 rounded border">
              Export
            </button>
            {user.role === "admin" && (
              <Link to="/admin" className="text-sm px-2 py-1 rounded border">
                Admin
              </Link>
            )}
          </div>
        </header>

        <div className="flex-1 overflow-y-auto p-6">
          {!activeConvId ? (
            <p className="text-center text-[var(--muted)] mt-20">
              Create or select a conversation to begin.
            </p>
          ) : (
            messages.map((m) => <MessageBubble key={m.id} message={m} />)
          )}
        </div>

        <footer className="p-4 border-t border-slate-500/20">
          <div className="flex gap-2 max-w-4xl mx-auto">
            <textarea
              className="flex-1 rounded-xl border border-slate-500/30 bg-transparent px-4 py-3 resize-none min-h-[52px]"
              placeholder="Message the assistant…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              disabled={!activeConvId || generating}
            />
            {generating ? (
              <button
                type="button"
                onClick={stop}
                className="px-4 rounded-xl border border-red-500/50 text-red-400"
              >
                Stop
              </button>
            ) : (
              <button
                type="button"
                onClick={handleSend}
                disabled={!activeConvId}
                className="px-6 rounded-xl bg-[var(--accent)] text-white font-medium disabled:opacity-40"
              >
                Send
              </button>
            )}
          </div>
        </footer>
      </main>
    </div>
  );
}
