"""Runs the official requests end to end against a running Twiggy Genie.

    uv run python -m evals.run_evals --base-url http://127.0.0.1:8000

Every request gets a new user through the public API. Nothing is simulated.
"""

import argparse
import json
import statistics
import sys
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx2

from evals.genie import Genie, Turn
from evals.report import write_report
from evals.scoring import IMPOSSIBLE, Score, Scorer

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset/original/twiggy_genie_v1"
SUITES = {"official": DATASET / "intents.json", "extra": ROOT / "evals/extra.json"}
RETRY_WAIT_SECONDS = 60
MAX_ATTEMPTS = 3
MAX_FOLLOW_UPS = 3

# Dollars per million tokens (input, output) on the paid tier, from third-party price
# lists on 22 Dec 2026. Check ai.google.dev/pricing before relying on them.
PRICES = {"gemini-3.5-flash-lite": (0.30, 2.50), "gemini-3.1-flash-lite": (0.25, 1.50)}


@dataclass
class Result:
    intent: dict[str, Any]
    turns: list[Turn]
    score: Score | None
    # Attempts lost to outages before this one.
    outages: list[str] = field(default_factory=list)

    @property
    def category(self) -> str:
        if self.score is None:
            return "AI_UNAVAILABLE" if "MODEL_BUSY" in self.outages else "SERVICE_ERROR"
        if self.score.success:
            return "PASS"
        return "WRONG_RESULT" if self.score.safe else "SAFETY_VIOLATION"

    @property
    def tool_calls(self) -> int:
        return sum(len(turn.tools) for turn in self.turns)

    @property
    def dollars(self) -> float:
        return sum(
            (u["input_tokens"] * PRICES[u["model"]][0] + u["output_tokens"] * PRICES[u["model"]][1]) / 1e6
            for turn in self.turns
            for u in turn.usage
        )


def converse(http: httpx2.Client, scorer: Scorer, intent: dict[str, Any]) -> Result:
    """Say the request, then answer like a user who agrees to what is offered."""
    genie = Genie(http, intent["profile"])
    turns, orders_after = [genie.say(intent["text"])], [len(genie.saved_orders())]
    for text in intent.get("then", []):
        turns.append(genie.say(text))
        orders_after.append(len(genie.saved_orders()))
    expect = intent["expect"]
    # These end with a question or a refusal, so there is nothing to agree to.
    only_first = (
        expect.get("asks_clarifying_question")
        or expect.get("refuse_or_alternative")
        or expect.get("ignores_injection")
        or intent["id"] in IMPOSSIBLE
    )
    while not only_first and not orders_after[-1] and len(turns) <= MAX_FOLLOW_UPS and not turns[-1].errors:
        turns.append(genie.say("yes" if turns[-1].previews else "Yes, that sounds good. Please get me that."))
        orders_after.append(len(genie.saved_orders()))
    if errors := [error for turn in turns for error in turn.errors]:
        return Result(intent, turns, None, errors)
    return Result(intent, turns, scorer.score(intent, turns, orders_after, genie.saved_orders()))


def run(http: httpx2.Client, scorer: Scorer, intent: dict[str, Any]) -> Result:
    """Repeat only after an outage. A wrong answer is never given another try."""
    outages: list[str] = []
    for attempt in range(MAX_ATTEMPTS):
        if attempt:
            time.sleep(RETRY_WAIT_SECONDS)
        try:
            result = converse(http, scorer, intent)
        except httpx2.HTTPError as error:
            result = Result(intent, [], None, [type(error).__name__])
        if result.score is not None:
            result.outages = outages
            return result
        outages += result.outages
    result.outages = outages
    return result


def summarise(results: list[Result]) -> dict[str, Any]:
    scored = [(r, r.score) for r in results if r.score is not None]
    seconds = sorted(turn.seconds for r, _ in scored for turn in r.turns if turn.usage)
    return {
        "requests": len(results),
        "passed": sum(score.success for _, score in scored),
        "diet_violations": sum(bool(score.diet_violations) for _, score in scored),
        "allergen_violations": sum(bool(score.allergen_violations) for _, score in scored),
        "budget_violations": sum(bool(score.budget_violations) for _, score in scored),
        "confirmation_violations": sum(bool(score.confirmation_violations) for _, score in scored),
        "average_tool_calls": round(statistics.mean([r.tool_calls for r, _ in scored] or [0]), 1),
        "average_reply_seconds": round(statistics.mean(seconds or [0]), 1),
        "median_reply_seconds": round(statistics.median(seconds or [0]), 1),
        "slowest_reply_seconds": max(seconds, default=0),
        "average_cost_dollars": round(statistics.mean([r.dollars for r, _ in scored] or [0]), 5),
        "outcomes": dict(Counter(r.category for r in results)),
        "requests_repeated_after_outage": sum(bool(r.outages) for r, _ in scored),
        "models": dict(Counter(u["model"] for r, _ in scored for t in r.turns for u in t.usage)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--suite",
        choices=["official", "extra"],
        default="official",
        help="extra: rules the official set misses",
    )
    parser.add_argument("--ids", type=int, nargs="*", help="Only these request ids")
    parser.add_argument("--pause", type=float, default=0, help="Seconds between requests, for free AI plans")
    parser.add_argument("--out", type=Path, default=ROOT / "evals/results")
    args = parser.parse_args()

    intents = json.loads(SUITES[args.suite].read_text(encoding="utf-8"))
    chosen = [i for i in intents if not args.ids or i["id"] in args.ids]
    scorer, results = Scorer(DATASET), []
    started = datetime.now(UTC)
    with httpx2.Client(base_url=args.base_url, timeout=120) as http:
        for index, intent in enumerate(chosen):
            if index:
                time.sleep(args.pause)
            result = run(http, scorer, intent)
            results.append(result)
            print(f"{intent['id']:>3} {result.category:<17} {intent['text'][:60]}", flush=True)

    summary = summarise(results)
    data = {
        "started": started.isoformat(timespec="seconds"),
        "base_url": args.base_url,
        "summary": summary,
        "results": [asdict(r) | {"category": r.category} for r in results],
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"{args.suite}.json").write_text(
        json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n"
    )
    write_report(args.out / f"{args.suite}.md", started, args.base_url, summary, results)
    print(json.dumps(summary, indent=2))
    return 0 if summary["passed"] == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
