import type { Allergen, Diet, OrderStatus, VegType } from "./types";

export const rupees = (amount: number) => `₹${amount.toLocaleString("en-IN")}`;

export const DIETS: Record<Diet, { label: string; hint: string }> = {
  veg: { label: "Vegetarian", hint: "No meat, fish or egg" },
  eggetarian: { label: "Eggetarian", hint: "Vegetarian plus egg" },
  jain: { label: "Jain", hint: "Only dishes marked Jain-friendly" },
  nonveg: { label: "Everything", hint: "Meat, fish and egg included" },
};

export const ALLERGENS: Record<Allergen, string> = {
  dairy: "Dairy",
  egg: "Egg",
  gluten: "Gluten",
  peanut: "Peanut",
  shellfish: "Shellfish",
  soy: "Soy",
  tree_nut: "Tree nuts",
};

// The cities in the dataset. Others are accepted, but have no restaurants.
export const CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];

// Every cuisine in the dataset.
export const CUISINES = [
  "Biryani",
  "South Indian",
  "North Indian",
  "Chinese",
  "Street Food",
  "Seafood",
  "Healthy",
  "Desserts",
];

export const VEG_TYPES: Record<VegType, string> = { veg: "Veg", egg: "Contains egg", nonveg: "Non-veg" };

export const SPICE = ["No heat", "Mild", "Gentle heat", "Medium heat", "Hot", "Very hot"];

export const STATUS: Record<OrderStatus, { label: string; detail: string }> = {
  PLACED: { label: "Placed", detail: "Waiting for the restaurant to accept" },
  ACCEPTED: { label: "Accepted", detail: "The kitchen starts in a moment" },
  PREPARING: { label: "Cooking", detail: "The kitchen is on it" },
  OUT_FOR_DELIVERY: { label: "On the way", detail: "Your food has left the restaurant" },
  DELIVERED: { label: "Delivered", detail: "Enjoy your meal" },
  CANCELLED: { label: "Cancelled", detail: "This order was cancelled" },
};
export const JOURNEY: OrderStatus[] = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
export const isActive = (status: OrderStatus) => status !== "DELIVERED" && status !== "CANCELLED";

export const clock = (iso: string) => new Date(iso).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
