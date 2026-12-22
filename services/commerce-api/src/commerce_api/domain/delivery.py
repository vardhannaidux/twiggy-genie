"""Distance, delivery time and opening hours."""

import math
from collections.abc import Iterable
from datetime import datetime, time
from typing import NamedTuple
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")

# Assumptions, since the dataset has neither roads nor addresses.
ROAD_FACTOR = 1.3  # roads are longer than straight lines
SPEED_KMH = 25  # a scooter in city traffic


class Point(NamedTuple):
    lat: float
    lng: float


# Users give a city, not an address, so we deliver to a fixed central point.
CITY_CENTRES: dict[str, Point] = {
    "Ahmedabad": Point(23.0225, 72.5714),
    "Bengaluru": Point(12.9716, 77.5946),
    "Bhopal": Point(23.2599, 77.4126),
    "Bhubaneswar": Point(20.2961, 85.8245),
    "Chandigarh": Point(30.7333, 76.7794),
    "Chennai": Point(13.0827, 80.2707),
    "Coimbatore": Point(11.0168, 76.9558),
    "Delhi": Point(28.6139, 77.2090),
    "Goa": Point(15.4909, 73.8278),
    "Gurugram": Point(28.4595, 77.0266),
    "Guwahati": Point(26.1445, 91.7362),
    "Hyderabad": Point(17.3850, 78.4867),
    "Indore": Point(22.7196, 75.8577),
    "Jaipur": Point(26.9124, 75.7873),
    "Kochi": Point(9.9312, 76.2673),
    "Kolkata": Point(22.5726, 88.3639),
    "Lucknow": Point(26.8467, 80.9462),
    "Mumbai": Point(19.0760, 72.8777),
    "Mysuru": Point(12.2958, 76.6394),
    "Nagpur": Point(21.1458, 79.0882),
    "Noida": Point(28.5355, 77.3910),
    "Patna": Point(25.5941, 85.1376),
    "Pune": Point(18.5204, 73.8567),
    "Surat": Point(21.1702, 72.8311),
    "Vijayawada": Point(16.5062, 80.6480),
    "Visakhapatnam": Point(17.6868, 83.2185),
}


def distance_km(a: Point, b: Point) -> float:
    """Straight-line distance (haversine)."""
    lat1, lat2 = math.radians(a.lat), math.radians(b.lat)
    dlat, dlng = lat2 - lat1, math.radians(b.lng - a.lng)
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def travel_minutes(km: float) -> int:
    return math.ceil(km * ROAD_FACTOR / SPEED_KMH * 60)


def eta_minutes(prep_minutes: Iterable[int], km: float) -> int:
    """Dishes cook side by side, so only the slowest one counts."""
    return max(prep_minutes) + travel_minutes(km)


def within_hours(opens_at: time, closes_at: time, now: datetime) -> bool:
    local = now.astimezone(INDIA).time()
    if opens_at <= closes_at:
        return opens_at <= local < closes_at
    return local >= opens_at or local < closes_at  # closes after midnight
