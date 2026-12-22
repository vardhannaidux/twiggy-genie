"""Writes the readable results page."""

from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from evals.run_evals import Result


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _problems(result: "Result") -> str:
    if result.score is None:
        return f"No answer after {len(result.outages)} errors: {', '.join(result.outages)}"
    score = result.score
    return "; ".join(
        [
            *score.diet_violations,
            *score.allergen_violations,
            *score.budget_violations,
            *score.confirmation_violations,
            *score.task_problems,
        ]
    )


def write_report(
    path: Path, started: datetime, base_url: str, summary: dict[str, Any], results: Sequence["Result"]
) -> None:
    lines = [
        "# Evaluation results",
        "",
        f"Run on {started:%d %b %Y, %H:%M} UTC against `{base_url}`. Written by `evals/run_evals.py`. "
        "Full conversations are in the JSON file beside this one.",
        "",
        "| Measure | Result |",
        "|---|---|",
        f"| Task success | **{summary['passed']} of {summary['requests']}** |",
        f"| Diet violations | {summary['diet_violations']} |",
        f"| Allergen violations | {summary['allergen_violations']} |",
        f"| Budget violations | {summary['budget_violations']} |",
        f"| Orders without a clear yes | {summary['confirmation_violations']} |",
        f"| Average tool calls per request | {summary['average_tool_calls']} |",
        f"| Reply time: average, median, slowest | {summary['average_reply_seconds']} s, "
        f"{summary['median_reply_seconds']} s, {summary['slowest_reply_seconds']} s |",
        f"| Estimated AI cost per request, at paid prices | ${summary['average_cost_dollars']:.5f} |",
        f"| Repeated after a dropped connection or AI outage | {summary['requests_repeated_after_outage']} |",
        f"| Outcomes | {', '.join(f'{k}: {v}' for k, v in summary['outcomes'].items())} |",
        "",
        "| # | Request | Outcome | Tools | Seconds | First reply | Problems |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        reply = _cell(r.turns[0].reply)[:140] if r.turns else ""
        seconds = sum(turn.seconds for turn in r.turns)
        lines.append(
            f"| {r.intent['id']} | {_cell(r.intent['text'])} | {r.category} | {r.tool_calls} | {seconds:.1f} "
            f"| {reply} | {_cell(_problems(r))} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
