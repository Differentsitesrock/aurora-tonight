"""Make data/climate.json: how often a stay of some nights gets an evening with gaps in the clouds. Run by hand, once a year at most.

Source: NASA POWER hourly CLOUD_AMT (CERES SYN1deg satellite data, 1 degree grid, free to use, no key).
An evening counts when at least 2 hours in a row between 18:00 and 02:00 local time have less than 70 % cloud,
the same limit as between "Some cloud" and "Cloudy" on the site.
  python3 tools/cloud_history.py <cache folder>
"""
import json, os, sys, time, urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from places import PLACES

Y0, Y1, LIMIT, RUN = 2005, 2024, 70, 2
URL = ("https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=CLOUD_AMT&community=RE&format=JSON&time-standard=UTC"
       "&longitude={lon}&latitude={lat}&start={a}&end={b}")


def load(p, cache):
    """{UTC hour: cloud %} for one place, one request per five years, kept in the cache folder."""
    out = {}
    for y in range(Y0, Y1 + 1, 5):
        f = os.path.join(cache, f"{p['slug']}-{y}.json")
        if not os.path.exists(f):
            u = URL.format(lon=p["lon"], lat=p["lat"], a=f"{y}0101", b=f"{min(y + 4, Y1)}1231")
            with urllib.request.urlopen(u, timeout=300) as r:
                d = json.load(r)["properties"]["parameter"]["CLOUD_AMT"]
            json.dump(d, open(f, "w"))
            time.sleep(2)
        out.update(json.load(open(f)))
    return out


def evenings(p, hours):
    """{date: True/False} for each evening with full data."""
    tz, res = ZoneInfo(p.get("tz", "Europe/Oslo")), {}
    d, end = date(Y0, 1, 1), date(Y1, 12, 30)
    while d <= end:
        t0 = datetime(d.year, d.month, d.day, 18, tzinfo=tz).astimezone(timezone.utc)
        v = [hours.get((t0 + timedelta(hours=h)).strftime("%Y%m%d%H"), -999) for h in range(8)]
        if min(v) >= 0:
            run = best = 0
            for x in v:
                run = run + 1 if x < LIMIT else 0
                best = max(best, run)
            res[d] = best >= RUN
        d += timedelta(days=1)
    return res


def main(cache):
    """Writes the average over all places, October to March. Single months and the ranking of places are left out on purpose:
    checked 1 Jan 2027, they differ between this source and weather models (weatherspark.com, MERRA-2), the average does not."""
    os.makedirs(cache, exist_ok=True)
    per = {n: [] for n in (1, 3, 5, 7)}
    for p in PLACES:
        ev = evenings(p, load(p, cache))
        for n in per:
            s = [[ev.get(d + timedelta(days=k)) for k in range(n)] for d in ev if d.month in (10, 11, 12, 1, 2, 3)]
            s = [x for x in s if None not in x]
            per[n].append(sum(any(x) for x in s) / len(s))
        print(p["slug"], [round(per[n][-1] * 100) for n in per])
    res = {str(n): {"avg": round(sum(v) / len(v), 3), "low": round(min(v), 3), "high": round(max(v), 3)} for n, v in per.items()}
    json.dump({"years": f"{Y0} to {Y1}", "source": "NASA POWER CLOUD_AMT (CERES SYN1deg)", "limit": LIMIT, "stay": res}, open(os.path.join(ROOT, "data", "climate.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
