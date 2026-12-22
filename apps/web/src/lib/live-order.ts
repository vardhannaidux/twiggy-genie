"use client";

import { useCallback, useEffect, useState, useSyncExternalStore } from "react";

import { api, ApiError, messageOf } from "./api";
import { isActive } from "./format";
import type { Order } from "./types";

type State = { order: Order; receivedAt: number; problem: string | null };
type Watched = { state: State; listeners: Set<() => void>; stop: AbortController | null };

const RETRY_MS = 5000;
/** One connection for each order, however many places on the page show it. */
const watched = new Map<string, Watched>();

const pause = (ms: number, signal: AbortSignal) =>
  new Promise<void>((resolve) => {
    const timer = setTimeout(resolve, ms);
    signal.addEventListener("abort", () => (clearTimeout(timer), resolve()), { once: true });
  });

function change(entry: Watched, next: Partial<State>) {
  entry.state = { ...entry.state, ...next };
  entry.listeners.forEach((notify) => notify());
}
const arrive = (entry: Watched, order: Order) => change(entry, { order, receivedAt: Date.now(), problem: null });

/** Listens to the server's updates. If the stream drops, it asks once, waits and connects again. */
async function follow(entry: Watched, token: string, signal: AbortSignal) {
  const { id } = entry.state.order;
  let canStream = true;
  while (!signal.aborted && isActive(entry.state.order.status)) {
    if (canStream) {
      try {
        for await (const order of api.orderEvents(token, id, signal)) arrive(entry, order);
      } catch (error) {
        if (signal.aborted) return;
        // The server answered, but has no stream. Ask from time to time instead.
        if (error instanceof ApiError && error.status >= 400 && error.status < 500) canStream = false;
      }
      if (!isActive(entry.state.order.status)) return;
    }
    // A hidden page does not need news, and asking would keep the free database awake.
    if (!document.hidden) {
      try {
        const order = await api.order(token, id);
        if (signal.aborted) return;
        arrive(entry, order);
      } catch (error) {
        if (signal.aborted) return;
        change(entry, { problem: messageOf(error) });
      }
    }
    await pause(RETRY_MS, signal);
  }
}

/** An order that keeps itself up to date while it is on screen. The status always comes from the server. */
export function useLiveOrder(token: string | null | undefined, initial: Order) {
  const { id } = initial;
  // Reading must not change the map, so the first state is kept here until someone subscribes.
  const [first] = useState<State>(() => ({ order: initial, receivedAt: Date.now(), problem: null }));

  const subscribe = useCallback(
    (notify: () => void) => {
      const entry: Watched = watched.get(id) ?? { state: first, listeners: new Set(), stop: null };
      watched.set(id, entry);
      entry.listeners.add(notify);
      if (token && !entry.stop) {
        entry.stop = new AbortController();
        void follow(entry, token, entry.stop.signal);
      }
      return () => {
        entry.listeners.delete(notify);
        if (entry.listeners.size) return;
        entry.stop?.abort();
        watched.delete(id);
      };
    },
    [id, first, token],
  );
  const state = useSyncExternalStore(
    subscribe,
    () => watched.get(id)?.state ?? first,
    () => first,
  );
  const publish = useCallback(
    (order: Order) => {
      const entry = watched.get(id);
      if (entry) arrive(entry, order);
    },
    [id],
  );
  return { ...state, publish };
}

/** Counts the minutes down between updates, because the server only speaks when the status changes. */
export function useMinutesLeft(order: Order, receivedAt: number) {
  const [now, setNow] = useState(receivedAt);
  const counting = isActive(order.status) && order.minutes_remaining !== null;
  useEffect(() => {
    if (!counting) return;
    const timer = setInterval(() => setNow(Date.now()), 10_000);
    return () => clearInterval(timer);
  }, [counting]);
  if (!counting) return null;
  const passed = Math.max(0, Math.floor((now - receivedAt) / 60_000));
  return Math.max(1, order.minutes_remaining! - passed);
}
