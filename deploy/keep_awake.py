"""Stops Render's free plan from putting the server to sleep while people may visit.

Render stops a free server after 15 minutes without a visit, and the next visitor then waits
about a minute. So the server visits its own public address every 10 minutes. It rests at night,
because Render's free hours are limited and shared with the owner's other projects.
"""

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx2

INTERVAL_SECONDS = 10 * 60
INDIA = ZoneInfo("Asia/Kolkata")
REST_FROM, REST_UNTIL = 1, 7  # 1 am to 7 am: about 560 of the 750 free hours in a month

logger = logging.getLogger(__name__)


def is_day(now: datetime) -> bool:
    return not REST_FROM <= now.astimezone(INDIA).hour < REST_UNTIL


async def keep_awake(
    url: str,
    http: httpx2.AsyncClient,
    interval: float = INTERVAL_SECONDS,
    now: Callable[[], datetime] = lambda: datetime.now(INDIA),
) -> None:
    while True:
        await asyncio.sleep(interval)
        if not is_day(now()):
            continue
        try:
            await http.get(f"{url.rstrip('/')}/healthz")
        except httpx2.HTTPError as error:
            # The next visit is soon, so one failure does not matter.
            logger.warning("Could not visit our own address: %s", type(error).__name__)
