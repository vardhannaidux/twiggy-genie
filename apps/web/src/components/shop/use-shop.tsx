"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";

import { useSession } from "@/components/account/session";
import { toast } from "@/components/ui/toast";
import { api, ApiError, isUnreachable, messageOf } from "@/lib/api";
import type { Cart, Order, Preview } from "@/lib/types";

/** An order shown for approval. Genie keeps its own confirmation id, so it is confirmed through the chat. */
export type Review = { preview: Preview; via: "genie" | "cart" };

type Conflict = { dishId: string; quantity: number; message: string };

type Shop = {
  cart: Cart | null;
  setCart: (cart: Cart) => void;
  reloadCart: () => Promise<void>;
  /** The dish being changed, or "all" while the whole cart is. */
  changing: string | null;
  addDish: (dishId: string, quantity?: number) => Promise<void>;
  setQuantity: (dishId: string, quantity: number) => Promise<void>;
  clear: () => Promise<void>;
  problem: string | null;
  setProblem: (problem: string | null) => void;
  conflict: Conflict | null;
  resolveConflict: (replace: boolean) => Promise<void>;

  review: Review | null;
  setReview: (review: Review | null) => void;
  startReview: () => Promise<void>;
  /** Places a cart review. Genie's reviews go through onConfirmWithGenie. */
  confirm: () => Promise<void>;
  placing: boolean;
  setPlacing: (placing: boolean) => void;
  placed: Order | null;
  setPlaced: (order: Order | null) => void;
  registerGenie: (confirm: (() => Promise<void>) | null) => void;
};
const ShopContext = createContext<Shop | null>(null);

const STALE = new Set(["CONFIRMATION_EXPIRED", "CONFIRMATION_STALE", "CONFIRMATION_INVALID", "CONFIRMATION_USED"]);

export function ShopProvider({ children }: { children: ReactNode }) {
  const { token } = useSession();
  // Remounting on sign-in or sign-out means one person never sees another's cart.
  return (
    <ShopState key={token ?? "none"} token={token ?? null}>
      {children}
    </ShopState>
  );
}

function ShopState({ token, children }: { token: string | null; children: ReactNode }) {
  const [cart, setCart] = useState<Cart | null>(null);
  const [changing, setChanging] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [conflict, setConflict] = useState<Conflict | null>(null);
  const [review, setReview] = useState<Review | null>(null);
  const [placing, setPlacing] = useState(false);
  const [placed, setPlaced] = useState<Order | null>(null);
  // State updates arrive too late to stop a fast double click. A ref does not.
  const inFlight = useRef(false);
  const genieConfirm = useRef<(() => Promise<void>) | null>(null);

  const reloadCart = useCallback(async () => {
    if (!token) return;
    try {
      setCart(await api.cart(token));
    } catch (error) {
      setProblem(messageOf(error));
    }
  }, [token]);

  useEffect(() => {
    if (!token) return;
    let current = true;
    api.cart(token).then(
      (next) => current && setCart(next),
      (error) => current && setProblem(messageOf(error)),
    );
    return () => {
      current = false;
    };
  }, [token]);

  const change = useCallback(
    async (
      key: string,
      action: (token: string) => Promise<Cart>,
      { onDone, onError }: { onDone?: (cart: Cart) => void; onError?: (error: ApiError) => boolean } = {},
    ) => {
      if (!token || inFlight.current) return;
      inFlight.current = true;
      setChanging(key);
      setProblem(null);
      try {
        const next = await action(token);
        setCart(next);
        onDone?.(next);
        // Any change to the cart cancels the approval, as it does on the server.
        setReview(null);
      } catch (error) {
        if (!(error instanceof ApiError && onError?.(error))) setProblem(messageOf(error));
      } finally {
        inFlight.current = false;
        setChanging(null);
      }
    },
    [token],
  );

  const add = useCallback(
    (dishId: string, quantity: number, replace: boolean) =>
      change(dishId, (t) => api.changeItem(t, { dish_id: dishId, quantity, mode: "add", replace_cart: replace }), {
        onDone: (cart) => {
          const item = cart.items.find((line) => line.dish_id === dishId);
          if (item) toast(`${item.name} is in your cart`);
        },
        onError: (error) => {
          if (error.code !== "CART_RESTAURANT_CONFLICT") return false;
          setConflict({ dishId, quantity, message: error.message });
          return true;
        },
      }),
    [change],
  );

  const startReview = useCallback(async () => {
    if (!token || inFlight.current) return;
    inFlight.current = true;
    setPlacing(true);
    setProblem(null);
    try {
      setReview({ preview: await api.previewOrder(token), via: "cart" });
    } catch (error) {
      setProblem(messageOf(error));
    } finally {
      inFlight.current = false;
      setPlacing(false);
    }
  }, [token]);

  const placeFromCart = useCallback(
    async (preview: Preview) => {
      if (!token || !preview.confirmation_id) return;
      try {
        const result = await api.placeOrder(token, preview.confirmation_id);
        if (result.status === "placed" && result.order) {
          setPlaced(result.order);
          setReview(null);
          await reloadCart();
        } else {
          setReview({
            via: "cart",
            preview: {
              ...preview,
              confirmation_id: result.confirmation_id ?? undefined,
              expires_at: result.expires_at ?? preview.expires_at,
              requires_reconfirmation: false,
              reconfirmation_reasons: result.reasons,
            },
          });
        }
      } catch (error) {
        const code = error instanceof ApiError ? error.code : "";
        const orderId = error instanceof ApiError ? error.details.order_id : undefined;
        if (code === "CONFIRMATION_USED" && typeof orderId === "string") {
          // An earlier try did go through. Show that order instead of making another.
          setPlaced(await api.order(token, orderId));
          setReview(null);
          await reloadCart();
        } else if (STALE.has(code)) {
          setReview(null);
          setProblem("Your cart changed or the review timed out. Nothing was ordered. Please review it again.");
          await reloadCart();
        } else if (isUnreachable(error)) {
          // The review stays: its id works only once, so pressing again cannot order twice.
          setProblem(
            "The connection dropped, so we don't know if the order went through. Press again to check. It can't be ordered twice.",
          );
        } else {
          setReview(null);
          setProblem(messageOf(error));
          await reloadCart();
        }
      }
    },
    [token, reloadCart],
  );

  const confirm = useCallback(async () => {
    if (!review || inFlight.current) return;
    inFlight.current = true;
    setPlacing(true);
    setProblem(null);
    try {
      if (review.via === "genie") await genieConfirm.current?.();
      else await placeFromCart(review.preview);
    } catch (error) {
      setProblem(messageOf(error));
    } finally {
      inFlight.current = false;
      setPlacing(false);
    }
  }, [review, placeFromCart]);

  const value = useMemo<Shop>(
    () => ({
      cart,
      setCart,
      reloadCart,
      changing,
      addDish: (dishId, quantity = 1) => add(dishId, quantity, false),
      setQuantity: (dishId, quantity) =>
        change(dishId, (t) => api.changeItem(t, { dish_id: dishId, quantity, mode: "set" })),
      clear: () => change("all", api.emptyCart, { onDone: () => toast("Cart emptied") }),
      problem,
      setProblem,
      conflict,
      resolveConflict: async (replace) => {
        const waiting = conflict;
        setConflict(null);
        if (replace && waiting) await add(waiting.dishId, waiting.quantity, true);
      },
      review,
      setReview,
      startReview,
      confirm,
      placing,
      setPlacing,
      placed,
      setPlaced,
      registerGenie: (callback) => {
        genieConfirm.current = callback;
      },
    }),
    [cart, reloadCart, changing, add, change, problem, conflict, review, startReview, confirm, placing, placed],
  );
  return <ShopContext value={value}>{children}</ShopContext>;
}

export function useShop() {
  const shop = useContext(ShopContext);
  if (!shop) throw new Error("useShop needs ShopProvider");
  return shop;
}
