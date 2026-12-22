"""The order-status simulator.

All stage times are fixed when the order is placed. The status is then a pure
function of the clock, so it survives restarts and needs no polling, which would
keep the free database awake.
"""

import math
from datetime import datetime, timedelta

from twiggy_shared.vocabulary import OrderStatus

# Not sped up, so there is always a real minute in which to cancel.
ACCEPT_AFTER = timedelta(seconds=15)
PREPARE_AFTER = timedelta(seconds=60)

CANCELLABLE = frozenset({OrderStatus.PLACED, OrderStatus.ACCEPTED})

Schedule = list[tuple[OrderStatus, datetime]]


def build_schedule(placed_at: datetime, prep_minutes: int, travel: int, speed: float) -> Schedule:
    """`speed` 10 means ten simulated minutes pass per real minute."""
    preparing = placed_at + PREPARE_AFTER
    leaves = preparing + timedelta(minutes=prep_minutes / speed)
    return [
        (OrderStatus.PLACED, placed_at),
        (OrderStatus.ACCEPTED, placed_at + ACCEPT_AFTER),
        (OrderStatus.PREPARING, preparing),
        (OrderStatus.OUT_FOR_DELIVERY, leaves),
        (OrderStatus.DELIVERED, leaves + timedelta(minutes=travel / speed)),
    ]


def reached(schedule: Schedule, now: datetime) -> Schedule:
    """Stages that have happened. PLACED always has."""
    return [stage for index, stage in enumerate(schedule) if index == 0 or stage[1] <= now]


def minutes_remaining(schedule: Schedule, now: datetime, speed: float, eta: int) -> int:
    """Time left in simulated minutes, never more than the original estimate."""
    seconds = (schedule[-1][1] - now).total_seconds()
    return min(eta, max(0, math.ceil(seconds / 60 * speed)))
