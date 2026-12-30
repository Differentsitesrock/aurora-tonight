"""The small forecast box that hotels can put on their own site: /box/<slug>/?lang=en|no (in an iframe).

Rules: no ads, no cookies, nothing loaded from other sites, rel="nofollow" on the link (Google's rule for
widget links), noindex, and never an outdated answer: the browser picks the right night from the numbers in
the page and shows only the link when they are older than MAX_AGE_H hours.
"""
import json, os
from html import escape as e

MAX_AGE_H = 24
# Extra spots near places that already have a page. Village-level positions, `page` is the place page the box links to.
EXTRA = [
    {"slug": "kvaloya", "name": "Kvaløya", "lat": 69.63, "lon": 18.40, "page": "tromso"},
    {"slug": "skibotn", "name": "Skibotn", "lat": 69.391, "lon": 20.267, "page": "lyngen"},
    {"slug": "southern-senja", "name": "southern Senja", "lat": 69.085, "lon": 17.172, "page": "senja"},
]
IN = {"kvaloya": ("on Kvaløya", "på Kvaløya"), "senja": ("on Senja", "på Senja"), "southern-senja": ("on southern Senja", "på Sør-Senja")}
TEXT = {
    "en": {"t": "Northern lights {} tonight", "High": "Good chance", "Medium": "Some chance", "Low": "Small chance", "best": "best time",
           "cloud": "cloud cover", "tm": "Tomorrow", "link": "See the full forecast", "near": "See the forecast for {}", "up": "Updated",
           "yd": "yesterday", "sv": "Too light right now", "sm": "The nights are too bright for northern lights. The season starts again in September.",
           "old": "Check tonight's chance", "om": "Open the forecast to see the latest numbers.", "src": "Data: NOAA, MET Norway."},
    "no": {"t": "Nordlys {} i kveld", "High": "God sjanse", "Medium": "Noe sjanse", "Low": "Liten sjanse", "best": "beste tid",
           "cloud": "skydekke", "tm": "I morgen", "link": "Se hele varselet", "near": "Se varselet for {}", "up": "Oppdatert",
           "yd": "i går", "sv": "For lyst akkurat nå", "sm": "Nettene er for lyse for nordlys. Sesongen starter igjen i september.",
           "old": "Sjekk sjansen i kveld", "om": "Åpne varselet for å se de nyeste tallene.", "src": "Data: NOAA, MET Norway."}}

CSS = """@font-face{font-family:Outfit;src:url(../../outfit.woff2) format("woff2");font-weight:100 900;font-display:swap}
*{box-sizing:border-box}body{margin:0;background:transparent;font:14px/1.4 Outfit,system-ui,sans-serif;color:#eef3f8}p{margin:0}
.b{max-width:340px;border-radius:14px;overflow:hidden;background:#0a1220}
.sky{position:relative;height:128px}.sky svg{position:absolute;inset:0;width:100%;height:100%}
.sky div{position:absolute;left:14px;right:14px;bottom:6px;text-shadow:0 1px 8px #050b15}.v{font-size:24px;font-weight:700;line-height:1.1}
.f{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:8px 14px 10px}.f b{display:block;font-size:17px;line-height:1.2}
.f span,.n span,.c{font-size:13px;color:#a9b9cc}.n{display:flex;justify-content:space-between;gap:10px;margin:0 14px;padding:8px 0 10px;border-top:1px solid #ffffff1f}
.n b{font-weight:600}.n i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:7px}.m{padding:8px 14px 12px}
.l{display:block;padding:9px 14px;background:#5cf2a6;color:#06231a;font-weight:600;text-decoration:none}.l:focus-visible{outline:3px solid #fff;outline-offset:-4px}
.c{padding:7px 12px 9px 14px;line-height:1.3;letter-spacing:-.01em}
.ray{animation:r 7s ease-in-out infinite alternate}@keyframes r{to{transform:translateX(16px)}}@media(prefers-reduced-motion:reduce){.ray{animation:none}}"""

JS = """{const $=i=>document.getElementById(i),lang=/[?&]lang=(no|nb)/.test(location.search)?'no':'en',t=T[lang],C={High:'#5cf2a6',Medium:'#f2c94c',Low:'#8fa3bd'};
document.documentElement.lang=lang;
const now=new Date();
const osl=d=>Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Oslo',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(d).map(p=>[p.type,p.value]));
const iso=p=>p.year+'-'+p.month+'-'+p.day,back=(d,h)=>new Date(d-h*36e5);
// "Tonight" runs to 04:00, as on the site. Hours are counted from 17:00.
const o=osl(now),tonight=iso(osl(back(now,4))),step=h=>(+h.slice(0,2)+7)%24,cur=(+o.hour+7)%24;
const age=(Date.UTC(o.year,o.month-1,o.day,o.hour,o.minute)-Date.UTC(...D.up.split(/[-: ]/).map((x,i)=>i==1?x-1:+x)))/36e5;
let i=D.nights.findIndex(n=>n.d==tonight);
const sum=(n,late)=>{const h=(n&&n.h||[]).filter(x=>!late||step(x[0])>=cur);if(!h.length)return null;const b=h.reduce((a,x)=>x[2]>a[2]?x:a);
 return{l:b[2]>=60?'High':b[2]>=35?'Medium':'Low',b:b[0],c:Math.round(h.reduce((a,x)=>a+x[1],0)/h.length)}};
const evening=cur<11,ok=i>=0&&age>=0&&age<D.max,e=ok?sum(D.nights[i],evening):null,nx=ok?sum(D.nights[i+1]):null,summer=+o.month>=4&&+o.month<=8;
const el=(tag,cls,txt)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(txt!=null)x.textContent=txt;return x};
$('t').textContent=t.t.replace('{}',lang=='no'?D.no:D.en);$('v').textContent=e?t[e.l]:summer?t.sv:t.old;if(e)$('v').style.color=C[e.l];
const x=$('x');
if(e){const f=el('div','f');for(const[a,b]of[[e.b,t.best],[e.c+' %',t.cloud]]){const d=el('div');d.append(el('b','',a),el('span','',b));f.append(d)}x.append(f);
 if(nx){const n=el('div','n'),b=el('b'),q=el('i');q.style.background=C[nx.l];b.append(q,t[nx.l]);n.append(el('span','',t.tm),b);x.append(n)}}
else x.append(el('p','m',summer?t.sm:t.om));
$('l').textContent=D.near?t.near.replace('{}',D.near):t.link;
$('c').textContent=t.src+(e?' '+t.up+' '+(D.up.slice(0,10)==iso(o)?'':t.yd+' ')+D.up.slice(11)+'.':'');
// The picture: stronger aurora for a better chance, clouds when it is cloudy.
let r='',s='';const W=340,H=128,k=e?{High:1,Medium:.65,Low:.32}[e.l]:.3;
for(let j=0;j<2;j++)for(let i=0;i<W/6;i++){const x=i*6,y=H*(j?.22:.34)+Math.sin(x/(j?47:61)+j*2)*H*.12,h=H*(.3+.16*Math.abs(Math.sin(i*1.7+j)));r+=`<rect x="${x}" y="${(y-h*.55).toFixed(1)}" width="7" height="${h.toFixed(1)}" fill="url(#g${j})" opacity="${(.45+.5*Math.abs(Math.sin(i*.37+j))).toFixed(2)}"/>`}
for(let i=0;i<30;i++)s+=`<circle cx="${(i*73.7)%W}" cy="${(i*37.3)%(H*.6)}" r="${i%4?.7:1.2}"/>`;
let m='M0 '+H;for(let x=0;x<=W;x+=34)m+=`L${x} ${(H*.62-Math.abs(Math.sin(x*.021)*H*.13+Math.sin(x*.07)*H*.06)).toFixed(1)}`;
$('r').innerHTML=r;$('r').setAttribute('opacity',k);$('s').innerHTML=s;$('m').setAttribute('d',m+`L${W} ${H}Z`);if(e&&e.c>=70)$('k').removeAttribute('display')}"""

SKY = """<svg viewBox="0 0 340 128" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><linearGradient id="g0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a7cff" stop-opacity="0"/><stop offset=".45" stop-color="#53d8b0" stop-opacity=".55"/><stop offset=".85" stop-color="#5cf2a6"/><stop offset="1" stop-color="#5cf2a6" stop-opacity="0"/></linearGradient><linearGradient id="g1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a7cff" stop-opacity="0"/><stop offset=".45" stop-color="#6f8cff" stop-opacity=".55"/><stop offset=".85" stop-color="#5cf2a6"/><stop offset="1" stop-color="#5cf2a6" stop-opacity="0"/></linearGradient><linearGradient id="fd" x1="0" y1="0" x2="0" y2="1"><stop offset=".45" stop-color="#0a1220" stop-opacity="0"/><stop offset=".85" stop-color="#0a1220" stop-opacity=".93"/></linearGradient><filter id="bl"><feGaussianBlur stdDeviation="9"/></filter><filter id="so"><feGaussianBlur stdDeviation="2.2"/></filter></defs><rect width="340" height="128" fill="#0c1a33"/><g id="s" fill="#fff" opacity=".7"></g><g id="r" class="ray" filter="url(#so)"></g><g id="k" display="none" fill="#5c6f8a" filter="url(#bl)" opacity=".75"><ellipse cx="68" cy="33" rx="85" ry="15"/><ellipse cx="238" cy="22" rx="109" ry="17"/></g><path id="m" fill="#0b1626"/><rect width="340" height="128" fill="url(#fd)"/></svg>"""


def box_html(place, nights, fc, site, near=None):
    en, no = IN.get(place["slug"], (f"in {place['name']}", f"i {place['name']}"))
    data = {"en": en, "no": no, "up": fc["updated"], "max": MAX_AGE_H, "near": near,
            "nights": [{"d": d, "h": [[h["t"], h["cloud"], h["score"]] for h in n["hours"]] if n else []} for d, n in zip(fc["nights"], nights)]}
    page = place.get("page", place["slug"])
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
            f'<title>Northern lights {e(en)} tonight</title><style>{CSS}</style></head><body><div class="b"><div class="sky">{SKY}<div><p id="t">Northern lights {e(en)}</p><p class="v" id="v"></p></div></div><div id="x"></div>'
            f'<a class="l" id="l" rel="nofollow noopener" target="_blank" href="{site}/{page}/?ref=box-{place["slug"]}">See the forecast</a><p class="c" id="c">Data: NOAA, MET Norway.</p></div>'
            f'<script>const T={js(TEXT)},D={js(data)};\n{JS}</script></body></html>')


def write_boxes(out, places, fc, site):
    """One page per place, plus the extra spots that got a forecast."""
    names = {p["slug"]: p["name"] for p in places}
    todo = [(p, fc["places"][p["slug"]], None) for p in places] + [(p, fc["boxes"][p["slug"]], names[p["page"]]) for p in EXTRA if p["slug"] in fc.get("boxes", {})]
    for p, nights, near in todo:
        d = os.path.join(out, "box", p["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(box_html(p, nights, fc, site, near))
    return len(todo)
