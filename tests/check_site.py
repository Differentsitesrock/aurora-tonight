"""Checks the built site in dist/. Run after: SITE_URL=https://auroratonight.no FIXTURES=tests/fixtures python3 scripts/build.py"""
import os, re, sys
from datetime import date
sys.path.insert(0, "scripts")
from places import PLACES, NORWAY, ABROAD
from climate import midnight_sun, kp_needed
from tours import summer_ok
OUT, bad = "dist", []
pages = {}
for d, _, fs in os.walk(OUT):
    for f in fs:
        if f == "index.html" and "/box" not in d:
            pages[os.path.relpath(d, OUT).replace(".", "") if d != OUT else ""] = open(os.path.join(d, f), encoding="utf-8").read()
for path, h in pages.items():
    text = re.sub(r"<(script|style).*?</\1>", "", h, flags=re.S)
    if re.search(r">\s*(None|nan)\b|\{[a-z_]+\[|\{e\(", text): bad.append((path, "leftover code or None"))
    t = re.search(r"<title>(.*?)</title>", h).group(1)
    if len(t) > 70: bad.append((path, "long title", t))
    for href in re.findall(r'href="([^"#?]+)[^"]*"', text):
        if re.match(r"https?:|mailto:", href): continue
        full = os.path.normpath(os.path.join(OUT, href.lstrip("/")) if href.startswith("/") else os.path.join(OUT, path, href))
        if not (os.path.isfile(full) or os.path.isfile(os.path.join(full, "index.html"))): bad.append((path, "dead link", href))
    for u in re.findall(r'href="(https://www\.(?:getyourguide|viator)\.com[^"]*)"', text):
        if "LNJPLGB" not in u and "P00339132" not in u: bad.append((path, "no partner id", u))
for u in re.findall(r"<loc>https://auroratonight.no/(.*?)</loc>", open(OUT + "/sitemap.xml").read()):
    if u.strip("/") not in pages: bad.append(("sitemap", u))
# Light months: answer "no" and never offer aurora tours. Dark months: aurora tours.
for p in PLACES:
    for m in ("may", "june", "july"):
        h = pages[f"{p['slug']}/{m}"]
        if f'data-place="{p["slug"]}-summer"' not in h or "See aurora tours" in h: bad.append((p["slug"], m, "summer page"))
    if f'data-place="{p["slug"]}"' not in pages[f"{p['slug']}/january"]: bad.append((p["slug"], "january"))
# Same midnight sun dates as timeanddate.com (via arcticnorway.com, read 1 Jan 2027)
for slug, a, b in (("tromso", (5, 18), (7, 25)), ("alta", (5, 17), (7, 26)), ("lofoten", (5, 25), (7, 18)), ("narvik", (5, 24), (7, 19)), ("bodo", (5, 31), (7, 12))):
    p = next(x for x in PLACES if x["slug"] == slug)
    if midnight_sun(p) != (date(2027, *a), date(2027, *b)): bad.append((slug, midnight_sun(p)))
kp = {p["slug"]: kp_needed(p) for p in PLACES}
if not kp["tromso"] <= kp["abisko"] <= kp["reykjavik"] <= kp["rovaniemi"]: bad.append(kp)
for t, ok in (("Alta Fjord Whale Watching", False), ("From Kiruna: Narvik Fjords Day Trip", False), ("Midnight Sun Fjord Cruise", True), ("Northern Lights Cruise", False), ("Husky Sledding in the fjords", False), ("Airport transfer Tromsø", False), ("Sea Eagle RIB Safari", True)):
    if summer_ok({"title": t}, "narvik") != ok: bad.append(("summer filter", t))
if not summer_ok({"title": "Whale Watching"}, "reykjavik"): bad.append("whales in Reykjavik")
if any(p["name"] in re.search(r'id="grid".*?</table>', pages[""], re.S).group(0) for p in ABROAD): bad.append("place outside Norway in the Norwegian grid")
if "Sami" in pages["reykjavik"]: bad.append("Sami camp in Iceland")
# Lofoten in summer: every page is there, offers summer tours only, and the light fits the midnight sun dates
import lofoten
L = next(p for p in PLACES if p["slug"] == "lofoten")
for s in lofoten.NAMES:
    h = pages.get(f"lofoten/{s}", "")
    if 'data-place="lofoten-summer"' not in h or "See aurora tours" in h or 'data-place="lofoten"' in h: bad.append(("lofoten", s))
    if "\u2014" in h.split("<script")[0]: bad.append(("lofoten", s, "long dash"))
for d, up_all_night, dark in ((date(2027, 5, 24), False, False), (date(2027, 5, 25), True, False), (date(2027, 7, 18), True, False), (date(2027, 7, 19), False, False), (date(2027, 8, 15), False, False), (date(2027, 8, 28), False, True)):
    _, s, k = lofoten.sun_times(L, d)
    if (d.month, d.day) not in ((5, 24), (7, 19)) and (s == 0) != up_all_night or (k > 0) != dark: bad.append(("light", d, s, k))
if not re.search(r"25 May to 18 Jul.*19 Jul to (\d+) Aug.*(\d+) Aug to 30 Sep", pages["lofoten/summer"]): bad.append("light line")
css = open(OUT + "/style.css").read()
if css.count("{") != css.count("}"): bad.append("style.css: unbalanced braces")
if "lofoten/summer/" not in open(OUT + "/sitemap.xml").read(): bad.append("lofoten/summer not in the sitemap")
print(len(pages), "pages checked,", len(bad), "problems")
for b in bad[:30]: print(" ", b)
sys.exit(bool(bad))
