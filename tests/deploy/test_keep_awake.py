"""The server visits itself, so that the free plan never puts it to sleep."""

import asyncio

import httpx2

from deploy.keep_awake import INTERVAL_SECONDS, keep_awake


def test_visits_often_enough_for_render() -> None:
    assert INTERVAL_SECONDS < 15 * 60


def visits(*, fails: bool = False) -> list[str]:
    seen: list[str] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(str(request.url))
        if fails:
            raise httpx2.ConnectError("no network")
        return httpx2.Response(200)

    async def run() -> None:
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(answer)) as http:
            task = asyncio.create_task(keep_awake("https://site.test/", http, 0.01))
            await asyncio.sleep(0.3)
            assert not task.done()
            task.cancel()

    asyncio.run(run())
    return seen


def test_visits_its_own_address() -> None:
    seen = visits()
    assert len(seen) > 1
    assert set(seen) == {"https://site.test/healthz"}


def test_one_failed_visit_does_not_stop_the_next() -> None:
    assert len(visits(fails=True)) > 1
