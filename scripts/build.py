"""Build the static site into dist/. Run: python scripts/build.py"""
import json, os, shutil, sys
from datetime import date
from html import escape as e

sys.path.insert(0, os.path.dirname(__file__))
from places import PLACES, tour_links
from forecast import build_forecast
from guides import GUIDES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist")
SITE = os.environ.get("SITE_URL", "").rstrip("/")  # e.g. https://example.com once the domain is set
NAME = "Aurora Tonight Norway"
HERO = open(os.path.join(ROOT, "static", "hero.svg.html")).read()
COL = {"High": "var(--a)", "Medium": "var(--mid)", "Low": "var(--low)"}
KP = ["Quiet. A faint glow on the northern horizon is possible.", "Weak. Pale arcs on a dark, clear night.",
      "Fair. Often visible from Tromsø and Alta.", "Good. Clear arcs overhead, some movement.",
      "Strong. Bright, moving curtains are likely.", "Storm (G1). Colours and fast motion, visible across Norway.",
      "Strong storm. Rare. Seen far south in Europe.", "Severe storm. A few times per decade.", "Extreme.",
      "Extreme. Seen from southern Europe."]
COAST = [[67, 13.8], [67.3, 14.3], [67.9, 15], [68.1, 13], [68.4, 14.6], [68.5, 15.8], [69, 16], [69.3, 16.9], [69.6, 17.6],
         [69.8, 18.5], [70, 19.5], [70.2, 20.5], [70, 21.5], [70.3, 22.5], [70.6, 23.5], [71, 24.5], [71.1, 25.8], [70.9, 27],
         [71.1, 28], [70.7, 29.5], [70.3, 31], [69.8, 30.8], [69.4, 28.9], [69.9, 27.4], [69.5, 25.8], [68.6, 24.9], [69, 23],
         [69.3, 21], [69.06, 20.55], [68.4, 18.1], [68, 17.9], [67.5, 16.3], [67, 15.8]]


def day_name(iso, i):
    return ["Tonight", "Tomorrow"][i] if i < 2 else date.fromisoformat(iso).strftime("%A")


def page(path, title, desc, body, depth):
    up = "../" * depth
    canon = f'<link rel="canonical" href="{SITE}/{path}">' if SITE else ""
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">{canon}
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}style.css"></head><body>
<div class="w"><nav><b><a href="{up}" style="color:inherit;text-decoration:none">{NAME}</a></b><a href="{up}#places">Places</a><a href="{up}#map">Map</a><a href="{up}#tours">Tours</a><a href="{up}guide/">Guide</a></nav></div>
{body}
<dialog id="kpd"><button class="x" id="kpx">Close</button><h2>The Kp scale</h2><p class="k">How strong the northern lights are, from 0 to 9. In Northern Norway you are right under the aurora, so even low numbers can give a show.</p><div class="sc">{''.join(f'<b data-k="{k}" style="background:{COL["High" if k >= 4 else "Medium" if k >= 2 else "Low"]}">{k}</b><span>{t}</span>' for k, t in enumerate(KP))}</div><p class="note">Clear skies and darkness matter as much as Kp.</p></dialog>
<footer><div class="w">Aurora data: <a href="https://www.swpc.noaa.gov/">NOAA SWPC</a>. Weather data: <a href="https://api.met.no/">MET Norway</a> (CC BY 4.0). Forecasts are estimates, not guarantees. <a href="{up}about/">About, affiliate links and privacy</a></div></footer>
<script>{{const d=document.getElementById('kpd');document.querySelectorAll('.kp').forEach(b=>b.onclick=()=>{{const k=Math.round(+b.dataset.k);d.querySelectorAll('.sc b').forEach(x=>x.classList.toggle('on',+x.dataset.k===k));d.showModal()}});document.getElementById('kpx').onclick=()=>d.close()}}</script>
</body></html>"""
    full = os.path.join(OUT, path)
    os.makedirs(full, exist_ok=True)
    with open(os.path.join(full, "index.html"), "w") as f:
        f.write(html)


def kp_btn(kp):
    return f'<button class="kp" data-k="{kp}">Kp {kp:g}</button>'


def tours(p):
    return "".join(f'<div class="c tour"><p class="k">{e(src)}</p><h3>{e(t)}</h3><a href="{e(u)}" rel="sponsored noopener" target="_blank">Browse on {e(src)}</a></div>' for src, t, u in tour_links(p))


def ranked(fc, i):
    rows = [(p, fc["places"][p["slug"]][i]) for p in PLACES]
    rows = [r for r in rows if r[1]]
    return sorted(rows, key=lambda r: -r[1]["score"])


def map_svg(rows, up):
    def xy(la, lo):
        return round((lo - 12.5) * 52, 1), round((71.4 - la) * 150, 1)
    land = "L".join(f"{x} {y}" for x, y in (xy(a, b) for a, b in COAST))
    pts = ""
    for i, (p, n) in enumerate(rows):
        x, y = xy(p["lat"], p["lon"])
        s = n["score"]
        pts += (f'<a href="{up}{p["slug"]}/"><g class="pt"><circle class="gl" cx="{x}" cy="{y}" r="{20 + s * .9:.0f}" fill="url(#rg)" opacity="{.25 + s / 130:.2f}" style="animation-delay:{i * .5}s"/>'
                f'<circle class="d" cx="{x}" cy="{y}" r="7" fill="{COL[n["label"]]}"/><text x="{x + 12}" y="{y - 10}">{e(p["name"])}</text></g></a>')
    return (f'<svg id="mp" viewBox="0 0 980 680" role="img" aria-label="Map of Northern Norway showing tonight\'s aurora chances">'
            '<defs><radialGradient id="rg"><stop offset="0" stop-color="#5cf2a6" stop-opacity=".9"/><stop offset=".5" stop-color="#5cf2a6" stop-opacity=".35"/><stop offset="1" stop-color="#8a7cff" stop-opacity="0"/></radialGradient></defs>'
            f'<path class="land" d="M{land}Z"/>{pts}</svg>')


def bars(rows, up):
    return "".join(f'<div class="row"><b><a href="{up}{p["slug"]}/" style="color:inherit">{e(p["name"])}</a></b><div class="bar"><i style="width:{max(n["score"], 3)}%;background:{COL[n["label"]]}"></i></div><span>{n["label"]}<br><small>{n["sky"]}</small></span></div>' for p, n in rows)


def home(fc):
    rows = ranked(fc, 0)
    best_p, best = rows[0]
    nights = ""
    for i, iso in enumerate(fc["nights"]):
        r = ranked(fc, i)
        if r:
            p, n = r[0]
            nights += f'<div class="c"><p class="k">{day_name(iso, i)}</p><h3>{e(p["name"])}</h3><div class="big" style="color:{COL[n["label"]]}">{n["label"]}</div><p class="k">{n["sky"]}, best around {n["best_time"]}</p></div>'
    guides = "".join(f'<div class="c"><h3><a href="guide/{g["slug"]}/" style="color:inherit">{e(g["title"])}</a></h3><p>{e(g["desc"])}</p></div>' for g in GUIDES)
    head = f"Tonight's best bet: {best_p['name']}" if best["score"] >= 35 else "A quiet night, but keep an eye on the sky"
    body = f"""<div class="hero">{HERO}<div class="w t"><p class="k">Updated {e(fc['updated'])} Norwegian time</p>
<h1>{e(head)}</h1><p><span class="pill" style="background:{COL[best['label']]}">{best['label']} chance</span> &nbsp;{best['sky']}, best around {best['best_time']}, activity {kp_btn(best['kp'])}.</p>
<a class="cta" href="{best_p['slug']}/">See tonight in {e(best_p['name'])}</a></div></div>
<section id="places"><div class="w"><h2>Chances tonight by place</h2><p class="k">Aurora activity combined with cloud cover, for the dark hours between 17:00 and 03:00.</p>{bars(rows, '')}</div></section>
<section id="map" class="alt"><div class="w"><h2>Explore the map</h2><p class="k">The brighter the glow, the better your chances tonight. Tap a place for details.</p>{map_svg(rows, '')}</div></section>
<section id="outlook"><div class="w"><h2>Next three nights</h2><p class="k">Best place each night.</p><div class="cards">{nights}</div></div></section>
<section id="tours" class="alt"><div class="w"><h2>Aurora tours worth booking</h2><p class="k">Guides drive you to wherever the sky is clear, which is the surest way to see the lights. Booking through these links costs you nothing extra.</p><div class="cards">{tours(best_p)}</div><p class="note">We may earn a commission from bookings.</p></div></section>
<section id="guide"><div class="w"><h2>New to the northern lights?</h2><div class="cards">{guides}</div></div></section>"""
    page("", f"{NAME}: where to see the northern lights tonight", "Tonight's northern lights chances in Tromsø, Alta, Lofoten and more, combining aurora activity and cloud cover, updated every hour.", body, 0)


def place_page(p, fc):
    ns = fc["places"][p["slug"]]
    n = ns[0] or {"score": 0, "label": "Low", "sky": "No data", "best_time": "-", "kp": 0, "hours": []}
    hrs = "".join(f'<div title="{h["t"]}: Kp {h["kp"]:g}, {h["cloud"]}% cloud"><i style="height:{max(h["score"], 3)}%;background:{COL["High" if h["score"] >= 60 else "Medium" if h["score"] >= 35 else "Low"]}"></i>{h["t"][:2]}</div>' for h in n["hours"])
    nights = "".join(f'<div class="c"><p class="k">{day_name(iso, i)}</p><div class="big" style="color:{COL[x["label"]]}">{x["label"]}</div><p class="k">{x["sky"]}, Kp up to {x["kp"]:g}</p></div>' for i, (iso, x) in enumerate(zip(fc["nights"], ns)) if x)
    body = f"""<div class="hero">{HERO}<div class="w t"><p class="crumb"><a href="../">All places</a> · Updated {e(fc['updated'])}</p>
<h1>Northern lights in {e(p['name'])} tonight</h1><p><span class="pill" style="background:{COL[n['label']]}">{n['label']} chance</span> &nbsp;{n['sky']}, best around {n['best_time']}, activity {kp_btn(n['kp'])}.</p>
<a class="cta" href="#tours">Aurora tours from {e(p['name'])}</a></div></div>
<section><div class="w"><h2>Hour by hour tonight</h2><p class="k">Taller bars mean a better chance. Hover or tap a bar for activity and cloud cover.</p><div class="hrs">{hrs or '<p>No dark hours with data tonight.</p>'}</div></div></section>
<section class="alt"><div class="w"><h2>Next nights</h2><div class="cards">{nights}</div></div></section>
<section><div class="w prose"><h2>About aurora watching in {e(p['name'])}</h2><p>{e(p['intro'])}</p></div></section>
<section id="tours" class="alt"><div class="w"><h2>Book an aurora tour in {e(p['name'])}</h2><div class="cards">{tours(p)}</div><p class="note">We may earn a commission from bookings.</p></div></section>"""
    page(f"{p['slug']}/", f"Northern lights in {p['name']} tonight: aurora forecast", f"Will you see the northern lights in {p['name']} tonight? Hour-by-hour aurora chances from activity and cloud cover, updated every hour.", body, 1)


def guide_pages():
    cards = "".join(f'<div class="c"><h3><a href="{g["slug"]}/" style="color:inherit">{e(g["title"])}</a></h3><p>{e(g["desc"])}</p></div>' for g in GUIDES)
    page("guide/", "Northern lights guide for Northern Norway", "Practical guides for seeing the northern lights in Norway.", f'<section><div class="w"><h1>Northern lights guide</h1><div class="cards">{cards}</div></div></section>', 1)
    for g in GUIDES:
        page(f"guide/{g['slug']}/", g["title"], g["desc"], f'<section><div class="w prose"><p class="crumb"><a href="../">Guide</a></p><h1>{e(g["title"])}</h1>{g["html"]}</div></section>', 2)


def about():
    body = """<section><div class="w prose"><h1>About this site</h1>
<p>Aurora Tonight Norway combines the aurora forecast from NOAA's Space Weather Prediction Center with cloud forecasts from MET Norway, and updates every hour. The chance shown is our own estimate for the dark hours of the night. Nature does not always follow forecasts.</p>
<h2>Affiliate links</h2><p>Some links to tours and hotels are affiliate links. If you book through them, we may earn a small commission at no extra cost to you. It does not affect which places or chances we show.</p>
<h2>Privacy</h2><p>This site sets no cookies and collects no personal data. We may count page views with a privacy-friendly counter that does not track you.</p>
<h2>Data</h2><p>Weather data from MET Norway, licensed under CC BY 4.0. Space weather data from NOAA SWPC (public domain).</p></div></section>"""
    page("about/", "About Aurora Tonight Norway", "About the data, affiliate links and privacy.", body, 1)


def main():
    fc = build_forecast()
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copy(os.path.join(ROOT, "static", "style.css"), OUT)
    home(fc)
    for p in PLACES:
        place_page(p, fc)
    guide_pages()
    about()
    with open(os.path.join(OUT, "forecast.json"), "w") as f:
        json.dump(fc, f)
    if SITE:
        urls = [""] + [p["slug"] + "/" for p in PLACES] + ["guide/"] + [f"guide/{g['slug']}/" for g in GUIDES] + ["about/"]
        with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}/{u}</loc></url>" for u in urls) + "</urlset>")
        with open(os.path.join(OUT, "robots.txt"), "w") as f:
            f.write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
        with open(os.path.join(OUT, "CNAME"), "w") as f:
            f.write(SITE.split("://")[1] + "\n")
    print("Built", fc["updated"])


if __name__ == "__main__":
    main()
