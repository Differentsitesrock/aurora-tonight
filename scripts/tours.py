"""Real tours from the Viator Partner API (affiliate, basic access).

Needs env VIATOR_API_KEY (GitHub secret). Without it, or on any error, returns {} and
the site falls back to plain search links + the GetYourGuide widget.
FIXTURES=<dir> reads <dir>/viator-<slug>.json instead of calling the API.
"""
import json, os, sys, time, urllib.request
from places import AFFILIATE

API = os.environ.get("VIATOR_API", "https://api.viator.com/partner") + "/search/freetext"
KEY = os.environ.get("VIATOR_API_KEY", "").strip()
FIXTURES = os.environ.get("FIXTURES")
LIVE = "https://auroratonight.no"


def _img(product):
    best = None
    for im in product.get("images") or []:
        for v in im.get("variants") or []:
            w = v.get("width") or 0
            if 400 <= w <= 800 and (best is None or w > best[0]):
                best = (w, v.get("url"))
        if best:
            break
    if not best:
        for im in product.get("images") or []:
            vs = im.get("variants") or []
            if vs:
                return vs[-1].get("url")
    return best[1] if best else None


def _duration(d):
    d = d or {}
    m = d.get("fixedDurationInMinutes") or d.get("variableDurationFromMinutes")
    if not m:
        return ""
    h = m / 60
    return f"{h:.0f} h" if h == int(h) else f"{h:.1f} h"


def _url(u):
    if not u:
        return None
    if "pid=" not in u and AFFILIATE.get("viator"):
        u += ("&" if "?" in u else "?") + f"pid={AFFILIATE['viator']}&mcid=42383&medium=api"
    return u


MATCH = {"tromso": ["tromso", "tromsø"], "alta": ["alta"], "lofoten": ["lofoten", "svolvaer", "svolvær", "leknes", "reine"],
         "senja": ["senja", "finnsnes"], "lyngen": ["lyngen"], "narvik": ["narvik"], "kirkenes": ["kirkenes"], "bodo": ["bodo", "bodø"],
         "abisko": ["abisko", "kiruna"], "rovaniemi": ["rovaniemi"], "reykjavik": ["reykjavik", "reykjavík"]}
# Summer tours (shown May to July, when it is too light for the aurora).
SUMMER_YES = ("midnight sun", "kayak", "fjord", "boat", "cruise", "hik", "whale", "puffin", "eagle", "wildlife", "fishing", "sailing", "rib ", "canoe", "e-bike", "sightseeing", "national park", "golden circle", "summer")
SUMMER_NO = ("northern light", "aurora", "winter", "snow", "husky", "dog sled", "dogsled", "sledding", "reindeer sle", "ice fishing", "ice floating", "christmas", "polar night", "airport", "transfer")


def _local(t, slug):
    """Keep only tours that start in this place (freetext search also returns Tromsø, Iceland, Alaska...)."""
    url = t["url"].lower().split("/tours/")[-1].split("/")[0] if "/tours/" in t["url"] else ""
    words = MATCH.get(slug, [slug])
    return any(w in url for w in words) or any(w in t["title"].lower() for w in words)


def _parse(data):
    out = []
    for p in ((data.get("products") or {}).get("results") or []):
        rv = p.get("reviews") or {}
        price = ((p.get("pricing") or {}).get("summary") or {}).get("fromPrice")
        t = {"title": p.get("title", "").strip(), "img": _img(p), "url": _url(p.get("productUrl")),
             "rating": rv.get("combinedAverageRating"), "reviews": rv.get("totalReviews") or 0,
             "duration": _duration(p.get("duration")), "price": price,
             "currency": (p.get("pricing") or {}).get("currency", "EUR")}
        if t["title"] and t["url"] and t["img"]:
            out.append(t)
    # Prefer well-reviewed tours, keep the API's relevance order otherwise.
    out.sort(key=lambda t: -(t["reviews"] >= 20 and (t["rating"] or 0) >= 4.5))
    return out


def _fetch(place, term=None):
    if FIXTURES:
        f = os.path.join(FIXTURES, f"viator-{place['slug']}{'-2' if term else ''}.json")
        return json.load(open(f)) if os.path.exists(f) else {}
    body = {"searchTerm": term or f"northern lights {place['name']}", "currency": "EUR",
            "searchTypes": [{"searchType": "PRODUCTS", "pagination": {"start": 1, "count": 30}}]}
    req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST", headers={
        "exp-api-key": KEY, "Accept": "application/json;version=2.0", "Accept-Language": "en-US",
        "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def summer_ok(t, slug):
    s = t["title"].lower()
    if "whale" in s and slug != "reykjavik":  # whale season in Northern Norway is November to January
        return False
    if s.startswith("from ") and ":" in s and not any(w in s.split(":")[0] for w in MATCH.get(slug, [slug])):
        return False  # "From Kiruna: Narvik Fjords" does not start in Narvik
    return any(w in s for w in SUMMER_YES) and not any(w in s for w in SUMMER_NO)


def fetch_summer(p):
    """Midnight sun tours first, then boat trips, hikes and wildlife in the same place."""
    ts, seen = [], set()
    for term in (f"midnight sun {p['name']}", f"{p['name']} summer"):
        for t in _parse(_fetch(p, term)):
            if _local(t, p["slug"]) and summer_ok(t, p["slug"]) and t["url"] not in seen:
                seen.add(t["url"])
                ts.append(t)
        if len(ts) >= 6:
            break
    return sorted(ts, key=lambda t: "midnight sun" not in t["title"].lower())[:6]


def fetch_tours(places):
    if not KEY and not FIXTURES:
        print("tours: no VIATOR_API_KEY, using links only")
        return {}
    res = {}
    for p in places:
        try:
            ts = [t for t in _parse(_fetch(p)) if _local(t, p["slug"])]
            if len(ts) < 3:  # second try: everything in the place, keep aurora-related tours
                seen = {t["url"] for t in ts}
                ts += [t for t in _parse(_fetch(p, p["name"])) if _local(t, p["slug"]) and t["url"] not in seen
                       and any(w in t["title"].lower() for w in ("aurora", "northern light", "night", "polar"))]
            res[p["slug"]] = ts[:6]
        except Exception as ex:  # never break the hourly build over tours
            body = ex.read().decode(errors="replace")[:300] if hasattr(ex, "read") else ""
            print("tours:", p["slug"], type(ex).__name__, str(ex)[:200], body, file=sys.stderr)
            res[p["slug"]] = []
        try:
            res[p["slug"] + "-summer"] = fetch_summer(p)
        except Exception as ex:
            print("tours: summer", p["slug"], type(ex).__name__, str(ex)[:200], file=sys.stderr)
            res[p["slug"] + "-summer"] = []
    print("tours:", {k: len(v) for k, v in res.items()})
    return res


def live_tours(site=LIVE, max_hours=72):
    """The tours the live site shows now ({} when they are missing or too old to trust the prices)."""
    req = urllib.request.Request(site + "/tours.json", headers={"User-Agent": "auroratonight.no build"})
    d = json.load(urllib.request.urlopen(req, timeout=20))
    return d if d and time.time() - d.get("_at", 0) < max_hours * 3600 else {}


if __name__ == "__main__":
    # Run by .github/workflows/tours.yml: writes the file only when the live site's tours are over 12 h old
    sys.path.insert(0, os.path.dirname(__file__))
    from places import PLACES
    out = sys.argv[1]
    try:
        live = live_tours(max_hours=12)
    except Exception as ex:
        print("tours: live file not read,", ex)
        live = {}
    if live and "--force" not in sys.argv:
        print("tours: fresh enough, skipping")
        sys.exit(0)
    res = fetch_tours(PLACES)
    if res and any(res.values()):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump({**res, "_at": int(time.time())}, open(out, "w"), ensure_ascii=False)
