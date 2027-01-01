"""Write sample NOAA/MET files to tests/fixtures for offline builds (FIXTURES=tests/fixtures)."""
import json, os, random, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, "scripts")
from places import PLACES
from box import EXTRA
out = "tests/fixtures"; os.makedirs(out, exist_ok=True)
random.seed(4)
t0 = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
kp = [["time_tag", "kp", "observed", "noaa_scale"]] + [[(t0 + timedelta(hours=3 * i)).strftime("%Y-%m-%d %H:%M:%S"), f"{random.choice([1.67,2.33,3,3.67,4.33]):.2f}", "predicted", None] for i in range(32)]
json.dump(kp, open(f"{out}/kp.json", "w"))
for n, p in enumerate(PLACES + EXTRA):
    base = [10, 30, 60, 80][n % 4]
    ts = [{"time": (t0 + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data": {"instant": {"details": {"cloud_area_fraction": max(0, min(100, base + random.randint(-25, 25)))}}}} for h in range(96)]
    json.dump({"properties": {"timeseries": ts}}, open(f"{out}/met-{p['slug']}.json", "w"))
img = "data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 3 2'%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop stop-color='%238a7cff'/%3E%3Cstop offset='1' stop-color='%235cf2a6'/%3E%3C/linearGradient%3E%3Crect width='3' height='2' fill='url(%23g)'/%3E%3C/svg%3E"
names = ["Northern Lights Chase by Minibus with Hot Drinks and Photos", "Small-Group Aurora Hunt with Professional Photographer", "Aurora Camp with Sami Lavvu and Campfire Dinner", "Northern Lights Fjord Cruise", "Private Aurora Chase in Electric Car", "Husky Sledding Under the Northern Lights"]
for p in PLACES:
    res = [{"productCode": f"{i}X", "title": t, "images": [{"variants": [{"width": 480, "height": 320, "url": img}]}], "reviews": {"totalReviews": 40 + 97 * i, "combinedAverageRating": 4.9 - i * .1},
            "duration": {"fixedDurationInMinutes": 240 + 60 * i}, "pricing": {"summary": {"fromPrice": 109 + 20 * i}, "currency": "EUR"}, "productUrl": f"https://www.viator.com/tours/x/{i}?pid=P00339132&mcid=42383&medium=api"} for i, t in enumerate(names)]
    json.dump({"products": {"results": res}}, open(f"{out}/viator-{p['slug']}.json", "w"))
    summer = ["Midnight Sun Cruise", "Sea Eagle Boat Safari", "Northern Lights Chase", "Guided Summer Hike", "Husky Sledding"]
    res = [{**res[0], "title": f"{t} in {p['name']}", "productUrl": f"https://www.viator.com/tours/{p['name']}/s{i}?pid=P00339132"} for i, t in enumerate(summer)]
    json.dump({"products": {"results": res}}, open(f"{out}/viator-{p['slug']}-2.json", "w"))
