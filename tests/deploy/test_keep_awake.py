"""The server keeps itself awake by day and rests at night."""

import asyncio
from datetime import datetime

import httpx2
import pytest

from deploy.keep_awake import INDIA, INTERVAL_SECONDS, is_day, keep_awake


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 25, hour, minute, tzinfo=INDIA)


@pytest.mark.parametrize(
    ("hour", "minute", "day"),
    [(0, 59, True), (1, 0, False), (6, 59, False), (7, 0, True), (12, 0, True), (23, 0, True)],
)
def test_rests_only_between_1_and_7_in_india(hour: int, minute: int, day: bool) -> None:
    assert is_day(at(hour, minute)) is day


def test_visits_often_enough_for_render() -> None:
    assert INTERVAL_SECONDS < 15 * 60


def visits(hour: int, *, fails: bool = False) -> list[str]:
    seen: list[str] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(str(request.url))
        if fails:
            raise httpx2.ConnectError("no network")
        return httpx2.Response(200)

    async def run() -> None:
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(answer)) as http:
            task = asyncio.create_task(keep_awake("https://site.test/", http, 0.01, lambda: at(hour)))
            await asyncio.sleep(0.3)
            assert not task.done()
            task.cancel()

    asyncio.run(run())
    return seen


def test_visits_its_own_address_by_day() -> None:
    seen = visits(12)
    assert len(seen) > 1
    assert set(seen) == {"https://site.test/healthz"}


def test_makes_no_visits_at_night() -> None:
    assert visits(3) == []


def test_one_failed_visit_does_not_stop_the_next() -> None:
    assert len(visits(12, fails=True)) > 1
