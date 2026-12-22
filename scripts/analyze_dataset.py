"""Read-only profile of the official dataset. Backs the figures in docs/DATASET_ANALYSIS.md.

Usage: python scripts/analyze_dataset.py [dataset_dir]
"""

import csv
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dataset/original/twiggy_genie_v1"


def load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def section(title: str) -> None:
    print(f"\n## {title}")


R, D, I = load("restaurants.json"), load("dishes.json"), load("intents.json")
byr = {r["id"]: r for r in R}

section("Shape and integrity")
for label, rows in (("restaurants", R), ("dishes", D)):
    print(
        label,
        len(rows),
        "unique ids",
        len({x["id"] for x in rows}),
        "key sets",
        sorted({tuple(x) for x in rows}),
    )
    print("  types", {k: dict(Counter(type(x[k]).__name__ for x in rows)) for k in rows[0]})
    print("  null/blank", {k: sum(x[k] is None or x[k] == "" for x in rows) for k in rows[0]})
print("orphan dishes", sum(d["restaurant_id"] not in byr for d in D))
print("dishes per restaurant", Counter(Counter(d["restaurant_id"] for d in D).values()))


def csv_row(row):
    return {k: ";".join(v) if isinstance(v, list) else str(v) for k, v in row.items()}


for name, rows in (("restaurants", R), ("dishes", D)):
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as fh:
        got = list(csv.DictReader(fh))
    print(
        name,
        "csv/json mismatches",
        sum(a != csv_row(b) for a, b in zip(got, rows, strict=False)) + abs(len(got) - len(rows)),
    )

section("Restaurants")
for k in ("city", "cuisine", "open_hours", "is_open", "price_band"):
    print(k, dict(Counter(r[k] for r in R)))
print("closed", [(r["id"], r["city"]) for r in R if not r["is_open"]])
print("rating", min(r["rating"] for r in R), max(r["rating"] for r in R))
for c in sorted({r["city"] for r in R}):
    rs = [r for r in R if r["city"] == c]
    print(
        c,
        "n",
        len(rs),
        "lat",
        min(r["lat"] for r in rs),
        max(r["lat"] for r in rs),
        "lng",
        min(r["lng"] for r in rs),
        max(r["lng"] for r in rs),
    )
print("templated-description exceptions:")
for r in R:
    if r["description"] != f"{r['cuisine']} favourites in {r['city']}, cooked fresh.":
        print(" ", r["id"], r["name"], r["city"], "open" if r["is_open"] else "CLOSED", "|", r["description"])

section("Dishes")
for k in ("veg_type", "jain_friendly", "spice_level", "prep_minutes"):
    print(k, dict(sorted(Counter(d[k] for d in D).items())))
print("jain x type", dict(Counter((d["veg_type"], d["jain_friendly"]) for d in D)))
print(
    "allergens",
    dict(Counter(a for d in D for a in d["allergens"])),
    "none",
    sum(not d["allergens"] for d in D),
)
print("price", min(d["price"] for d in D), st.median(d["price"] for d in D), max(d["price"] for d in D))
print("rating", min(d["rating"] for d in D), max(d["rating"] for d in D))
dup = Counter((d["restaurant_id"], d["name"]) for d in D)
print("repeated name in a restaurant: groups", sum(v > 1 for v in dup.values()), "max", max(dup.values()))
attrs = defaultdict(set)
for d in D:
    attrs[d["name"]].add((d["veg_type"], d["jain_friendly"], d["spice_level"], tuple(d["allergens"])))
print("names with inconsistent attributes", {n: sorted(v) for n, v in attrs.items() if len(v) > 1})
cuis = defaultdict(set)
for d in D:
    cuis[d["name"]].add(byr[d["restaurant_id"]]["cuisine"])
print("distinct names", len(attrs))
for n in sorted(attrs):
    v = min(attrs[n])
    print(
        f"  {n} | {v[0]} | jain={v[1]} | spice{v[2]}+ | {','.join(v[3]) or '-'} | {','.join(sorted(cuis[n]))}"
    )

section("Intents")
groups = defaultdict(list)
for i in I:
    groups[
        (i["text"], i["profile"]["diet"], tuple(i["profile"]["allergens"]), json.dumps(i["expect"]))
    ].append(i["id"])
for k, ids in groups.items():
    print(ids, *k, sep=" | ")
print("profile keys", Counter(tuple(i["profile"]) for i in I))
