"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { savedConversation, useSession } from "@/components/account/session";
import { useShop } from "@/components/shop/use-shop";
import { api, ApiError, isUnreachable, messageOf } from "@/lib/api";
import { isActive } from "@/lib/format";
import type { AgentEvent, Order, ToolResult } from "@/lib/types";

export type ToolRun = {
  kind: "tool";
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  state: "running" | "ok" | "refused" | "blocked";
  duration_ms?: number;
  result?: ToolResult;
};
export type TextPart = { kind: "text"; text: string };
/** A placed order, shown with its live status. */
export type OrderPart = { kind: "order"; order: Order };
export type Part = ToolRun | TextPart | OrderPart;
export type ChatMessage = { role: "user"; text: string } | { role: "genie"; parts: Part[]; error?: string };

/** Applies one event to Genie's message. Pure, so it can be tested alone. */
export function applyEvent(parts: Part[], { event, data }: AgentEvent): Part[] {
  const last = parts.at(-1);
  switch (event) {
    case "text":
      return last?.kind === "text"
        ? [...parts.slice(0, -1), { kind: "text", text: last.text + data.text }]
        : [...parts, { kind: "text", text: data.text }];
    case "text_reset":
      return last?.kind === "text" ? parts.slice(0, -1) : parts;
    case "tool_start":
      return [...parts, { kind: "tool", state: "running", ...data }];
    case "tool_end":
      return parts.map((part) =>
        part.kind === "tool" && part.id === data.id && part.state === "running"
          ? {
              ...part,
              state: data.ok ? "ok" : data.blocked_by_genie ? "blocked" : "refused",
              duration_ms: data.duration_ms,
              result: data.result,
            }
          : part,
      );
    default:
      return parts;
  }
}

export function useGenie() {
  const { token } = useSession();
  const { setCart, setReview, setPlaced, reloadCart, setProblem, registerGenie } = useShop();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [restoring, setRestoring] = useState(true);
  const conversation = useRef<string | undefined>(undefined);
  const busyRef = useRef(false);

  const restore = useCallback(async () => {
    const id = conversation.current ?? savedConversation.get();
    if (!token || !id) return;
    const saved = await api.conversation(token, id);
    conversation.current = saved.id;
    setMessages(
      saved.messages.map((message) =>
        message.role === "user"
          ? { role: "user", text: message.text }
          : { role: "genie", parts: [{ kind: "text", text: message.text }] },
      ),
    );
    setReview(saved.preview ? { preview: saved.preview, via: "genie" } : null);
    if (saved.last_order_id) {
      const order = await api.order(token, saved.last_order_id).catch(() => null);
      if (order && isActive(order.status)) {
        setMessages((all) => [...all, { role: "genie", parts: [{ kind: "order", order }] }]);
      }
    }
    return saved;
  }, [token, setReview]);

  useEffect(() => {
    let current = true;
    restore()
      .catch((error) => {
        if (error instanceof ApiError && error.status === 404) savedConversation.set(null);
        else if (current) setProblem(messageOf(error));
      })
      .finally(() => current && setRestoring(false));
    return () => {
      current = false;
    };
  }, [restore, setProblem]);

  const run = useCallback(
    async (userText: string, events: () => AsyncGenerator<AgentEvent>) => {
      if (busyRef.current) return;
      busyRef.current = true;
      setBusy(true);
      setProblem(null);
      setMessages((all) => [...all, { role: "user", text: userText }, { role: "genie", parts: [] }]);
      const update = (change: (message: ChatMessage & { role: "genie" }) => ChatMessage) =>
        setMessages((all) => {
          const last = all.at(-1);
          return last?.role === "genie" ? [...all.slice(0, -1), change(last)] : all;
        });
      let finished = false;
      try {
        for await (const item of events()) {
          switch (item.event) {
            case "conversation":
              conversation.current = item.data.id;
              savedConversation.set(item.data.id);
              break;
            case "cart":
              setCart(item.data);
              setReview(null);
              break;
            case "preview":
              setPlaced(null);
              setReview({ preview: item.data, via: "genie" });
              break;
            case "order":
              setPlaced(item.data);
              setReview(null);
              // Tracking or cancelling later sends the order again. The first card already follows it.
              setMessages((all) => {
                const last = all.at(-1);
                const shown = all.some(
                  (m) => m.role === "genie" && m.parts.some((p) => p.kind === "order" && p.order.id === item.data.id),
                );
                if (shown || last?.role !== "genie") return all;
                return [...all.slice(0, -1), { ...last, parts: [...last.parts, { kind: "order", order: item.data }] }];
              });
              await reloadCart();
              break;
            case "error":
              update((message) => ({ ...message, error: item.data.message }));
              if (item.data.code === "NOTHING_TO_CONFIRM") setReview(null);
              break;
            case "done":
              finished = true;
              break;
            default:
              update((message) => ({ ...message, parts: applyEvent(message.parts, item) }));
          }
        }
      } catch (error) {
        update((message) => ({ ...message, error: messageOf(error) }));
        // Genie finishes on the server even if we stop listening, so the cart may have changed.
        if (conversation.current && isUnreachable(error)) await recover();
      } finally {
        if (!finished) await reloadCart();
        busyRef.current = false;
        setBusy(false);
      }

      async function recover() {
        await new Promise((resolve) => setTimeout(resolve, 2500));
        const saved = await restore().catch(() => undefined);
        if (saved?.last_order_id && token) setPlaced(await api.order(token, saved.last_order_id).catch(() => null));
      }
    },
    [token, restore, setCart, setReview, setPlaced, reloadCart, setProblem],
  );

  const send = useCallback(
    (text: string) => run(text, () => api.chat(token!, text, conversation.current)),
    [run, token],
  );

  useEffect(() => {
    registerGenie(async () => {
      if (conversation.current) await run("Confirm", () => api.confirm(token!, conversation.current!));
    });
    return () => registerGenie(null);
  }, [registerGenie, run, token]);

  const startOver = useCallback(() => {
    conversation.current = undefined;
    savedConversation.set(null);
    setMessages([]);
    setReview(null);
  }, [setReview]);

  return { messages, busy, restoring, send, startOver };
}
