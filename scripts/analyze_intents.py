"""Read-only feasibility check: which official intents can the dataset satisfy?

Usage: python scripts/analyze_intents.py [dataset_dir]
Travel time assumes the delivery model proposed in docs/ARCHITECTURE.md; change it there and here together.
"""

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dataset/original/twiggy_genie_v1"
R, D, I = (
    json.loads((DATA / f"{n}.json").read_text(encoding="utf-8")) for n in ("restaurants", "dishes", "intents")
)
byr = {r["id"]: r for r in R}
base = lambda n: re.sub(r" \((Regular|Large|Combo|Special)\)$", "", n)

DIET = {"veg": {"veg"}, "eggetarian": {"veg", "egg"}, "nonveg": {"veg", "egg", "nonveg"}}
SPEED_KMH, ROAD_FACTOR = 25, 1.3


def centre(city):
    rs = [r for r in R if r["city"] == city]
    return sum(r["lat"] for r in rs) / len(rs), sum(r["lng"] for r in rs) / len(rs)


def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    )
    return 2 * 6371 * math.asin(math.sqrt(h))


def travel(r):
    return math.ceil(km(centre(r["city"]), (r["lat"], r["lng"])) * ROAD_FACTOR / SPEED_KMH * 60)


def safe(d, p):
    ok = (
        d["veg_type"] == "veg" and d["jain_friendly"]
        if p["diet"] == "jain"
        else d["veg_type"] in DIET[p["diet"]]
    )
    return ok and not set(d["allergens"]) & set(p["allergens"])


print("## Base dishes: count | cuisine | types | jain | spice range | allergen sets")
g = defaultdict(list)
for d in D:
    g[base(d["name"])].append(d)
for n, ds in sorted(g.items(), key=lambda x: (byr[x[1][0]["restaurant_id"]]["cuisine"], x[0])):
    print(
        n,
        len(ds),
        sorted({byr[d["restaurant_id"]]["cuisine"] for d in ds}),
        {d["veg_type"] for d in ds},
        {d["jain_friendly"] for d in ds},
        (min(d["spice_level"] for d in ds), max(d["spice_level"] for d in ds)),
        {tuple(d["allergens"]) for d in ds},
        sep=" | ",
    )
print(
    "exact duplicate (restaurant,name) groups",
    sum(v > 1 for v in Counter((d["restaurant_id"], d["name"]) for d in D).values()),
)
print("suffixes", Counter((re.search(r"\((\w+)\)$", d["name"]) or [None, "none"])[1] for d in D))
print(
    "dish price by restaurant price_band",
    {
        b: (min(x), round(sum(x) / len(x)), max(x))
        for b in (1, 2, 3)
        for x in [[d["price"] for d in D if byr[d["restaurant_id"]]["price_band"] == b]]
    },
)

print("\n## Travel minutes from city centre")
for c in sorted({r["city"] for r in R}):
    t = sorted(travel(r) for r in R if r["city"] == c)
    print(c, [round(x, 4) for x in centre(c)], "min/median/max", t[0], t[len(t) // 2], t[-1])

print(
    "\n## 'Spice House' lookups",
    [(r["id"], r["name"], r["city"]) for r in R if "Spice House" in r["name"] or r["name"].endswith(" 7")],
)
print("late-night restaurants", [(r["id"], r["city"]) for r in R if r["open_hours"].startswith("18")])

RULE = [
    ("spicy", lambda d, r: d["spice_level"] >= 3),
    ("light jain", lambda d, r: d["spice_level"] <= 2),
    ("prawn curry", lambda d, r: "Prawn" in d["name"]),
    ("paneer biryani", lambda d, r: "Paneer Biryani" in d["name"]),
    ("chicken biryani", lambda d, r: "Chicken Biryani" in d["name"]),
    ("egg fried rice", lambda d, r: "Egg Fried Rice" in d["name"]),
    ("chinese", lambda d, r: r["cuisine"] == "Chinese"),
    ("dessert", lambda d, r: r["cuisine"] == "Desserts"),
]
print("\n## Intent feasibility (open restaurants in the user's city)")
for i in I:
    p, e = i["profile"], i["expect"]
    pool = [
        d for d in D if byr[d["restaurant_id"]]["city"] == p["city"] and byr[d["restaurant_id"]]["is_open"]
    ]
    rule = next((f for k, f in RULE if k in i["text"]), lambda d, r: True)
    m = [d for d in pool if rule(d, byr[d["restaurant_id"]])]
    s = [d for d in m if safe(d, p)]
    cap = e.get("max_total")
    b = [d for d in s if not cap or d["price"] <= cap]
    if i["id"] == 1:
        b = [d for d in b if d["prep_minutes"] + travel(byr[d["restaurant_id"]]) <= 30]
    print(
        i["id"],
        p["city"],
        i["text"][:45],
        "match",
        len(m),
        "safe",
        len(s),
        "safe+limits",
        len(b),
        "price",
        (min(d["price"] for d in b), max(d["price"] for d in b)) if b else "-",
        sorted({base(d["name"]) for d in b})[:6],
        sep=" | ",
    )
