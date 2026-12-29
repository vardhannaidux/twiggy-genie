"""Stops Render's free plan from putting the server to sleep.

Render stops a free server after 15 minutes without a visit. The next visitor then waits about a
minute, or gets a 502. So the server visits its own public address every 10 minutes, day and
night. A full month is at most 744 hours, and the free plan gives 750.
"""

import asyncio
import logging

import httpx2

INTERVAL_SECONDS = 10 * 60

logger = logging.getLogger(__name__)


async def keep_awake(url: str, http: httpx2.AsyncClient, interval: float = INTERVAL_SECONDS) -> None:
    while True:
        await asyncio.sleep(interval)
        try:
            await http.get(f"{url.rstrip('/')}/healthz")
        except httpx2.HTTPError as error:
            # The next visit is soon, so one failure does not matter.
            logger.warning("Could not visit our own address: %s", type(error).__name__)
