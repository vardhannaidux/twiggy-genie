"use client";

import { useRouter } from "next/navigation";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from "react";

import { api, ApiError } from "@/lib/api";
import type { Me } from "@/lib/types";

const TOKEN = "twiggy.token";
const CONVERSATION = "twiggy.conversation";
const CHANGED = "twiggy:storage";

const read = (key: string) => {
  try {
    return localStorage.getItem(key);
  } catch {
    return null; // Storage is blocked by the browser.
  }
};
const write = (key: string, value: string | null) => {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {}
  window.dispatchEvent(new Event(CHANGED));
};
const subscribe = (notify: () => void) => {
  window.addEventListener("storage", notify);
  window.addEventListener(CHANGED, notify);
  return () => {
    window.removeEventListener("storage", notify);
    window.removeEventListener(CHANGED, notify);
  };
};

export const savedConversation = {
  get: () => read(CONVERSATION),
  set: (id: string | null) => write(CONVERSATION, id),
};

type Session = {
  /** undefined while the page is still loading, null when signed out. */
  token: string | null | undefined;
  me: Me | null;
  error: ApiError | null;
  signIn: (token: string) => void;
  signOut: () => Promise<void>;
  setMe: (me: Me) => void;
  retry: () => void;
};
const SessionContext = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const token = useSyncExternalStore<string | null | undefined>(
    subscribe,
    () => read(TOKEN),
    () => undefined,
  );
  const [loaded, setLoaded] = useState<{ token: string; me: Me | null; error: ApiError | null } | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!token) return;
    let current = true;
    api.me(token).then(
      (me) => current && setLoaded({ token, me, error: null }),
      (error: ApiError) => {
        if (!current) return;
        if (error.status === 401) {
          write(CONVERSATION, null);
          write(TOKEN, null);
        } else setLoaded({ token, me: null, error });
      },
    );
    return () => {
      current = false;
    };
  }, [token, attempt]);

  const signIn = useCallback((next: string) => {
    write(CONVERSATION, null);
    write(TOKEN, next);
  }, []);
  const signOut = useCallback(async () => {
    if (token) await api.logOut(token).catch(() => undefined);
    write(CONVERSATION, null);
    write(TOKEN, null);
  }, [token]);

  const value = useMemo<Session>(() => {
    const mine = loaded && loaded.token === token ? loaded : null;
    return {
      token,
      me: mine?.me ?? null,
      error: mine?.error ?? null,
      signIn,
      signOut,
      setMe: (me) => token && setLoaded({ token, me, error: null }),
      retry: () => setAttempt((n) => n + 1),
    };
  }, [token, loaded, signIn, signOut]);
  return <SessionContext value={value}>{children}</SessionContext>;
}

export function useSession() {
  const session = useContext(SessionContext);
  if (!session) throw new Error("useSession needs SessionProvider");
  return session;
}

/** Sends signed-out visitors to log in, and brings them back afterwards. */
export function useRequireSignIn() {
  const session = useSession();
  const router = useRouter();
  useEffect(() => {
    if (session.token === null) {
      router.replace(`/login?next=${encodeURIComponent(location.pathname + location.search)}`);
    }
  }, [session.token, router]);
  return session;
}
