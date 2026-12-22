/**
 * Copies a few real dishes out of the dataset for the taste demo on the home page, which
 * works before anyone signs in and so cannot ask the API. Nothing here is typed by hand.
 *
 *   npm run sample
 */
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const dataset = path.join(root, "../../dataset/original/twiggy_genie_v1");
const read = async (name) => JSON.parse(await readFile(path.join(dataset, name), "utf8"));
const [dishes, restaurants] = [await read("dishes.json"), await read("restaurants.json")];

const CHOSEN = [
  "D0680", "D1804", "D2226", "D2476", "D2978", "D2155",
  "D0526", "D2153", "D2329", "D2001", "D1703", "D0730",
]; // prettier-ignore

const sample = CHOSEN.map((id) => {
  const dish = dishes.find((d) => d.id === id);
  const { name: restaurant, city } = restaurants.find((r) => r.id === dish.restaurant_id);
  const { name, veg_type, jain_friendly, allergens, price } = dish;
  return { id, name, veg_type, jain_friendly, allergens, price, restaurant, city };
});
await writeFile(path.join(root, "src/lib/sample-dishes.json"), JSON.stringify(sample, null, 2) + "\n");
