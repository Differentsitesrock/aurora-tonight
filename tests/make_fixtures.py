"""Write sample NOAA/MET files to tests/fixtures for offline builds (FIXTURES=tests/fixtures)."""
import json, os, random, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, "scripts")
from places import PLACES
out = "tests/fixtures"; os.makedirs(out, exist_ok=True)
random.seed(4)
t0 = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
kp = [["time_tag", "kp", "observed", "noaa_scale"]] + [[(t0 + timedelta(hours=3 * i)).strftime("%Y-%m-%d %H:%M:%S"), f"{random.choice([1.67,2.33,3,3.67,4.33]):.2f}", "predicted", None] for i in range(32)]
json.dump(kp, open(f"{out}/kp.json", "w"))
for n, p in enumerate(PLACES):
    base = [10, 30, 60, 80][n % 4]
    ts = [{"time": (t0 + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ"), "data": {"instant": {"details": {"cloud_area_fraction": max(0, min(100, base + random.randint(-25, 25)))}}}} for h in range(96)]
    json.dump({"properties": {"timeseries": ts}}, open(f"{out}/met-{p['slug']}.json", "w"))
