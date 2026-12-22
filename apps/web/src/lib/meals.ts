/** What people in India tend to eat at each time of day. Every name is a dish in the dataset. */
const MEALS = [
  { from: 5, name: "breakfast", dishes: ["Idli Sambar", "Masala Dosa", "Aloo Paratha", "Rava Upma", "Sprouts Chaat"] },
  {
    from: 11,
    name: "lunch",
    dishes: ["Veg Thali", "Hyderabadi Chicken Biryani", "Chole Bhature", "Paneer Butter Masala", "Lemon Rice"],
  },
  { from: 16, name: "an evening snack", dishes: ["Pani Puri", "Pav Bhaji", "Medu Vada", "Sprouts Chaat"] },
  {
    from: 19,
    name: "dinner",
    dishes: ["Dal Makhani", "Hyderabadi Chicken Biryani", "Paneer Butter Masala", "Veg Thali", "Millet Khichdi"],
  },
  {
    from: 23,
    name: "a late bite",
    dishes: ["Veg Hakka Noodles", "Chicken Kathi Roll", "Rasmalai", "Veg Dum Biryani", "Millet Khichdi"],
  },
] as const;

/** The meal for this moment. The restaurants are all in India, so their clock is the one that counts. */
export function mealAt(now: Date) {
  const hour = Number(
    new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hourCycle: "h23", timeZone: "Asia/Kolkata" }).format(now),
  );
  return MEALS.findLast((meal) => hour >= meal.from) ?? MEALS[MEALS.length - 1];
}
