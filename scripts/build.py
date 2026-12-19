"""Build the static site into dist/. Run: python scripts/build.py"""
import json, math, os, shutil, sys
from datetime import date, datetime, timedelta, timezone
from html import escape as e

sys.path.insert(0, os.path.dirname(__file__))
from places import PLACES, tour_links
from forecast import build_forecast, sun_elevation
from guides import GUIDES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist")
SITE = os.environ.get("SITE_URL", "").rstrip("/")
NAME = "Aurora Tonight Norway"
HERO = open(os.path.join(ROOT, "static", "hero.svg.html")).read()
COL = {"High": "var(--a)", "Medium": "var(--mid)", "Low": "var(--low)"}
BY = {p["slug"]: p for p in PLACES}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
SEASON = ["y", "y", "y", "m", "", "", "", "m", "y", "y", "y", "y"]
KP = ["Quiet. A faint glow on the northern horizon is possible.", "Weak. Pale arcs on a dark, clear night.",
      "Fair. Often visible from Tromsø and Alta.", "Good. Clear arcs overhead, some movement.",
      "Strong. Bright, moving curtains are likely.", "Storm (G1). Colours and fast motion, visible across Norway.",
      "Strong storm. Rare. Seen far south in Europe.", "Severe storm. A few times per decade.", "Extreme.",
      "Extreme. Seen from southern Europe."]
COAST = [[67, 13.8], [67.3, 14.3], [67.9, 15], [68.1, 13], [68.4, 14.6], [68.5, 15.8], [69, 16], [69.3, 16.9], [69.6, 17.6],
         [69.8, 18.5], [70, 19.5], [70.2, 20.5], [70, 21.5], [70.3, 22.5], [70.6, 23.5], [71, 24.5], [71.1, 25.8], [70.9, 27],
         [71.1, 28], [70.7, 29.5], [70.3, 31], [69.8, 30.8], [69.4, 28.9], [69.9, 27.4], [69.5, 25.8], [68.6, 24.9], [69, 23],
         [69.3, 21], [69.06, 20.55], [68.4, 18.1], [68, 17.9], [67.5, 16.3], [67, 15.8]]
COMPARE = [("tromso", "alta"), ("tromso", "lofoten"), ("alta", "kirkenes"), ("lofoten", "senja"), ("tromso", "lyngen")]
FAQ = [("Can I see the northern lights tonight?", "It depends on three things: aurora activity, darkness and clear skies. The grid on this page combines all three for every place, updated every hour."),
       ("Do I need a tour to see the northern lights?", "No, but it helps. Guides drive to wherever the sky is clear, often 1 to 3 hours away, which makes the difference on cloudy nights."),
       ("What Kp do I need in Northern Norway?", "Very little. Tromsø, Alta and the rest of Northern Norway sit under the aurora oval, so Kp 1 to 3 is often enough when the sky is clear and dark."),
       ("When is the northern lights season in Norway?", "From about late September to late March. From late April to mid August the nights are too light.")]


def lab(s): return "High" if s >= 60 else "Medium" if s >= 35 else "Low"
def day_name(iso, i): return ["Tonight", "Tomorrow"][i] if i < 2 else date.fromisoformat(iso).strftime("%A")
def kp_btn(kp, text=None): return f'<button class="kp" data-k="{kp}">{text or f"Kp {kp:g}"}</button>'


def dark_hours(lat, lon, month):
    """Hours with sun below -10 degrees on the 15th of the month (approximate)."""
    t0 = datetime(2027, month, 15, tzinfo=timezone.utc)
    return sum(1 for h in range(0, 24 * 4) if sun_elevation(lat, lon, t0 + timedelta(minutes=15 * h)) < -10) / 4


def ranked(fc, i):
    rows = [(p, fc["places"][p["slug"]][i]) for p in PLACES if fc["places"][p["slug"]][i]]
    return sorted(rows, key=lambda r: -r[1]["score"])


def best(fc, i):
    r = ranked(fc, i)
    return r[0] if r else (PLACES[0], None)


def faq_html(items):
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}
    return ("".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in items)
            + f'<script type="application/ld+json">{json.dumps(ld)}</script>')


def page(path, title, desc, body, depth, fc):
    up = "../" * depth
    canon = f'<link rel="canonical" href="{SITE}/{path}">' if SITE else ""
    bp, bn = best(fc, 0)
    bar = (f'<div class="bar2"><div class="w"><span><b>Best tonight: {e(bp["name"])}</b> · {bn["label"] if bn else "Low"} chance</span>'
           f'<a class="btn" href="{e(tour_links(bp)[0][2])}" rel="sponsored noopener" target="_blank">Book a tour</a></div></div>')
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">{canon}
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}style.css"></head><body>
<div class="w"><nav><b><a href="{up}" style="color:inherit;text-decoration:none">{NAME}</a></b><a href="{up}#grid">Where &amp; when</a><a href="{up}#map">Map</a><a href="{up}#tours">Tours</a><a href="{up}guide/">Guide</a></nav></div>
{body}
{bar}
<dialog id="kpd"><button class="x" id="kpx">Close</button><h2>The Kp scale</h2><p class="k">How strong the northern lights are, from 0 to 9. In Northern Norway you are right under the aurora, so even low numbers can give a show.</p><div class="sc">{''.join(f'<b data-k="{k}" style="background:{COL[lab(80 if k >= 4 else 50 if k >= 2 else 10)]}">{k}</b><span>{t}</span>' for k, t in enumerate(KP))}</div><p class="note">Clear skies and darkness matter as much as Kp.</p></dialog>
<footer><div class="w">Aurora data: <a href="https://www.swpc.noaa.gov/">NOAA SWPC</a>. Weather data: <a href="https://api.met.no/">MET Norway</a> (CC BY 4.0). Forecasts are estimates, not guarantees. <a href="{up}about/">About, affiliate links and privacy</a></div></footer>
<script>{{const d=document.getElementById('kpd');document.querySelectorAll('.kp').forEach(b=>b.onclick=()=>{{const k=Math.round(+b.dataset.k);d.querySelectorAll('.sc b').forEach(x=>x.classList.toggle('on',+x.dataset.k===k));d.showModal()}});document.getElementById('kpx').onclick=()=>d.close();const s=document.getElementById('sky');if(s&&matchMedia('(prefers-reduced-motion: reduce)').matches)s.pauseAnimations()}}</script>
</body></html>"""
    full = os.path.join(OUT, path)
    os.makedirs(full, exist_ok=True)
    with open(os.path.join(full, "index.html"), "w") as f:
        f.write(html)


def tour_cards(p):
    return "".join(f'<div class="c tour"><p class="k">{e(src)}</p><h3>{e(t)}</h3><a class="btn{" s" if i == 2 else ""}" href="{e(u)}" rel="sponsored noopener" target="_blank">Browse on {e(src)}</a></div>' for i, (src, t, u) in enumerate(tour_links(p)))


def book_cards(fc):
    (p0, n0), (p1, n1) = best(fc, 0), best(fc, 1)
    out = ""
    if n0:
        out += f'<div class="c"><p class="k">Tonight · {n0["label"]} chance</p><h3 style="font-size:24px">{e(p0["name"])}</h3><p style="margin:0">{n0["sky"]} around {n0["best_time"]}, Kp up to {n0["kp"]:g}. Chases usually leave around 18:00–20:00.</p><a class="btn" href="{e(tour_links(p0)[0][2])}" rel="sponsored noopener" target="_blank">See tonight\'s tours in {e(p0["name"])}</a></div>'
    if n1:
        out += f'<div class="c t2"><p class="k">Tomorrow · {n1["label"]} chance</p><h3 style="font-size:24px">{e(p1["name"])}</h3><p style="margin:0">{n1["sky"]} around {n1["best_time"]}. Book a day ahead for the best choice.</p><a class="btn" href="{e(tour_links(p1)[0][2])}" rel="sponsored noopener" target="_blank">Book tomorrow\'s tours in {e(p1["name"])}</a></div>'
    out += f'<div class="c t2" style="border-color:#ffffff30"><p class="k">Not in the north yet?</p><h3 style="font-size:24px">Stay near the lights</h3><p style="margin:0">Hotels in {e(p0["name"])} and beyond, close to dark skies.</p><a class="btn s" href="{e(tour_links(p0)[2][2])}" rel="sponsored noopener" target="_blank">Find places to stay</a></div>'
    return f'<div class="bk">{out}</div><p class="note">We may earn a commission from bookings, at no extra cost to you.</p>'


def summary(fc):
    r = ranked(fc, 0)
    if not r:
        return "No forecast data right now. Check back in an hour."
    (p, n), kp = r[0], max(x[1]["kp"] for x in r)
    act = "strong" if kp >= 4 else "moderate" if kp >= 2.5 else "low"
    good = [x[0]["name"] for x in r if x[1]["score"] >= 35]
    cloudy = [x[0]["name"] for x in r if x[1]["cloud"] >= 70]
    txt = f"Aurora activity is <b>{act} tonight</b> ({kp_btn(kp)}). "
    if good:
        txt += f"Your best chances are in <b>{', '.join(good[:3])}</b>, with the clearest sky around {n['best_time']}. "
    else:
        txt += "Clouds or weak activity make it a tough night almost everywhere. "
    if cloudy:
        txt += f"{', '.join(cloudy[:3])} look{'s' if len(cloudy) == 1 else ''} cloudy, so a guided chase towards clearer skies is the safest bet. "
    t = ranked(fc, 1)
    if t and t[0][1]["score"] > n["score"]:
        txt += f"Tomorrow looks better, especially for {t[0][0]['name']}."
    return txt


def grid(fc, up):
    head = "<tr><th></th>" + "".join(f"<th>{day_name(iso, i)}</th>" for i, iso in enumerate(fc["nights"])) + "</tr>"
    rows = ""
    for p, _ in ranked(fc, 0):
        cells = ""
        for n in fc["places"][p["slug"]]:
            if not n:
                cells += "<td>–</td>"
            elif n["score"] >= 35:
                cells += f'<td style="background:{COL[n["label"]]}"><a href="{e(tour_links(p)[0][2])}" rel="sponsored noopener" target="_blank">{n["label"]}<small>Book →</small></a></td>'
            else:
                cells += f'<td style="background:{COL[n["label"]]}">{n["label"]}</td>'
        rows += f'<tr><td class="n"><a href="{up}{p["slug"]}/" style="color:inherit">{e(p["name"])}</a></td>{cells}</tr>'
    return f'<div class="scroll"><table class="grid">{head}{rows}</table></div>'


def hour_grid(n):
    hs = n["hours"]
    return ('<div class="hg" style="grid-template-columns:5.5em repeat(' + str(len(hs)) + ',minmax(0,1fr))"><span></span>' + "".join(f"<span>{h['t'][:2]}</span>" for h in hs)
            + "<span>Cloud</span>" + "".join(f'<i title="{h["cloud"]}% cloud" style="background:rgba(160,180,205,{h["cloud"] / 100:.2f})"></i>' for h in hs)
            + "<span>Chance</span>" + "".join(f'<i title="Kp {h["kp"]:g}" style="background:{COL[lab(h["score"])]};opacity:{.35 + h["score"] / 150:.2f}"></i>' for h in hs) + "</div>")


def kp_chart(fc):
    s = fc.get("kp_series", [])
    if not s:
        return ""
    bars = "".join(f'<div title="{e(t)}: Kp {k:g}" style="height:{k / 9 * 100 + 8:.0f}%;background:{"var(--a)" if k >= 4 else "#5cf2a688" if k >= 2 else "var(--low)"}"></div>' for t, k in s)
    return f'<div class="kpc">{bars}</div><div class="kpl"><span>{e(s[0][0])}:00</span><span>{e(s[-1][0])}:00</span></div>'


def months_html(lat=69.6, lon=19):
    return '<div class="mon">' + "".join(f'<div class="{SEASON[i]}" title="{dark_hours(lat, lon, i + 1):.0f} dark hours">{m[:3]}</div>' for i, m in enumerate(MONTHS)) + "</div>"


def map_svg(rows, up):
    def xy(la, lo): return round((lo - 12.5) * 52, 1), round((71.4 - la) * 150, 1)
    land = "L".join(f"{x} {y}" for x, y in (xy(a, b) for a, b in COAST))
    pts = ""
    for i, (p, n) in enumerate(rows):
        x, y = xy(p["lat"], p["lon"])
        s = n["score"]
        pts += (f'<a href="{up}{p["slug"]}/"><g class="pt"><circle class="gl" cx="{x}" cy="{y}" r="{20 + s * .9:.0f}" fill="url(#rg)" opacity="{.25 + s / 130:.2f}" style="animation-delay:{i * .5}s"/>'
                f'<circle cx="{x}" cy="{y}" r="7" fill="{COL[n["label"]]}"/><text x="{x + 12}" y="{y - 10}">{e(p["name"])}</text></g></a>')
    return (f'<svg id="mp" viewBox="0 0 980 680" role="img" aria-label="Map of Northern Norway showing tonight\'s aurora chances">'
            '<defs><radialGradient id="rg"><stop offset="0" stop-color="#5cf2a6" stop-opacity=".9"/><stop offset=".5" stop-color="#5cf2a6" stop-opacity=".35"/><stop offset="1" stop-color="#8a7cff" stop-opacity="0"/></radialGradient></defs>'
            f'<path class="land" d="M{land}Z"/>{pts}</svg>')


def hero(fc, p, n, h1, crumb, cta_href):
    stats = (f'<div class="stats"><div><strong style="color:{COL[n["label"]]}">{n["label"]}</strong>chance</div>'
             f'<div><strong>Kp {n["kp"]:g}</strong>{kp_btn(n["kp"], "what is this?")}</div>'
             f'<div><strong>{n["cloud"]}%</strong>cloud tonight</div><div><strong>{n["best_time"]}</strong>best hour</div></div>') if n else ""
    return (f'<div class="hero">{HERO}<div class="w t"><p class="k">{crumb}Updated {e(fc["updated"])} Norwegian time</p><h1>{e(h1)}</h1>{stats}'
            f'<a class="btn" href="{e(cta_href)}" rel="sponsored noopener" target="_blank">Book an aurora tour in {e(p["name"])}</a></div></div>')


def home(fc):
    p, n = best(fc, 0)
    h1 = f"Tonight's best bet: {p['name']}" if n and n["score"] >= 35 else "A quiet night, but keep an eye on the sky"
    links = "".join(f'<a href="{x["slug"]}/">{e(x["name"])}</a>' for x in PLACES)
    body = (hero(fc, p, n, h1, "", tour_links(p)[0][2])
            + f'<section><div class="w"><h2>Book where the lights will be</h2><p class="k">Tours fill up on good nights. These are the best bets right now.</p>{book_cards(fc)}</div></section>'
            + f'<section class="alt"><div class="w"><h2>Tonight in plain words</h2><div class="take"><p style="margin:0">{summary(fc)}</p></div></div></section>'
            + f'<section id="grid"><div class="w"><h2>Where and when: next three nights</h2><p class="k">Each square is one place on one night. Tap a green or yellow square to see tours.</p>{grid(fc, "")}<div class="links">{links}</div></div></section>'
            + (f'<section class="alt"><div class="w"><h2>{e(p["name"])} tonight, hour by hour</h2><p class="k">Top row: cloud cover (dark means clear). Bottom row: aurora chance.</p>{hour_grid(n)}</div></section>' if n else "")
            + f'<section id="map"><div class="w"><h2>Explore the map</h2><p class="k">The brighter the glow, the better your chances tonight. Tap a place for details.</p>{map_svg(ranked(fc, 0), "")}</div></section>'
            + f'<section class="alt"><div class="w"><h2>Aurora activity, next 3 days</h2><p class="k">Kp forecast in 3-hour blocks. Up here, 2 and above is often enough.</p>{kp_chart(fc)}</div></section>'
            + f'<section id="tours"><div class="w"><h2>Aurora tours worth booking</h2><p class="k">Guides drive to wherever the sky is clear, which is the surest way to see the lights.</p><div class="cards">{tour_cards(p)}</div></div></section>'
            + f'<section class="alt"><div class="w"><h2>When to come</h2>{months_html()}<p class="note">Bright green: dark nights and good season. Pale: possible but short nights. Grey: too light. <a href="tromso/january/">Month-by-month guides</a></p></div></section>'
            + f'<section id="guide"><div class="w prose"><h2>Questions visitors ask</h2>{faq_html(FAQ)}</div></section>')
    page("", f"Northern lights tonight in Norway: where to go | {NAME}", "Where to see the northern lights tonight in Northern Norway. Tromsø, Alta, Lofoten and more ranked by aurora activity and cloud cover, updated every hour, with tours to book.", body, 0, fc)


def place_page(p, fc):
    ns = fc["places"][p["slug"]]
    n = ns[0]
    nights = "".join(f'<div class="c"><p class="k">{day_name(iso, i)}</p><div class="big" style="color:{COL[x["label"]]}">{x["label"]}</div><p class="k">{x["sky"]}, Kp up to {x["kp"]:g}</p><a href="{e(tour_links(p)[0][2])}" rel="sponsored noopener" target="_blank">Tours that night</a></div>' for i, (iso, x) in enumerate(zip(fc["nights"], ns)) if x)
    mlinks = "".join(f'<a href="{m.lower()}/">{m}</a>' for i, m in enumerate(MONTHS) if SEASON[i])
    faq = [(f"Can I see the northern lights in {p['name']} tonight?", f"Tonight's chance in {p['name']} is {n['label'].lower() if n else 'unknown'}. It combines aurora activity with the cloud forecast for the dark hours and updates every hour."),
           (f"What is the best time to see the aurora in {p['name']}?", "Between about 21:00 and 01:00 on dark, clear nights from late September to late March."),
           (f"Do I need a tour in {p['name']}?", "Not always, but guides drive to clear skies, which often decides whether you see anything on a cloudy night.")]
    body = ((hero(fc, p, n, f"Northern lights in {p['name']} tonight", '<a href="../">All places</a> · ', tour_links(p)[0][2]) if n else f'<section><div class="w"><h1>Northern lights in {e(p["name"])}</h1></div></section>')
            + (f'<section><div class="w"><h2>Hour by hour tonight</h2><p class="k">Top row: cloud cover (dark means clear). Bottom row: aurora chance.</p>{hour_grid(n)}</div></section>' if n and n["hours"] else "")
            + f'<section class="alt"><div class="w"><h2>Next nights in {e(p["name"])}</h2><div class="cards">{nights}</div></div></section>'
            + f'<section id="tours"><div class="w"><h2>Book an aurora tour in {e(p["name"])}</h2><div class="cards">{tour_cards(p)}</div><p class="note">We may earn a commission from bookings.</p></div></section>'
            + f'<section class="alt"><div class="w prose"><h2>About aurora watching in {e(p["name"])}</h2><p>{e(p["intro"])}</p><h2>{e(p["name"])} month by month</h2><div class="links">{mlinks}</div></div></section>'
            + f'<section><div class="w prose"><h2>Questions about {e(p["name"])}</h2>{faq_html(faq)}</div></section>')
    page(f"{p['slug']}/", f"Northern lights in {p['name']} tonight: aurora forecast and tours", f"Will you see the northern lights in {p['name']} tonight? Hour-by-hour aurora chances from activity and cloud cover, updated every hour, plus tours to book.", body, 1, fc)


def month_page(p, i, fc):
    m = MONTHS[i]
    dh = dark_hours(p["lat"], p["lon"], i + 1)
    if SEASON[i] == "y":
        verdict = f"{m} is a good month for the northern lights in {p['name']}. You get about {dh:.0f} hours of proper darkness each night, so the aurora has plenty of time to show."
    elif SEASON[i] == "m":
        verdict = f"{m} is the edge of the season in {p['name']}. With roughly {dh:.0f} dark hours a night the window is short, but late evenings can still give a show."
    else:
        verdict = f"{m} is too light for the northern lights in {p['name']}. The sky barely gets dark ({dh:.0f} dark hours), so plan your trip between late September and late March instead."
    extra = {0: "January has long, cold nights and often stable winter weather.", 1: "February brings returning daylight for sightseeing and still long, dark nights.", 2: "March offers more daylight, snow-covered landscapes and strong activity around the equinox.",
             8: "September has autumn colours and mild nights, and activity is often high around the equinox.", 9: "October nights get long quickly, and the weather is often changeable.", 10: "November is dark and quiet, with fewer tourists.", 11: "December has polar night in much of the north and festive towns, but also short daylight for other activities."}.get(i, "")
    others = "".join(f'<a href="../{MONTHS[j].lower()}/">{MONTHS[j]}</a>' for j in range(12) if j != i and SEASON[j])
    body = (f'<section><div class="w prose"><p class="crumb"><a href="../../">Home</a> · <a href="../">{e(p["name"])}</a></p><h1>Northern lights in {e(p["name"])} in {m}</h1>'
            f'<div class="stats"><div><strong>{dh:.0f} h</strong>darkness per night</div><div><strong style="color:{COL["High" if SEASON[i] == "y" else "Medium" if SEASON[i] else "Low"]}">{"Good" if SEASON[i] == "y" else "Short" if SEASON[i] else "Too light"}</strong>season</div></div>'
            f'<p>{e(verdict)} {e(extra)}</p><p>{e(p["intro"])}</p>'
            f'<p>Weather decides most nights. Plan three or four nights if you can, and check <a href="../">the live forecast for {e(p["name"])}</a> each afternoon.</p></div></section>'
            + f'<section id="tours" class="alt"><div class="w"><h2>Aurora tours in {e(p["name"])}</h2><div class="cards">{tour_cards(p)}</div><p class="note">We may earn a commission from bookings.</p></div></section>'
            + f'<section><div class="w prose"><h2>Other months in {e(p["name"])}</h2><div class="links">{others}</div></div></section>')
    page(f"{p['slug']}/{m.lower()}/", f"Northern lights in {p['name']} in {m}: darkness, chances and tours", f"Can you see the northern lights in {p['name']} in {m}? Dark hours per night, what to expect and aurora tours to book.", body, 2, fc)


def compare_page(a, b, fc):
    A, B = BY[a], BY[b]
    rows = "".join(f'<tr><td>{m}</td><td>{dark_hours(A["lat"], A["lon"], i + 1):.0f} h</td><td>{dark_hours(B["lat"], B["lon"], i + 1):.0f} h</td></tr>' for i, m in enumerate(MONTHS) if SEASON[i] == "y")
    na, nb = fc["places"][a][0], fc["places"][b][0]
    tonight = ""
    if na and nb:
        w = A if na["score"] >= nb["score"] else B
        tonight = f'<div class="take"><p style="margin:0">Tonight: <b>{e(A["name"])}</b> {na["label"].lower()} chance ({na["sky"].lower()}), <b>{e(B["name"])}</b> {nb["label"].lower()} chance ({nb["sky"].lower()}). Right now <b>{e(w["name"])}</b> is the better bet.</p></div>'
    body = (f'<section><div class="w prose"><p class="crumb"><a href="../../">Home</a> · <a href="../">Compare</a></p><h1>{e(A["name"])} or {e(B["name"])} for the northern lights?</h1>{tonight}'
            f'<h2>{e(A["name"])}</h2><p>{e(A["intro"])}</p><h2>{e(B["name"])}</h2><p>{e(B["intro"])}</p>'
            f'<h2>Darkness per night</h2><div class="scroll"><table class="grid"><tr><th>Month</th><th>{e(A["name"])}</th><th>{e(B["name"])}</th></tr>{rows}</table></div>'
            f'<h2>Our take</h2><p>Both lie under the aurora oval, so activity is rarely the problem. The weather is. Pick the place that fits the rest of your trip, stay several nights, and use a guided chase on cloudy evenings. Check <a href="../../#grid">the three-night grid</a> before you book.</p></div></section>'
            + f'<section class="alt"><div class="w"><h2>Tours in {e(A["name"])}</h2><div class="cards">{tour_cards(A)}</div><h2 style="margin-top:28px">Tours in {e(B["name"])}</h2><div class="cards">{tour_cards(B)}</div><p class="note">We may earn a commission from bookings.</p></div></section>')
    page(f"compare/{a}-vs-{b}/", f"{A['name']} or {B['name']} for the northern lights?", f"{A['name']} vs {B['name']} for seeing the aurora: darkness, weather, tonight's chances and tours.", body, 2, fc)


def compare_index(fc):
    links = "".join(f'<a href="{a}-vs-{b}/">{BY[a]["name"]} or {BY[b]["name"]}</a>' for a, b in COMPARE)
    page("compare/", "Compare northern lights destinations in Norway", "Which place in Northern Norway is best for the northern lights? Side-by-side comparisons.", f'<section><div class="w prose"><h1>Compare aurora destinations</h1><div class="links">{links}</div></div></section>', 1, fc)


def guide_pages(fc):
    cards = "".join(f'<div class="c"><h3><a href="{g["slug"]}/" style="color:inherit">{e(g["title"])}</a></h3><p>{e(g["desc"])}</p></div>' for g in GUIDES)
    cmp = "".join(f'<a href="../compare/{a}-vs-{b}/">{BY[a]["name"]} or {BY[b]["name"]}</a>' for a, b in COMPARE)
    page("guide/", "Northern lights guide for Northern Norway", "Practical guides for seeing the northern lights in Norway.", f'<section><div class="w"><h1>Northern lights guide</h1><div class="cards">{cards}</div><h2 style="margin-top:28px">Compare destinations</h2><div class="links">{cmp}</div></div></section>', 1, fc)
    for g in GUIDES:
        page(f"guide/{g['slug']}/", g["title"], g["desc"], f'<section><div class="w prose"><p class="crumb"><a href="../">Guide</a></p><h1>{e(g["title"])}</h1>{g["html"]}</div></section>', 2, fc)


def about(fc):
    body = """<section><div class="w prose"><h1>About this site</h1>
<p>Aurora Tonight Norway combines the aurora forecast from NOAA's Space Weather Prediction Center with cloud forecasts from MET Norway, and updates automatically. The chance shown is our own estimate for the dark hours of the night. Nature does not always follow forecasts.</p>
<h2>Affiliate links</h2><p>Some links to tours and hotels are affiliate links. If you book through them, we may earn a small commission at no extra cost to you. It does not affect which places or chances we show.</p>
<h2>Privacy</h2><p>This site sets no cookies and collects no personal data.</p>
<h2>Data</h2><p>Weather data from MET Norway, licensed under CC BY 4.0. Space weather data from NOAA SWPC (public domain).</p></div></section>"""
    page("about/", "About Aurora Tonight Norway", "About the data, affiliate links and privacy.", body, 1, fc)


def main():
    fc = build_forecast()
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copy(os.path.join(ROOT, "static", "style.css"), OUT)
    for f in os.listdir(os.path.join(ROOT, "static")):
        if f.startswith("google") and f.endswith(".html"):
            shutil.copy(os.path.join(ROOT, "static", f), OUT)
    urls = [""]
    home(fc)
    for p in PLACES:
        place_page(p, fc)
        urls.append(p["slug"] + "/")
        for i in range(12):
            month_page(p, i, fc)
            urls.append(f"{p['slug']}/{MONTHS[i].lower()}/")
    compare_index(fc)
    urls.append("compare/")
    for a, b in COMPARE:
        compare_page(a, b, fc)
        urls.append(f"compare/{a}-vs-{b}/")
    guide_pages(fc)
    urls += ["guide/"] + [f"guide/{g['slug']}/" for g in GUIDES] + ["about/"]
    about(fc)
    with open(os.path.join(OUT, "forecast.json"), "w") as f:
        json.dump(fc, f)
    if SITE:
        with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}/{u}</loc></url>" for u in urls) + "</urlset>")
        with open(os.path.join(OUT, "robots.txt"), "w") as f:
            f.write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
        with open(os.path.join(OUT, "CNAME"), "w") as f:
            f.write(SITE.split("://")[1] + "\n")
    print("Built", fc["updated"], len(urls), "pages")


if __name__ == "__main__":
    main()
