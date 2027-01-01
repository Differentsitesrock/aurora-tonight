"""Facts that do not change from day to day: darkness, midnight sun, cloud history and the Kp a place needs.

Cloud history comes from data/climate.json, made by tools/cloud_history.py from NASA POWER (satellite, hourly).
Without the file the pages simply leave those lines out.
"""
import json, math, os
from datetime import date, datetime, timedelta, timezone

from forecast import sun_elevation

_F = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "climate.json")
_D = json.load(open(_F)) if os.path.exists(_F) else {"years": "", "stay": {}}
STAY, YEARS = _D["stay"], _D["years"]  # {"3": {"avg", "low", "high"}}: share of stays with at least one evening with gaps in the clouds
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def dark_hours(lat, lon, month):
    """Hours with sun below -10 degrees on the 15th of the month (approximate)."""
    t0 = datetime(2027, month, 15, tzinfo=timezone.utc)
    return sum(1 for h in range(0, 24 * 4) if sun_elevation(lat, lon, t0 + timedelta(minutes=15 * h)) < -10) / 4


def _declination(d):
    n = (d - date(2000, 1, 1)).days
    g, q = math.radians(357.529 + .98560028 * n), 280.459 + .98564736 * n
    lon = math.radians(q + 1.915 * math.sin(g) + .020 * math.sin(2 * g))
    return math.degrees(math.asin(math.sin(math.radians(23.439)) * math.sin(lon)))


def midnight_sun(p, year=2027):
    """First and last date when the top of the sun stays above a flat horizon all night, or None.
    Same definition as timeanddate.com (checked against its dates for Tromsø, Alta, Lofoten, Narvik and Bodø)."""
    ds = [d for d in (date(year, 4, 1) + timedelta(i) for i in range(150)) if p["lat"] + _declination(d) - 90 > -.833]
    return (ds[0], ds[-1]) if ds else None


def polar_night(p, year=2026):
    """True when the sun does not rise in the middle of December."""
    return 90 - p["lat"] + _declination(date(year, 12, 15)) < -.833


def kp_needed(p):
    """Kp (rounded) that gives at least a medium chance (score 35) under a clear, dark sky: kp_factor() solved for Kp."""
    return round(.75 + max(0.0, 69.5 - p.get("auroral_lat", p["lat"])) * .6)
