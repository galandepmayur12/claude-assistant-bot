import { useCallback, useRef, useState } from "react";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  streaming?: boolean;
}

type WsEvent =
  | { type: "chunk"; content: string }
  | { type: "typing"; active: boolean }
  | { type: "done"; message_id: string; execution_ms?: number }
  | { type: "error"; message: string }
  | { type: "stopped" };

export function useChatSocket(conversationId: string | null, userId: string | null) {
  const wsRef = useRef<WebSocket | null>(null);
  const [typing, setTyping] = useState(false);
  const [connected, setConnected] = useState(false);

  const connect = useCallback(() => {
    if (!conversationId || !userId || wsRef.current?.readyState === WebSocket.OPEN) return;
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const host = import.meta.env.DEV ? "127.0.0.1:8000" : window.location.host;
    const url = `${proto}://${host}/ws/chat/${conversationId}?user_id=${userId}`;
    const ws = new WebSocket(url);
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    wsRef.current = ws;
  }, [conversationId, userId]);

  const sendMessage = useCallback(
    (
      content: string,
      onEvent: (event: WsEvent, assistantBuffer: string) => void,
      assistantBuffer: string
    ) => {
      const ws = wsRef.current;
      if (!ws || ws.readyState !== WebSocket.OPEN) {
        connect();
        setTimeout(() => sendMessage(content, onEvent, assistantBuffer), 300);
        return;
      }
      let buffer = assistantBuffer;
      const handler = (ev: MessageEvent) => {
        const data = JSON.parse(ev.data) as WsEvent;
        if (data.type === "chunk") buffer += data.content;
        if (data.type === "typing") setTyping(data.active);
        onEvent(data, buffer);
        if (data.type === "done" || data.type === "error" || data.type === "stopped") {
          ws.removeEventListener("message", handler);
        }
      };
      ws.addEventListener("message", handler);
      ws.send(JSON.stringify({ type: "message", content }));
    },
    [connect]
  );

  const stop = useCallback(() => {
    wsRef.current?.send(JSON.stringify({ type: "stop" }));
  }, []);

  const regenerate = useCallback(
    (onEvent: (event: WsEvent, buffer: string) => void) => {
      const ws = wsRef.current;
      if (!ws) return;
      let buffer = "";
      const handler = (ev: MessageEvent) => {
        const data = JSON.parse(ev.data) as WsEvent;
        if (data.type === "chunk") buffer += data.content;
        onEvent(data, buffer);
        if (data.type === "done" || data.type === "error") ws.removeEventListener("message", handler);
      };
      ws.addEventListener("message", handler);
      ws.send(JSON.stringify({ type: "regenerate" }));
    },
    []
  );

  return { connect, sendMessage, stop, regenerate, typing, connected };
}
