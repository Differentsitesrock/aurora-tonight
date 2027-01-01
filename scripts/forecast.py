"""Fetch aurora (NOAA Kp) and cloud (MET Norway) forecasts and score each place per night."""
import json, math, os, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from places import PLACES
from box import EXTRA

TZ = ZoneInfo("Europe/Oslo")
UA = "aurora-tonight/1.0 github.com/Differentsitesrock/aurora-tonight"
KP_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json"
MET_URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat}&lon={lon}"
FIXTURES = os.environ.get("FIXTURES")  # folder with offline sample data, for local testing


def get_json(url, fixture):
    if FIXTURES:
        with open(os.path.join(FIXTURES, fixture)) as f:
            return json.load(f)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def parse_kp(raw):
    """Return {utc hour (datetime): kp}. Handles both the list-of-lists and list-of-dicts formats."""
    rows = raw
    if rows and isinstance(rows[0], list):
        head = rows[0]
        rows = [dict(zip(head, r)) for r in rows[1:]]
    out = {}
    for r in rows:
        t = datetime.fromisoformat(str(r["time_tag"]).replace("Z", "").replace(" ", "T")).replace(tzinfo=timezone.utc)
        kp = float(r["kp"])
        for h in range(3):  # each Kp value covers a 3-hour block
            out[t + timedelta(hours=h)] = kp
    return out


def parse_clouds(raw):
    out = {}
    for s in raw["properties"]["timeseries"]:
        t = datetime.fromisoformat(s["time"].replace("Z", "+00:00"))
        out[t] = s["data"]["instant"]["details"].get("cloud_area_fraction", 100.0)
    return out


def sun_elevation(lat, lon, t):
    """Approximate solar elevation in degrees (good to about 1 degree)."""
    d = t.timetuple().tm_yday + t.hour / 24
    g = math.radians(360 / 365.25 * (d - 81))
    decl = 23.44 * math.sin(g)
    hour_angle = (t.hour + t.minute / 60 + lon / 15 - 12) * 15
    la, de, ha = map(math.radians, (lat, decl, hour_angle))
    return math.degrees(math.asin(math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(ha)))


def kp_factor(kp, lat):
    """How likely the aurora is visible overhead/north at this latitude, 0..1.
    Around 69-70N you sit under the auroral oval, so even Kp 1-2 often shows."""
    eff = kp - max(0.0, 69.5 - lat) * 0.6
    return max(0.05, min(1.0, (eff + 1) / 5))


def night_hours(day, tz=TZ):
    """Local hours 17:00 to 03:00 belonging to the evening of `day`."""
    start = datetime(day.year, day.month, day.day, 17, tzinfo=tz)
    return [start + timedelta(hours=h) for h in range(11)]


def label(score):
    return "High" if score >= 60 else "Medium" if score >= 35 else "Low"


def sky_text(cloud):
    return "Clear" if cloud < 20 else "Mostly clear" if cloud < 45 else "Some cloud" if cloud < 70 else "Cloudy" if cloud < 90 else "Overcast"


def score_place(place, kp, clouds, day, after=None):
    hours = []
    tz = ZoneInfo(place["tz"]) if "tz" in place else TZ
    for lt in night_hours(day, tz):
        ut = lt.astimezone(timezone.utc)
        if after and lt < after:
            continue
        if ut not in clouds:
            continue
        if sun_elevation(place["lat"], place["lon"], ut) > -10:
            continue
        k = kp.get(ut)
        if k is None:
            continue
        c = clouds[ut]
        s = round(kp_factor(k, place.get("auroral_lat", place["lat"])) * (1 - c / 100) * 100)
        hours.append({"t": lt.strftime("%H:%M"), "kp": round(k, 1), "cloud": round(c), "score": s})
    if not hours:
        return None
    best = max(hours, key=lambda h: h["score"])
    avg_cloud = round(sum(h["cloud"] for h in hours) / len(hours))
    return {"score": best["score"], "label": label(best["score"]), "best_time": best["t"],
            "kp": max(h["kp"] for h in hours), "cloud": avg_cloud, "sky": sky_text(best["cloud"]), "hours": hours}


def build_forecast():
    kp = parse_kp(get_json(KP_URL, "kp.json"))
    now = datetime.now(TZ)
    # Until 04:00 "tonight" is the night that started yesterday evening (it runs to 03:00).
    # After that it is this evening, so the page is never empty in the morning.
    today = (now - timedelta(hours=4)).date()
    days = [today + timedelta(days=i) for i in range(3)]
    result = {"updated": now.strftime("%Y-%m-%d %H:%M"), "nights": [d.isoformat() for d in days], "places": {}}
    for p in PLACES:
        clouds = parse_clouds(get_json(MET_URL.format(lat=p["lat"], lon=p["lon"]), f"met-{p['slug']}.json"))
        result["places"][p["slug"]] = [score_place(p, kp, clouds, d, now - timedelta(hours=1) if i == 0 else None) for i, d in enumerate(days)]
    result["boxes"] = {}
    for p in EXTRA:  # only for the hotel box: a failure here must never stop the site
        try:
            clouds = parse_clouds(get_json(MET_URL.format(lat=p["lat"], lon=p["lon"]), f"met-{p['slug']}.json"))
            result["boxes"][p["slug"]] = [score_place(p, kp, clouds, d, now - timedelta(hours=1) if i == 0 else None) for i, d in enumerate(days)]
        except Exception as ex:
            print("box: skipped", p["slug"], ex)
    blocks = sorted(t for t in kp if t.hour % 3 == 0 and t >= now.astimezone(timezone.utc) - timedelta(hours=3))[:24]
    result["kp_series"] = [[t.astimezone(TZ).strftime("%a %H"), round(kp[t], 1)] for t in blocks]
    return result


if __name__ == "__main__":
    print(json.dumps(build_forecast(), indent=1)[:2000])
