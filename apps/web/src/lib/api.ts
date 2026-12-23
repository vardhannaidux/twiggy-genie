import type {
  AgentEvent,
  Cart,
  Conversation,
  Me,
  Menu,
  Order,
  PlaceOrderResult,
  Preview,
  ProfileInput,
  SearchResult,
  UsualDish,
} from "./types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly details: { fields?: { field: string; problem: string }[] } & Record<string, unknown> = {},
  ) {
    super(message);
  }
}

/** True when we cannot know whether the server acted, because no answer came back. */
export const isUnreachable = (error: unknown) => error instanceof ApiError && error.status === 0;

export const messageOf = (error: unknown) =>
  error instanceof ApiError ? error.message : "Something went wrong. Please try again.";

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

let waking: Promise<boolean> | null = null;

/** Knocks until the server answers, for up to 90 seconds. While it wakes, the host may answer 502 at once. */
export function serverAwake(): Promise<boolean> {
  const knock = async () => {
    const giveUp = Date.now() + 90_000;
    while (Date.now() < giveUp) {
      const wait = AbortSignal.timeout(giveUp - Date.now());
      const response = await fetch(`${API_URL}/healthz`, { cache: "no-store", signal: wait }).catch(() => null);
      if (response?.ok) return true;
      await pause(2_000);
    }
    return false;
  };
  // Everyone who asks at the same time shares one round of knocking.
  return (waking ??= knock().finally(() => (waking = null)));
}

async function send(path: string, init: RequestInit & { token?: string | null }): Promise<Response> {
  const { token, ...rest } = init;
  const headers = new Headers(rest.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (rest.body) headers.set("Content-Type", "application/json");
  const ask = async () => {
    const answer = await fetch(API_URL + path, { ...rest, headers, cache: "no-store" });
    // These come from the host, when our server is asleep or restarting.
    if ([502, 504].includes(answer.status)) throw new Error("The server did not answer");
    return answer;
  };
  let response: Response;
  try {
    // Reading twice is harmless. Anything that changes data is never sent again by itself.
    const reads = !rest.method || rest.method === "GET";
    response = await ask().catch(async (error) => {
      if (!reads || rest.signal?.aborted || !navigator.onLine || !(await serverAwake())) throw error;
      return ask();
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, "UNREACHABLE", "We can't reach the kitchen. Check your connection and try again.");
  }
  if (response.ok) return response;
  const body = await response.json().catch(() => null);
  const problem = body?.error;
  throw new ApiError(
    response.status,
    problem?.code ?? "HTTP_ERROR",
    problem?.message ?? "Something went wrong on our side. Please try again.",
    problem?.details,
  );
}

async function json<T>(method: string, path: string, token?: string | null, body?: unknown): Promise<T> {
  const response = await send(path, { method, token, body: body === undefined ? undefined : JSON.stringify(body) });
  return response.status === 204 ? (undefined as T) : response.json();
}

/** Search filters the server accepts. It rejects any it does not know. */
export type SearchParams = {
  query?: string;
  cuisine?: string;
  diet?: "veg";
  max_price?: number;
  min_spice?: number;
  max_eta_minutes?: number;
  min_rating?: number;
  limit?: number;
};

const queryString = (params: object) => {
  const entries = Object.entries(params).filter(([, value]) => value !== undefined && value !== "");
  return entries.length ? `?${new URLSearchParams(entries.map(([key, value]) => [key, String(value)]))}` : "";
};

export const api = {
  signUp: (body: ProfileInput & { email: string; password: string }) =>
    json<{ token: string }>("POST", "/api/auth/signup", null, body),
  logIn: (body: { email: string; password: string }) => json<{ token: string }>("POST", "/api/auth/login", null, body),
  logOut: (token: string) => json<void>("POST", "/api/auth/logout", token),
  me: (token: string) => json<Me>("GET", "/api/me", token),
  updateProfile: (token: string, body: Partial<ProfileInput>) => json<Me>("PATCH", "/api/me/profile", token, body),

  search: (token: string, params: SearchParams) =>
    json<SearchResult>("GET", `/api/restaurants${queryString(params)}`, token),
  menu: (token: string, id: string) => json<Menu>("GET", `/api/restaurants/${encodeURIComponent(id)}/menu`, token),

  cart: (token: string) => json<Cart>("GET", "/api/cart", token),
  changeItem: (
    token: string,
    body: { dish_id: string; quantity: number; mode: "add" | "set"; replace_cart?: boolean },
  ) => json<Cart>("POST", "/api/cart/items", token, body),
  emptyCart: (token: string) => json<Cart>("DELETE", "/api/cart", token),

  previewOrder: (token: string) => json<Preview>("POST", "/api/orders/preview", token),
  placeOrder: (token: string, confirmation_id: string) =>
    json<PlaceOrderResult>("POST", "/api/orders", token, { confirmation_id }),
  orders: (token: string) => json<Order[]>("GET", "/api/orders", token),
  order: (token: string, id: string) => json<Order>("GET", `/api/orders/${encodeURIComponent(id)}`, token),
  /** The order now and at every change, until it is delivered or cancelled. */
  orderEvents: async function* (token: string, id: string, signal: AbortSignal): AsyncGenerator<Order> {
    const response = await send(`/api/orders/${encodeURIComponent(id)}/events`, { token, signal });
    for await (const { event, data } of readEvents(response)) if (event === "order") yield data as Order;
  },
  usual: (token: string) => json<UsualDish[]>("GET", "/api/me/usual", token),
  cancelOrder: (token: string, id: string) =>
    json<Order>("POST", `/api/orders/${encodeURIComponent(id)}/cancel`, token),

  conversation: (token: string, id: string) =>
    json<Conversation>("GET", `/agent/conversations/${encodeURIComponent(id)}`, token),
  chat: (token: string, message: string, conversation_id?: string) =>
    stream("/agent/chat", token, { message, conversation_id }),
  confirm: (token: string, conversation_id: string) => stream("/agent/confirm", token, { conversation_id }),
};

/** Reads the agent's server-sent events. fetch is used because EventSource cannot send a token. */
async function* stream(path: string, token: string, body: object): AsyncGenerator<AgentEvent> {
  const response = await send(path, { method: "POST", token, body: JSON.stringify(body) });
  for await (const event of readEvents(response)) yield event as AgentEvent;
}

type RawEvent = { event: string; data: unknown };

async function* readEvents(response: Response): AsyncGenerator<RawEvent> {
  if (!response.body) return;
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  try {
    while (true) {
      const { done, value } = await reader.read().catch(() => {
        throw new ApiError(0, "UNREACHABLE", "The connection dropped before the answer was complete.");
      });
      if (done) return;
      buffer += value;
      let end: number;
      while ((end = buffer.indexOf("\n\n")) >= 0) {
        const parsed = parseEvent(buffer.slice(0, end));
        buffer = buffer.slice(end + 2);
        if (parsed) yield parsed;
      }
    }
  } finally {
    reader.releaseLock();
  }
}

export function parseEvent(block: string): RawEvent | null {
  let event = "";
  let data = "";
  for (const line of block.split("\n")) {
    if (line.startsWith("event: ")) event = line.slice(7);
    else if (line.startsWith("data: ")) data += line.slice(6);
  }
  return event && data ? { event, data: JSON.parse(data) } : null;
}
