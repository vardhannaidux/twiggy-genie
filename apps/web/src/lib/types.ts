// Mirrors packages/shared/src/twiggy_shared/contracts.py and the agent's events.

export type Diet = "veg" | "eggetarian" | "jain" | "nonveg";
export type VegType = "veg" | "egg" | "nonveg";
export type Allergen = "dairy" | "egg" | "gluten" | "peanut" | "shellfish" | "soy" | "tree_nut";
export type OrderStatus = "PLACED" | "ACCEPTED" | "PREPARING" | "OUT_FOR_DELIVERY" | "DELIVERED" | "CANCELLED";

export type Notice = { code: string; message: string };

export type Profile = {
  diet: Diet;
  allergens: Allergen[];
  unverified_allergens: string[];
  city: string | null;
  /** House, street and area. Missing from servers older than this field. */
  address?: string | null;
  budget: number | null;
};
export type Me = { id: string; email: string | null; profile: Profile };
export type ProfileInput = {
  diet: Diet;
  allergens: string[];
  city: string | null;
  address: string | null;
  budget: number | null;
};

export type Dish = {
  id: string;
  name: string;
  veg_type: VegType;
  jain_friendly: boolean;
  spice_level: number;
  allergens: Allergen[];
  price: number;
  prep_minutes: number;
  rating: number;
  eta_minutes: number | null;
};
export type MenuDish = Dish & { restaurant_id: string; safe_for_you: boolean; unsafe_reasons: string[] };

export type Restaurant = {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  rating: number;
  price_band: number;
  is_open: boolean;
  open_hours: string;
  distance_km: number | null;
};
export type RestaurantMatch = Restaurant & {
  min_eta_minutes: number | null;
  matching_dishes: Dish[];
  matching_dish_count: number;
};
export type SearchResult = {
  restaurants: RestaurantMatch[];
  total: number;
  hidden_unsafe_dishes: number;
  hidden_reasons: string[];
  similar_restaurants: Pick<Restaurant, "id" | "name" | "city" | "cuisine">[];
  notices: Notice[];
};
export type Menu = { restaurant: Restaurant; dishes: MenuDish[]; notices: Notice[] };

export type CartItem = {
  dish_id: string;
  name: string;
  unit_price: number;
  quantity: number;
  line_total: number;
  unsafe_reasons: string[];
};
export type Cart = {
  restaurant: Restaurant | null;
  items: CartItem[];
  total: number;
  eta_minutes: number | null;
  version: number;
  notices: Notice[];
};

/** An order waiting for the user's yes. Genie's previews never include the confirmation id. */
export type Preview = Cart & {
  delivery_address: string;
  confirmation_id?: string;
  expires_at: string;
  requires_reconfirmation: boolean;
  reconfirmation_reasons: Notice[];
};

export type Order = {
  id: string;
  status: OrderStatus;
  restaurant_id: string;
  restaurant_name: string;
  items: { dish_id: string; name: string; unit_price: number; quantity: number }[];
  total: number;
  delivery_address: string;
  eta_minutes: number;
  minutes_remaining: number | null;
  can_cancel: boolean;
  placed_at: string;
  events: { status: OrderStatus; at: string }[];
};

/** Something this person has ordered before and can order again. */
export type UsualDish = { dish: Dish; restaurant_id: string; restaurant_name: string; times_ordered: number };

export type PlaceOrderResult = {
  status: "placed" | "reconfirmation_required";
  order: Order | null;
  confirmation_id: string | null;
  expires_at: string | null;
  total: number;
  reasons: Notice[];
};

export type Conversation = {
  id: string;
  messages: { role: "user" | "assistant"; text: string }[];
  preview: Preview | null;
  last_order_id: string | null;
};

// Genie shortens tool results before showing them: empty fields are left out.
export type ToolDish = Pick<Dish, "id" | "name" | "price"> & Partial<Dish>;
export type ToolRestaurant = Pick<Restaurant, "id" | "name"> & Partial<RestaurantMatch> & { dishes?: ToolDish[] };
export type ToolResult = {
  restaurants?: ToolRestaurant[];
  total?: number;
  hidden_unsafe_dishes?: number;
  hidden_reasons?: string[];
  restaurant?: ToolRestaurant;
  dishes?: ToolDish[];
  not_allowed_for_user?: { name: string; unsafe_reasons?: string[] }[];
  notices?: Notice[];
  error?: { code: string; message: string };
} & Record<string, unknown>;

export type AgentEvent =
  | { event: "conversation"; data: { id: string } }
  | { event: "text"; data: { text: string } }
  | { event: "text_reset"; data: Record<string, never> }
  | { event: "tool_start"; data: { id: string; name: string; arguments: Record<string, unknown> } }
  | {
      event: "tool_end";
      data: {
        id: string;
        name: string;
        ok: boolean;
        blocked_by_genie: boolean;
        duration_ms: number;
        result: ToolResult;
      };
    }
  | { event: "cart"; data: Cart }
  | { event: "preview"; data: Preview }
  | { event: "order"; data: Order }
  | { event: "error"; data: { code: string; message: string } }
  | { event: "done"; data: { tool_calls: number } };
