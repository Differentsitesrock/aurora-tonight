"""Build the static site into dist/. Run: python scripts/build.py"""
import json, math, os, shutil, sys
from datetime import date, datetime, timezone
from html import escape as e

sys.path.insert(0, os.path.dirname(__file__))
from places import PLACES, NORWAY, ABROAD, AFFILIATE, tour_links
from climate import STAY, DAYS, midnight_sun, polar_night, kp_needed, dark_hours, YEARS
from tours import fetch_tours, live_tours, FIXTURES, LIVE
from box import write_boxes
from forecast import build_forecast
from guides import GUIDES
import lofoten

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist")
SITE = os.environ.get("SITE_URL", "").rstrip("/")
NAME = "Aurora Tonight Norway"
HERO = open(os.path.join(ROOT, "static", "hero.svg.html")).read()
COL = {"High": "var(--a)", "Medium": "var(--mid)", "Low": "var(--low)"}
BY = {p["slug"]: p for p in PLACES}
TOURS = {}
GYG_JS = f'<script async defer src="https://widget.getyourguide.com/dist/pa.umd.production.min.js" data-gyg-partner-id="{AFFILIATE["getyourguide"]}"></script>'
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
SEASON = ["y", "y", "y", "m", "", "", "", "m", "y", "y", "y", "y"]
GAP = "at least two hours in a row with gaps in the clouds between 18:00 and 02:00"
CREDIT = 'Cloud data: NASA POWER, from satellites.'
KP = ["Quiet. A faint glow on the northern horizon is possible.", "Weak. Pale arcs on a dark, clear night.",
      "Fair. Often visible from Tromsø and Alta.", "Good. Clear arcs overhead, some movement.",
      "Strong. Bright, moving curtains are likely.", "Storm (G1). Colours and fast motion, visible across Norway.",
      "Strong storm. Rare. Seen far south in Europe.", "Severe storm. A few times per decade.", "Extreme.",
      "Extreme. Seen from southern Europe."]
COAST = [[67, 13.8], [67.3, 14.3], [67.9, 15], [68.1, 13], [68.4, 14.6], [68.5, 15.8], [69, 16], [69.3, 16.9], [69.6, 17.6],
         [69.8, 18.5], [70, 19.5], [70.2, 20.5], [70, 21.5], [70.3, 22.5], [70.6, 23.5], [71, 24.5], [71.1, 25.8], [70.9, 27],
         [71.1, 28], [70.7, 29.5], [70.3, 31], [69.8, 30.8], [69.4, 28.9], [69.9, 27.4], [69.5, 25.8], [68.6, 24.9], [69, 23],
         [69.3, 21], [69.06, 20.55], [68.4, 18.1], [68, 17.9], [67.5, 16.3], [67, 15.8]]
COMPARE = [("tromso", "rovaniemi"), ("tromso", "abisko"), ("tromso", "reykjavik"), ("abisko", "rovaniemi"), ("tromso", "alta"), ("tromso", "lofoten"), ("alta", "kirkenes"), ("lofoten", "senja"), ("tromso", "lyngen")]
FAQ = [("Can I see the northern lights tonight?", "It depends on three things: aurora activity, darkness and clear skies. The grid on this page combines all three for every place and is updated several times a day."),
       ("Do I need a tour to see the northern lights?", "No, but it helps. Guides drive to wherever the sky is clear, often 1 to 3 hours away, which makes the difference on cloudy nights."),
       ("What Kp do I need in Northern Norway?", "Very little. Tromsø, Alta and the rest of Northern Norway sit under the aurora oval, so Kp 1 to 3 is often enough when the sky is clear and dark."),
       ("When is the northern lights season in Norway?", "From about late September to late March. From late April to mid August the nights are too light.")]

TOURS_JS = """<script>(()=>{const b=document.querySelectorAll('.tcs[data-place]');if(!b.length)return;fetch('/tours.json').then(r=>r.json()).then(d=>b.forEach(el=>{const L=(d[el.dataset.place]||[]).slice(0,+el.dataset.n);L.forEach(()=>el.lastElementChild&&el.lastElementChild.remove());L.reverse().forEach(t=>{const a=document.createElement('a');a.className='tc';a.href=t.url;a.rel='sponsored noopener';a.target='_blank';const i=document.createElement('img');i.src=t.img;i.alt='';i.loading='lazy';i.width=480;i.height=320;const w=document.createElement('div');const h=document.createElement('h3');h.textContent=t.title;const m=document.createElement('p');m.className='k';m.textContent=[t.rating?'\\u2605 '+t.rating.toFixed(1)+' ('+t.reviews.toLocaleString('en')+')':'',t.duration].filter(Boolean).join(' \\u00b7 ');w.append(h,m);if(t.price){const p=document.createElement('p');p.className='pr';p.textContent='from '+(t.currency==='EUR'?'\\u20ac':t.currency+' ')+Math.round(t.price);w.append(p)}const s=document.createElement('span');s.className='btn';s.textContent='See dates and prices';w.append(s);a.append(i,w);el.prepend(a)})})).catch(()=>{})})()</script>"""


# Cookiefri teller (GoatCounter), samme konto som alle prosjektene. Teller også klikk ut til partnere.
GC = '<script>window.goatcounter={path:function(p){return location.host+p}};addEventListener(\'click\',function(e){var a=e.target.closest&&e.target.closest(\'a[href^="http"]\');if(a&&a.host!==location.host&&window.goatcounter.count)window.goatcounter.count({path:\'ut:\'+location.host+\'/\'+a.host.replace(/^www\\./,\'\'),title:location.pathname,event:true})},true)</script><script data-goatcounter="https://differentsitesrock.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'


def lab(s): return "High" if s >= 60 else "Medium" if s >= 35 else "Low"
def day_name(iso, i): return ["Tonight", "Tomorrow"][i] if i < 2 else date.fromisoformat(iso).strftime("%A")
def kp_btn(kp, text=None): return f'<button class="kp" data-k="{kp}">{text or f"Kp {kp:g}"}</button>'


def ranked(fc, i):
    rows = [(p, fc["places"][p["slug"]][i]) for p in NORWAY if fc["places"][p["slug"]][i]]
    return sorted(rows, key=lambda r: -r[1]["score"])


def best(fc, i):
    r = ranked(fc, i)
    return r[0] if r else (PLACES[0], None)


def faq_html(items):
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}
    return ("".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in items)
            + f'<script type="application/ld+json">{json.dumps(ld)}</script>')


def breadcrumbs(path):
    """Breadcrumb data for Google: Home > Tromsø > March."""
    parts, items = path.strip("/").split("/"), [{"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"}]
    names = {**{p["slug"]: p["name"] for p in PLACES}, **{f"{a}-vs-{b}": f"{BY[a]['name']} or {BY[b]['name']}" for a, b in COMPARE}, **{g["slug"]: g["title"] for g in GUIDES}, **lofoten.NAMES}
    for i, x in enumerate(parts):
        items.append({"@type": "ListItem", "position": i + 2, "name": names.get(x, x.capitalize()), "item": f"{SITE}/{'/'.join(parts[:i + 1])}/"})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


def page(path, title, desc, body, depth, fc, place=None, summer=False):
    up = "../" * depth
    canon = f'<link rel="canonical" href="{SITE}/{path}">' if SITE else ""
    seo = ""
    if SITE:
        ld = breadcrumbs(path) if path else {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": f"{SITE}/", "description": desc}
        seo = (f'<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}"><meta property="og:url" content="{SITE}/{path}"><meta property="og:image" content="{SITE}/og.png">'
               f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">'
               f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')
    bp, bn = best(fc, 0)
    say, link = f'<b>Best tonight: {e(bp["name"])}</b> · {bn["label"] if bn else "Low"} chance', tour_links(bp)[0][2]
    if place:  # on a place's own pages the bar is about that place
        pn = fc["places"][place["slug"]][0]
        say = f'<b>{e(place["name"])} tonight</b> · {pn["label"]} chance' if pn and not summer else f'<b>{e(place["name"])}</b> · tours and trips'
        link = gyg_url("summer tours " + place["name"]) if summer else tour_links(place)[0][2]
    bar = (f'<div class="bar2"><div class="w"><span>{say}</span>'
           f'<a class="btn" href="{e(link)}" rel="sponsored noopener" target="_blank">Book a tour</a></div></div>')
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">{canon}
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">{seo}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}style.css?v={CSSV}">{GC}</head><body>
<div class="w"><nav><b><a href="{up}" style="color:inherit;text-decoration:none">{NAME}</a></b><a href="{up}#grid">Where &amp; when</a><a href="{up}#map">Map</a><a href="{up}#tours">Tours</a><a href="{up}guide/">Guide</a><a href="{up}lofoten/summer/">Summer</a></nav></div>
{body}
{bar}
<dialog id="kpd"><button class="x" id="kpx">Close</button><h2>The Kp scale</h2><p class="k">How strong the northern lights are, from 0 to 9. In Northern Norway you are right under the aurora, so even low numbers can give a show.</p><div class="sc">{''.join(f'<b data-k="{k}" style="background:{COL[lab(80 if k >= 4 else 50 if k >= 2 else 10)]}">{k}</b><span>{t}</span>' for k, t in enumerate(KP))}</div><p class="note">Clear skies and darkness matter as much as Kp.</p></dialog>
<footer><div class="w"><p style="margin:0 0 10px">We give recommendations and do not sell tours or hotel rooms. Prices, times and availability can change, so always check with the provider before you book. Your booking is an agreement between you and the provider.</p>Aurora data: <a href="https://www.swpc.noaa.gov/">NOAA SWPC</a>. Weather data: <a href="https://api.met.no/">MET Norway</a> (CC BY 4.0). Forecasts are estimates, not guarantees. <a href="{up}about/">About, affiliate links and privacy</a>. <a href="{up}about/#copyright">Copyright complaints</a></div></footer>
<script>{{const d=document.getElementById('kpd');document.querySelectorAll('.kp').forEach(b=>b.onclick=()=>{{const k=Math.round(+b.dataset.k);d.querySelectorAll('.sc b').forEach(x=>x.classList.toggle('on',+x.dataset.k===k));d.showModal()}});document.getElementById('kpx').onclick=()=>d.close();const s=document.getElementById('sky');if(s&&matchMedia('(prefers-reduced-motion: reduce)').matches)s.pauseAnimations()}}</script>
{GYG_JS if 'data-gyg-widget' in body else ''}{TOURS_JS if 'data-place=' in body else ''}
</body></html>"""
    full = os.path.join(OUT, path)
    os.makedirs(full, exist_ok=True)
    with open(os.path.join(full, "index.html"), "w") as f:
        f.write(html)


TOUR_TYPES = [("Northern lights chase", "A guide drives you to clear skies, often 1 to 3 hours away. Warm clothes, hot drinks and photos are usually included.", "northern lights chase"),
              ("Aurora photo tour", "Small groups with a photographer who sets up your camera or phone and takes portraits of you under the lights.", "northern lights photography tour"),
              ("Aurora camp and dinner", "Wait for the lights by a campfire or in a Sami lavvu, with a warm meal. Good for families and cold nights.", "northern lights camp dinner")]


TOUR_LOCAL = {"reykjavik": TOUR_TYPES[:2] + [("Northern lights by boat", "Leave the city lights behind from the old harbour. Warm overalls are usually lent out on board.", "northern lights boat cruise")]}
SUMMER_TYPES = [("Midnight sun trip", "An evening on the water or up on a viewpoint, while the sun stays above the horizon.", "midnight sun tour"),
                ("Fjord and wildlife boat trip", "Sea eagles, seals and steep mountains, in a small boat or on a larger ship.", "fjord wildlife boat tour"),
                ("Guided hike or kayak trip", "It is light all night, so you can start late and take your time.", "summer hiking kayaking tour")]
SUMMER_LOCAL = {
    "abisko": [("Midnight sun hike", "Walk in the mountains around lake Torneträsk while it is light all night.", "midnight sun hike"),
               ("Abisko National Park with a guide", "Birch forest, a deep river canyon and the start of the Kungsleden trail.", "national park tour"),
               ("Kiruna day trip", "The mining town that is being moved, and Sami culture nearby.", "kiruna summer tour")],
    "rovaniemi": [("Midnight sun river trip", "A late evening on the river, by boat or canoe.", "midnight sun river cruise"),
                  ("Arctic forest hike", "Short walks over hills and bogs with a guide who knows the plants and animals.", "summer hiking nature"),
                  ("Husky and reindeer farms", "Meet the animals without the snow. Good with children.", "summer husky reindeer farm")],
    "reykjavik": [("Whale watching", "Boats leave from the old harbour, a short walk from the centre.", "whale watching"),
                  ("Golden Circle", "Geysers, the Gullfoss waterfall and Thingvellir in one day.", "golden circle day trip"),
                  ("South coast waterfalls and beaches", "A long day in summer light that never quite ends.", "south coast day trip")]}


def summer_cards(p, n=5):
    """Tours for the light months. Viator cards are filled from /tours.json ("<place>-summer"), as in tour_cards."""
    out = f'<div class="tcs" data-place="{p["slug"]}-summer" data-n="{n}">' + "".join(
            f'<a class="tc tt sun" href="{e(gyg_url(q + " " + p["name"]))}" rel="sponsored noopener" target="_blank"><i></i><div><h3>{e(t)}</h3><p class="k">{e(d)}</p><span class="btn">See tours and prices</span></div></a>'
            for t, d, q in SUMMER_LOCAL.get(p["slug"], SUMMER_TYPES)) + "</div>"
    return (out + f'<p class="more"><a href="{e(gyg_url("summer tours " + p["name"]))}" rel="sponsored noopener" target="_blank">All summer tours on GetYourGuide</a></p>'
            '<p class="note">We may earn a commission from bookings, at no extra cost to you.</p>')


def tour_cards(p, n=5, widget=None):
    """3 tours. Viator cards are filled in the browser from /tours.json (Viator content must not be indexed).
    Until there is Viator data, show 3 dark tour-type cards that link to GetYourGuide."""
    out = f'<div class="tcs" data-place="{p["slug"]}" data-n="{n}">' + "".join(
            f'<a class="tc tt" href="{e(gyg_url(q + " " + p["name"]))}" rel="sponsored noopener" target="_blank"><i></i><div><h3>{e(t)} in {e(p["name"])}</h3><p class="k">{e(d)}</p><span class="btn">See tours and prices</span></div></a>'
            for t, d, q in TOUR_LOCAL.get(p["slug"], TOUR_TYPES)) + "</div>"
    more = " · ".join(f'<a href="{e(u)}" rel="{"noopener" if src == "Booking.com" and not AFFILIATE["booking"] else "sponsored noopener"}" target="_blank">{e(t if src == "Booking.com" else "All tours on " + src)}</a>' for src, t, u in tour_links(p))
    return out + f'<p class="more">{more}</p><p class="note">We may earn a commission from bookings, at no extra cost to you.</p>'


def gyg_url(q):
    return "https://www.getyourguide.com/s/?q=" + q.replace(" ", "+") + (f"&partner_id={AFFILIATE['getyourguide']}" if AFFILIATE["getyourguide"] else "")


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


def months_html(lat=69.6, lon=19):
    return '<div class="mon">' + "".join(f'<div class="{SEASON[i]}" title="{dark_hours(lat, lon, i + 1):.0f} dark hours">{m[:3]}</div>' for i, m in enumerate(MONTHS)) + "</div>"


import hashlib
CSSV = hashlib.md5(open(os.path.join(ROOT, "static", "style.css"), "rb").read()).hexdigest()[:8]
MAP = json.load(open(os.path.join(ROOT, "static", "map.json")))


def map_svg(rows, up):
    def xy(la, lo): return round((lo - 12.5) * 52, 1), round((71.4 - la) * 150, 1)
    grat = "".join(f'<path d="M{xy(la, 12)[0]} {xy(la, 12)[1]}H980"/>' for la in (67, 68, 69, 70, 71)) + "".join(f'<path d="M{xy(70, lo)[0]} 0V680"/>' for lo in range(15, 32, 5))
    pts = ""
    for i, (p, n) in enumerate(rows):
        x, y = xy(p["lat"], p["lon"])
        s, c = n["score"], COL[n["label"]]
        lx = x - 14 if p["slug"] in ("kirkenes", "tromso") else x + 14
        anchor = "end" if p["slug"] in ("kirkenes", "tromso") else "start"
        pts += (f'<a href="{up}{p["slug"]}/"><g class="pt"><circle class="gl" cx="{x}" cy="{y}" r="{26 + s * 1.1:.0f}" fill="url(#rg)" opacity="{.3 + s / 120:.2f}" style="animation-delay:{i * .5}s"/>'
                f'<circle cx="{x}" cy="{y}" r="8" fill="{c}" stroke="#050b15" stroke-width="3"/>'
                f'<text x="{lx}" y="{y - 6}" text-anchor="{anchor}">{e(p["name"])}</text><text class="s" x="{lx}" y="{y + 14}" text-anchor="{anchor}" style="fill:{c}">{n["label"]} · {n["cloud"]}% cloud</text></g></a>')
    return (f'<svg id="mp" viewBox="0 0 980 680" role="img" aria-label="Map of Northern Norway showing tonight\'s aurora chances">'
            '<defs><radialGradient id="rg"><stop offset="0" stop-color="#5cf2a6" stop-opacity=".9"/><stop offset=".5" stop-color="#5cf2a6" stop-opacity=".3"/><stop offset="1" stop-color="#8a7cff" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#071226"/><stop offset="1" stop-color="#0b1a30"/></linearGradient>'
            '<linearGradient id="lnd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d3150"/><stop offset="1" stop-color="#15253d"/></linearGradient>'
            '<filter id="blur" filterUnits="userSpaceOnUse" x="-300" y="-300" width="1600" height="900"><feGaussianBlur stdDeviation="28"/></filter></defs>'
            '<rect width="980" height="680" fill="url(#sea)"/>'
            '<path class="oval" d="M-40 170 Q 300 40 560 90 T 1020 60" fill="none" stroke="#5cf2a6" stroke-width="90" opacity=".16" filter="url(#blur)"/>'
            f'<g class="grat">{grat}</g>'
            f'<path class="oth" d="{MAP["other"]}"/><path class="land" d="{MAP["nor"]}"/>'
            '<text class="lbl" x="560" y="640">SWEDEN</text><text class="lbl" x="850" y="560">FINLAND</text><text class="lbl" x="905" y="300">RUSSIA</text><text class="lbl sea" x="250" y="60">NORWEGIAN SEA</text><text class="lbl sea" x="700" y="40">BARENTS SEA</text>'
            f'{pts}</svg>')


def hero(fc, p, n, h1, crumb, cta_href, up_grid=""):
    stats = (f'<div class="stats"><div><strong style="color:{COL[n["label"]]}">{n["label"]}</strong>chance</div>'
             f'<div><strong>Kp {n["kp"]:g}</strong>{kp_btn(n["kp"], "what is this?")}</div>'
             f'<div><strong>{n["cloud"]}%</strong>cloud tonight</div><div><strong>{n["best_time"]}</strong>best hour{", local time" if "country" in p else ""}</div></div>') if n else ""
    return (f'<div class="hero">{HERO}<div class="w t"><p class="k">{crumb}Updated {e(fc["updated"])} Norwegian time</p><h1>{e(h1)}</h1>{stats}'
            f'<div class="ctas"><a class="btn" href="#tours">See aurora tours in {e(p["name"])}</a><a class="btn s" href="{up_grid}#grid">{"Compare with Northern Norway tonight" if "country" in p else "Where is the best chance the next nights?"}</a></div></div></div>')


def abroad_strip(fc):
    """Tonight in the places outside Norway, under the Norwegian grid."""
    cells = ""
    for p in ABROAD:
        n = fc["places"][p["slug"]][0]
        cells += f'<a href="{p["slug"]}/">{e(p["name"])}, {p["country"]}{": " + n["label"].lower() + " chance" if n else ""}</a>'
    return f'<h3 style="margin:24px 0 8px">Tonight outside Norway</h3><div class="links">{cells}</div>'


def home(fc):
    p, n = best(fc, 0)
    h1 = f"Tonight's best bet: {p['name']}" if n and n["score"] >= 35 else "A quiet night, but keep an eye on the sky"
    links = "".join(f'<a href="{x["slug"]}/">{e(x["name"])}</a>' for x in PLACES)
    others = "".join(f'<a href="{x["slug"]}/#tours">Tours in {e(x["name"])}</a>' for x, _ in ranked(fc, 0) if x is not p)
    body = (hero(fc, p, n, h1, "", "")
            + f'<section id="tours"><div class="w"><h2>Aurora tours from {e(p["name"])}</h2><p class="k">Guides drive to wherever the sky is clear. On a cloudy night that is what decides whether you see the lights.</p>{tour_cards(p)}<div class="links">{others}</div></div></section>'
            + f'<section id="grid" class="alt"><div class="w"><h2>Where and when: next three nights</h2><p style="max-width:70ch">{summary(fc)}</p>{grid(fc, "")}{abroad_strip(fc)}</div></section>'
            + f'<section id="map"><div class="w"><h2>Explore the map</h2><p class="k">The brighter the glow, the better your chances tonight. Tap a place for details.</p>{map_svg(ranked(fc, 0) or ranked(fc, 1), "")}</div></section>'
            + f'<section class="alt"><div class="w"><h2>When to come</h2>{months_html()}<p class="note">Bright green: dark nights and good season. Pale: possible but short nights. Grey: too light. <a href="guide/best-time/">Best time to go, month by month</a></p><h2 style="margin-top:28px">Coming between May and August?</h2><p class="k">Too light for northern lights, but the midnight sun is out. Start with Lofoten.</p>{lofoten.links("", "lofoten/")}</div></section>'
            + f'<section id="guide"><div class="w prose"><h2>Questions visitors ask</h2>{faq_html(FAQ)}</div></section>')
    page("", "Northern lights tonight in Norway: where to see them", "Where to see the northern lights tonight in Northern Norway. Tromsø, Alta, Lofoten and more ranked by aurora activity and cloud cover, with tours to book.", body, 0, fc)


def place_page(p, fc):
    ns = fc["places"][p["slug"]]
    n = ns[0]
    nights = "".join(f'<div class="c"><p class="k">{day_name(iso, i)}</p><div class="big" style="color:{COL[x["label"]]}">{x["label"]}</div><p class="k">{x["sky"]}, Kp up to {x["kp"]:g}</p></div>' for i, (iso, x) in enumerate(zip(fc["nights"], ns)) if x)
    mlinks = "".join(f'<a href="{m.lower()}/">{m}{"" if SEASON[i] else " (light nights)"}</a>' for i, m in enumerate(MONTHS))
    vs = "".join(f'<a href="../compare/{a}-vs-{b}/">{BY[a]["name"]} or {BY[b]["name"]}</a>' for a, b in COMPARE if p["slug"] in (a, b))
    faq = [(f"Can I see the northern lights in {p['name']} tonight?", f"Tonight's chance in {p['name']} is {n['label'].lower() if n else 'unknown'}. It combines aurora activity with the cloud forecast for the dark hours and is updated several times a day."),
           (f"What is the best time to see the aurora in {p['name']}?", "Between about 21:00 and 01:00 on dark, clear nights from late September to late March."),
           (f"Do I need a tour in {p['name']}?", "Not always, but guides drive to clear skies, which often decides whether you see anything on a cloudy night.")]
    body = ((hero(fc, p, n, f"Northern lights in {p['name']} tonight", '<a href="../">All places</a> · ', "", "../") if n else f'<section><div class="w"><h1>Northern lights in {e(p["name"])}</h1></div></section>')
            + f'<section id="tours"><div class="w"><h2>Aurora tours from {e(p["name"])}</h2>{tour_cards(p)}</div></section>'
            + (f'<section class="alt"><div class="w"><h2>Tonight hour by hour</h2><p class="k">Top row: cloud cover (dark means clear). Bottom row: aurora chance.</p>{hour_grid(n)}</div></section>' if n and n["hours"] else "")
            + f'<section><div class="w"><h2>Next nights in {e(p["name"])}</h2><div class="cards">{nights}</div></div></section>'
            + f'<section class="alt"><div class="w prose"><h2>About aurora watching in {e(p["name"])}</h2><p>{e(p["intro"])}</p><h2>{e(p["name"])} month by month</h2><div class="links">{mlinks}</div>{"<h2>Coming in summer?</h2>" + lofoten.links("", "") if p["slug"] == "lofoten" else ""}{"<h2>Compare</h2><div class=links>" + vs + "</div>" if vs else ""}</div></section>'
            + f'<section><div class="w prose"><h2>Questions about {e(p["name"])}</h2>{faq_html(faq)}</div></section>')
    page(f"{p['slug']}/", f"Northern lights in {p['name']} tonight: aurora forecast and tours", f"Will you see the northern lights in {p['name']} tonight? Hour-by-hour aurora chances from activity and cloud cover, plus tours to book.", body, 1, fc, place=p)


def dm(d):
    return f"{d.day} {MONTHS[d.month - 1]}"


def month_links(p, i):
    return ('<section><div class="w prose"><h2>Other months in ' + e(p["name"]) + '</h2><div class="links">'
            + "".join(f'<a href="../{MONTHS[j].lower()}/">{MONTHS[j]}</a>' for j in range(12) if j != i) + '</div></div></section>')


def lofoten_month(m, i, sun, stat, instead):
    """Top of the Lofoten pages for May, June and July: the whole month, not only the missing northern lights."""
    lo, hi, rain = lofoten.WEATHER[i]
    return (f'<section><div class="w prose"><p class="crumb"><a href="../../">Home</a> · <a href="../">Lofoten</a> · <a href="../summer/">Summer</a></p><h1>Lofoten in {m}</h1>'
            f'<div class="stats"><div><strong>{lo} to {hi} °C</strong>normal low and high</div><div><strong>{stat}</strong>{"midnight sun" if instead == "Midnight sun" else "in " + m}</div><div><strong>{rain} days</strong>with rain</div></div>'
            f'<p>{lofoten.MONTH[i][1]}</p><p>{e(sun)} That also means no northern lights: they come back in late August.</p>{lofoten.MORE[i]}'
            f'<h2>Plan the trip</h2>{lofoten.links("", "../")}<p class="note">Temperature and rain: averages for Svolvær 1991 to 2020, <a href="{lofoten.S["clim"][1]}">Climates to Travel</a>. Season: <a href="{lofoten.S["season"][1]}">68 North</a>.</p></div></section>')


def summer_page(p, i, fc):
    """May, June and July: too light for the aurora, so the page answers that first and then shows what to do instead."""
    m, ms, name = MONTHS[i], midnight_sun(p), p["name"]
    first, last = date(2027, i + 1, 1), date(2027, i + 1, DAYS[i])
    if not ms or ms[0] > last or ms[1] < first:
        instead, stat = "Light nights", "Light all night"
        sun = (f"The sun sets for a few hours, but it never gets properly dark in {name} in {m}." if ms else
               f"{name} is too far south for the midnight sun, but in {m} it never gets properly dark. The sky stays blue or golden between sunset and sunrise.")
    else:
        instead, stat = "Midnight sun", f"{dm(ms[0])} to {dm(ms[1])}"
        sun = (f"The sun does not set at all in {name} in {m}." if ms[0] <= first and ms[1] >= last else
               f"From about {dm(ms[0])} the sun stays up all night in {name}. Before that the nights are short and bright." if ms[0] > first else
               f"Until about {dm(ms[1])} the sun stays up all night in {name}. After that it dips below the horizon, but the nights are still bright.")
        sun += " You need an open view to the north to see it at midnight; mountains can hide it."
    q = [(f"Can you see the northern lights in {name} in {m}?", f"No. The aurora is still up there, but the sky is too light to see it. The dark nights come back from late August."),
         (f"When should I come for the northern lights in {name}?", "Between late September and late March, when the nights are long and dark.")]
    if ms:
        q.append((f"When is the midnight sun in {name}?", f"From about {dm(ms[0])} to {dm(ms[1])}, with an open view to the north."))
    body = ((f'<section><div class="w prose"><p class="crumb"><a href="../../">Home</a> · <a href="../">{e(name)}</a></p><h1>Northern lights in {e(name)} in {m}? {instead} instead</h1>'
            f'<div class="stats"><div><strong style="color:{COL["Low"]}">No</strong>northern lights</div><div><strong>{stat}</strong>{"midnight sun" if instead == "Midnight sun" else "in " + m}</div></div>'
            f'<p>{m} is too light for the northern lights in {e(name)}. {e(sun)}</p>'
            f'<p>Coming for the aurora? Plan for late September to late March instead. <a href="../../guide/best-time/">See the best time, month by month</a>.</p></div></section>' if p["slug"] != "lofoten" else lofoten_month(m, i, sun, stat, instead))
            + f'<section id="tours" class="alt"><div class="w"><h2>What to do in {e(name)} in {m}</h2><p class="k">Tours and trips that make the most of the light.</p>{summer_cards(p)}</div></section>'
            + f'<section><div class="w prose"><h2>Questions about {e(name)} in {m}</h2>{faq_html(q)}</div></section>' + month_links(p, i))
    if p["slug"] == "lofoten":
        lo, hi, rain = lofoten.WEATHER[i]
        q.insert(0, (f"What is the weather like in Lofoten in {m}?", f"Normal temperatures in Svolvær are between {lo} and {hi} °C, and it rains on about {rain} days."))
        body = body.replace(faq_html(q[1:]), faq_html(q))
        return page(f"lofoten/{m.lower()}/", f"Lofoten in {m}: weather, light and what to do", f"What to expect in Lofoten in {m}: normal temperatures, {'midnight sun' if instead == 'Midnight sun' else 'light nights'}, crowds, and the best tours and trips.", body, 2, fc, place=p, summer=True)
    page(f"{p['slug']}/{m.lower()}/", f"Northern lights in {name} in {m}? {instead} instead", f"{m} is too light for the northern lights in {name}. {'Midnight sun dates' if ms else 'What the light is like'}, and the best tours and trips to do instead.", body, 2, fc, place=p, summer=True)


def month_page(p, i, fc):
    if not SEASON[i]:
        return summer_page(p, i, fc)
    m = MONTHS[i]
    dh = dark_hours(p["lat"], p["lon"], i + 1)
    if SEASON[i] == "y":
        verdict = f"{m} is a good month for the northern lights in {p['name']}. You get about {dh:.0f} hours of proper darkness each night, so the aurora has plenty of time to show."
    else:
        verdict = f"{m} is the edge of the season in {p['name']}. With roughly {dh:.0f} dark hours a night the window is short, but late evenings can still give a show."
    extra = {0: "January has long, cold nights.", 1: "February brings returning daylight for sightseeing and still long, dark nights.", 2: "March offers more daylight and still dark evenings, and activity is often higher around the equinox.",
             8: "September has autumn colours and milder nights, and activity is often higher around the equinox.", 9: "October nights get long quickly, and the weather is often changeable.", 10: "November is dark and quiet, with fewer tourists.",
             11: "The sun does not rise in the middle of December, so it can be dark enough for aurora from late afternoon." if polar_night(p) else "December days are very short, so book daytime activities early in the day."}.get(i, "")
    nights = (f" In our comparison of {YEARS}, about {STAY['3']['avg'] * 100:.0f} % of three-night winter stays got an evening with gaps in the clouds, and {STAY['5']['avg'] * 100:.0f} % of five-night stays." if STAY else "")
    body = (f'<section><div class="w prose"><p class="crumb"><a href="../../">Home</a> · <a href="../">{e(p["name"])}</a></p><h1>Northern lights in {e(p["name"])} in {m}</h1>'
            f'<div class="stats"><div><strong>{dh:.0f} h</strong>darkness per night</div><div><strong style="color:{COL["High" if SEASON[i] == "y" else "Medium"]}">{"Good" if SEASON[i] == "y" else "Short"}</strong>season</div></div>'
            f'<p>{e(verdict)} {e(extra)}</p><p>{e(p["intro"])}</p>'
            f'<p>Weather decides most nights, so plan several.{nights} Check <a href="../">the live forecast for {e(p["name"])}</a> each afternoon. <a href="../../guide/best-time/">Compare all months</a>.</p></div></section>'
            + f'<section id="tours" class="alt"><div class="w"><h2>Aurora tours in {e(p["name"])}</h2>{tour_cards(p)}</div></section>' + month_links(p, i))
    page(f"{p['slug']}/{m.lower()}/", f"Northern lights in {p['name']} in {m}: chances and tours", f"Can you see the northern lights in {p['name']} in {m}? Dark hours per night, what to expect and aurora tours to book.", body, 2, fc, place=p)


TAKE = {("tromso", "rovaniemi"): "<b>Choose Tromsø if the northern lights are the reason for the trip.</b> It sits closer to the aurora oval, so weaker nights still count, and guides can drive inland for clear skies. <b>Choose Rovaniemi if you travel with children</b> or want snow activities, Santa Claus Village and glass igloos in one place, with the lights as a bonus.",
        ("tromso", "abisko"): "<b>Choose Abisko for the sky, Tromsø for everything else.</b> Abisko is tiny, dark and sheltered by mountains. Tromsø has far more tours, hotels, restaurants and flights. You can do both: the railway from Narvik to Kiruna stops in Abisko, and Narvik can be reached by bus from Tromsø.",
        ("tromso", "reykjavik"): "<b>Choose Tromsø if the northern lights are the main goal.</b> It needs less activity and has longer dark nights in winter. <b>Choose Reykjavik if you want a mixed trip</b> with waterfalls, hot springs and the Golden Circle by day, and the lights as an evening extra.",
        ("abisko", "rovaniemi"): "<b>Choose Abisko for the best odds under a dark sky.</b> It is closer to the aurora oval and sheltered from coastal clouds, but there is little else to do after dark. <b>Choose Rovaniemi for an easier trip</b> with more hotels, flights and family activities."}


def compare_page(a, b, fc):
    A, B = BY[a], BY[b]
    rows = "".join(f'<tr><td>{m}</td><td>{dark_hours(A["lat"], A["lon"], i + 1):.0f} h</td><td>{dark_hours(B["lat"], B["lon"], i + 1):.0f} h</td></tr>' for i, m in enumerate(MONTHS) if SEASON[i] == "y")
    na, nb = fc["places"][a][0], fc["places"][b][0]
    tonight = ""
    if na and nb:
        w = A if na["score"] >= nb["score"] else B
        tonight = f'<div class="take"><p style="margin:0">Tonight: <b>{e(A["name"])}</b> {na["label"].lower()} chance ({na["sky"].lower()}), <b>{e(B["name"])}</b> {nb["label"].lower()} chance ({nb["sky"].lower()}). Right now <b>{e(w["name"])}</b> is the better bet.</p></div>'
    take = TAKE.get((a, b), "Both lie under the aurora oval, so activity is rarely the problem. The weather is. Pick the place that fits the rest of your trip, stay several nights, and use a guided chase on cloudy evenings.")
    ka, kb = kp_needed(A), kp_needed(B)
    kp = (f"Under a clear, dark sky both usually need about Kp {ka} for a fair chance." if ka == kb else
          f"Under a clear, dark sky {e(A['name'])} usually needs about Kp {ka} for a fair chance, {e(B['name'])} about Kp {kb}.") + " That is our own estimate."
    body = (f'<section><div class="w prose"><p class="crumb"><a href="../../">Home</a> · <a href="../">Compare</a></p><h1>{e(A["name"])} or {e(B["name"])} for the northern lights?</h1>'
            f'<p>{take}</p>{tonight}'
            f'<h2>Darkness per night</h2><div class="scroll"><table class="grid txt"><tr><th>Month</th><th>{e(A["name"])}</th><th>{e(B["name"])}</th></tr>{rows}</table></div>'
            f'<h2>How strong must the aurora be?</h2><p>{kp}</p>'
            f'<h2>{e(A["name"])}</h2><p>{e(A["intro"])} <a href="../../{a}/">Tonight in {e(A["name"])}</a></p><h2>{e(B["name"])}</h2><p>{e(B["intro"])} <a href="../../{b}/">Tonight in {e(B["name"])}</a></p></div></section>'
            + f'<section id="tours" class="alt"><div class="w"><h2>Tours in {e(A["name"])}</h2>{tour_cards(A)}<h2 style="margin-top:28px">Tours in {e(B["name"])}</h2>{tour_cards(B)}</div></section>')
    page(f"compare/{a}-vs-{b}/", f"{A['name']} or {B['name']} for the northern lights?", f"{A['name']} vs {B['name']} for seeing the aurora: darkness, how strong the aurora must be, tonight's chances and tours.", body, 2, fc)


def compare_index(fc):
    links = "".join(f'<a href="{a}-vs-{b}/">{BY[a]["name"]} or {BY[b]["name"]}</a>' for a, b in COMPARE)
    rows = "".join(f'<tr><td><a href="../{p["slug"]}/">{e(p["name"])}</a>{", " + p["country"] if "country" in p else ""}</td><td>{dark_hours(p["lat"], p["lon"], 10):.0f} h</td><td>{dark_hours(p["lat"], p["lon"], 12):.0f} h</td><td>{dark_hours(p["lat"], p["lon"], 3):.0f} h</td><td>Kp {kp_needed(p)}</td></tr>' for p in PLACES)
    about = "".join(f'<h3>{e(p["name"])}</h3><p>{e(p["intro"])}</p>' for p in PLACES)
    page("compare/", "Where to see the northern lights: compare places", "Norway, Sweden, Finland or Iceland for the northern lights? Side-by-side comparisons of darkness and how strong the aurora must be.", f'<section><div class="w prose"><h1>Compare aurora destinations</h1><p>All these places are far enough north for the northern lights. What separates them is the weather, how strong the aurora has to be, and how easy it is to get around.</p><div class="links">{links}</div><h2>Darkness and aurora strength</h2><div class="scroll"><table class="grid txt"><tr><th>Place</th><th>October</th><th>December</th><th>March</th><th>Aurora needed</th></tr>{rows}</table></div><p class="note">Hours of proper darkness per night. Aurora needed: the Kp that usually gives a fair chance under a clear sky, our own estimate.</p><h2>The places in short</h2>{about}</div></section>', 1, fc)


GOOD = {7: "The first dark nights come late in the month.", 8: "Mild evenings, autumn colours and no snow in the way. Activity is often higher around the equinox.",
        9: "Nights get long quickly. Roads are mostly still easy to drive.", 10: "Few tourists. In Tromsø the sun goes away late in the month.",
        11: "No sun in Tromsø, so it is dark from the afternoon. Book early for Christmas.", 0: "The sun comes back to Tromsø in the middle of the month.",
        1: "Daylight for snow activities, and the evenings are still long and dark.", 2: "Sunny days, snow and dark evenings. Activity is often higher around the equinox.",
        3: "Only the first half works. After that the nights are too light."}
ORDER = [7, 8, 9, 10, 11, 0, 1, 2, 3]
WINTER = [9, 10, 11, 0, 1, 2]


def best_time(g, fc):
    """The main guide. Numbers come from climate.py, so text and tables can never disagree."""
    T = BY["tromso"]
    rows = "".join(f'<tr><td><a href="../../tromso/{MONTHS[i].lower()}/">{MONTHS[i]}</a></td><td>{f"{dh:.0f} h" if (dh := dark_hours(T["lat"], T["lon"], i + 1)) >= 1 else "too light"}</td><td>{GOOD[i]}</td></tr>' for i in ORDER)
    nights = ""
    if STAY:
        nights = ('<h2>How many nights do you need?</h2><p>Clouds are the real obstacle, and they come and go. We went through 20 winters of satellite data for the places on this site and counted how many stays got at least one evening with gaps in the clouds.</p>'
                  '<div class="scroll"><table class="grid txt"><tr><th>Length of stay</th><th>Stays with a chance to see the sky</th></tr>'
                  + "".join(f'<tr><td>{n} night{"s" if n > 1 else ""}</td><td>{STAY[str(n)]["avg"] * 100:.0f} % ({STAY[str(n)]["low"] * 100:.0f} to {STAY[str(n)]["high"] * 100:.0f} % depending on the place)</td></tr>' for n in (1, 3, 5, 7))
                  + f'</table></div><p class="note">October to March, {YEARS}, evenings with {GAP}. {CREDIT} The aurora must also be active, and a guide who drives to clearer skies improves the odds.</p>')
    near = sorted(PLACES, key=lambda p: (kp_needed(p), PLACES.index(p)))
    where = ('<h2>Where should you go?</h2><p>The further from the aurora oval, the stronger the aurora must be before you see it. Inland places sheltered by mountains, such as Abisko and Alta, tend to have clearer skies than the coast.</p>'
             '<ul>' + "".join(f'<li><b>Kp {k}</b> is usually enough in ' + ", ".join(f'<a href="../../{p["slug"]}/">{e(p["name"])}</a>' for p in near if kp_needed(p) == k) + '.</li>' for k in sorted({kp_needed(p) for p in near}))
             + '</ul><p class="note">That is for a fair chance under a clear, dark sky, and it is our own estimate. <a href="../kp-index/">What does Kp mean?</a></p>')
    qs = [("What is the best month to see the northern lights in Norway?", g["month"]),
          ("What time of night are the northern lights most active?", "Usually between 20:00 and 02:00 in Northern Norway, but they can appear at any time when it is dark."),
          ("Can you see the northern lights in Norway in summer?", "No. From late April to mid August the nights are too light in Northern Norway. You get the midnight sun instead."),
          ("Is a full moon bad for the northern lights?", "It can hide weak aurora. Strong displays show well anyway, and moonlight lights up the landscape in photos.")]
    vs = "".join(f'<a href="../../compare/{a}-vs-{b}/">{BY[a]["name"]} or {BY[b]["name"]}</a>' for a, b in COMPARE[:4])
    body = (f'<section><div class="w prose"><p class="crumb"><a href="../">Guide</a></p><h1>{e(g["title"])}</h1><div class="take"><p style="margin:0"><b>Short answer:</b> {g["short"]}</p></div>'
            f'<h2>Month by month</h2><div class="scroll"><table class="grid txt"><tr><th>Month</th><th>Darkness</th><th>Good to know</th></tr>{rows}</table></div>'
            '<p class="note">Darkness per night in the middle of the month in Tromsø.</p></div></section>'
            f'<section id="tours" class="alt"><div class="w"><h2>Aurora tours from Tromsø</h2><p class="k">The widest choice of tours in Northern Norway. Guides drive to wherever the sky is clear.</p>{tour_cards(T)}</div></section>'
            f'<section><div class="w prose">{nights}{where}{g["html"]}<h2>Norway, Sweden, Finland or Iceland?</h2><div class="links">{vs}</div><h2>Questions visitors ask</h2>{faq_html(qs)}'
            f'<p class="note">{g["sources"]}</p></div></section>')
    page("guide/best-time/", g["head"], g["desc"], body, 2, fc)


def guide_pages(fc):
    cards = "".join(f'<div class="c"><h3><a href="{g["slug"]}/" style="color:inherit">{e(g["title"])}</a></h3><p>{e(g["desc"])}</p></div>' for g in GUIDES)
    cmp = "".join(f'<a href="../compare/{a}-vs-{b}/">{BY[a]["name"]} or {BY[b]["name"]}</a>' for a, b in COMPARE)
    page("guide/", "Northern lights guide for Northern Norway", "Practical guides for seeing the northern lights in Norway.", f'<section><div class="w"><h1>Northern lights guide</h1><div class="cards">{cards}</div><h2 style="margin-top:28px">Compare destinations</h2><div class="links">{cmp}</div></div></section>', 1, fc)
    for g in GUIDES:
        if g["slug"] == "best-time":
            best_time(g, fc)
            continue
        page(f"guide/{g['slug']}/", g["title"], g["desc"], f'<section><div class="w prose"><p class="crumb"><a href="../">Guide</a></p><h1>{e(g["title"])}</h1>{g["html"]}</div></section>', 2, fc)


def about(fc):
    body = """<section><div class="w prose"><h1>About this site</h1>
<p>Aurora Tonight Norway combines the aurora forecast from NOAA's Space Weather Prediction Center with cloud forecasts from MET Norway, and updates automatically. The chance shown is our own estimate for the dark hours of the night. Nature does not always follow forecasts.</p>
<h2>Booking a tour or hotel</h2><p>We help you compare places and nights, but we do not run tours or take bookings. When you book, your agreement is with the booking site or the tour operator. They are responsible for payment, changes, cancellations and the trip itself. Check the price, meeting point, what is included and the cancellation rules before you pay.</p>
<h2>Forecasts and safety</h2><p>Our chances are estimates. We can't promise that you will see the northern lights, even on a good night. If you go out on your own, check the weather, road conditions and avalanche warnings first, and dress for the cold. You are responsible for your own safety.</p>
<h2>Affiliate links</h2><p>Some links to tours and hotels are affiliate links. If you book through them, we may earn a small commission at no extra cost to you. It does not affect which places or chances we show.</p>
<h2>Privacy</h2><p>This site itself sets no cookies and collects no personal data. Tour photos are loaded from Viator, and booking links lead to GetYourGuide, Viator and Booking.com, who have their own privacy policies.</p>
<h2>Data</h2><p>Weather data from MET Norway, licensed under CC BY 4.0. Space weather data from NOAA SWPC (public domain). Cloud history from the NASA POWER project (CERES SYN1deg), for the years 2005 to 2024.</p>
<h2 id="copyright">Copyright complaints (notice and takedown)</h2><p>Do you believe that something on this site infringes your copyright? Send a written notice to <a href="mailto:differentsites.post@gmail.com">differentsites.post@gmail.com</a>. The notice must include:</p>
<ul><li>your name, address, phone number and email address</li><li>the work you believe has been infringed</li><li>the address of the page where the material is shown, and what on that page it concerns</li><li>a statement that you believe in good faith that the use is not permitted by the copyright owner, its agent or the law</li><li>a statement that the information in the notice is accurate and, under penalty of perjury, that you are the copyright owner or may act on the owner's behalf</li><li>your physical or electronic signature</li></ul>
<p>We review every notice and remove or block the material if the claim is valid. If it came from a partner, we pass the notice on to them. Visitors cannot upload anything here. We stop using any source that repeatedly gives us infringing material.</p>
<h2>Found a mistake?</h2><p>Write to us at <a href="mailto:differentsites.post@gmail.com">differentsites.post@gmail.com</a> and we will fix it.</p></div></section>"""
    page("about/", "About Aurora Tonight Norway", "About the data, affiliate links and privacy.", body, 1, fc)


def main():
    fc = build_forecast()
    # Viator content may only be shown on the site itself (terms B-1.5), so tours are never kept in the repo:
    # a fresh file from tours.yml, else test fixtures, else what the live site already shows
    tf = os.path.join(ROOT, "data", "tours.json")
    try:
        TOURS.update(json.load(open(tf)) if os.path.exists(tf) else fetch_tours(PLACES) if FIXTURES else live_tours(SITE or LIVE))
    except Exception as ex:
        print("tours: skipped,", ex)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copy(os.path.join(ROOT, "static", "style.css"), OUT)
    for f in os.listdir(os.path.join(ROOT, "static")):
        if (f.startswith("google") and f.endswith(".html")) or f in ("favicon.svg", "og.png", "outfit.woff2", "outfit-LICENSE.txt"):
            shutil.copy(os.path.join(ROOT, "static", f), OUT)
    urls = [""]
    home(fc)
    for p in PLACES:
        place_page(p, fc)
        urls.append(p["slug"] + "/")
        for i in range(12):
            month_page(p, i, fc)
            urls.append(f"{p['slug']}/{MONTHS[i].lower()}/")
    urls += lofoten.write(page, summer_cards, gyg_url, faq_html, BY["lofoten"], fc)
    compare_index(fc)
    urls.append("compare/")
    for a, b in COMPARE:
        compare_page(a, b, fc)
        urls.append(f"compare/{a}-vs-{b}/")
    guide_pages(fc)
    urls += ["guide/"] + [f"guide/{g['slug']}/" for g in GUIDES] + ["about/"]
    about(fc)
    try:
        print("Boxes:", write_boxes(OUT, NORWAY, fc, SITE or "https://auroratonight.no"))
    except Exception as ex:  # the box is an extra, the site must be published anyway
        print("boxes: skipped,", ex)
    with open(os.path.join(OUT, "tours.json"), "w") as f:
        json.dump(TOURS, f)
    with open(os.path.join(OUT, "forecast.json"), "w") as f:
        json.dump(fc, f)
    if SITE:
        # lastmod only where the content really changes every day (front page, place pages and comparisons with tonight's chances)
        daily = {""} | {p["slug"] + "/" for p in PLACES} | {f"compare/{a}-vs-{b}/" for a, b in COMPARE}
        today = datetime.now(timezone.utc).date().isoformat()
        mod = lambda u: f"<lastmod>{today}</lastmod>" if u in daily else ""
        with open(os.path.join(OUT, "404.html"), "w") as f:
            f.write(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found | {NAME}</title><link rel="stylesheet" href="/style.css?v={CSSV}"></head><body><section><div class="w prose"><h1>Page not found</h1><p>It may have moved.</p><p><a class="btn" href="/">See tonight\'s forecast</a></p></div></section></body></html>')
        with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}/{u}</loc>{mod(u)}</url>" for u in urls) + "</urlset>")
        with open(os.path.join(OUT, "robots.txt"), "w") as f:
            f.write(f"User-agent: *\nAllow: /\nDisallow: /tours.json\nSitemap: {SITE}/sitemap.xml\n")
        with open(os.path.join(OUT, "CNAME"), "w") as f:
            f.write(SITE.split("://")[1] + "\n")
    print("Built", fc["updated"], len(urls), "pages")


if __name__ == "__main__":
    main()
