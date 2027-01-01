"""Lofoten in summer: one overview and six pages that each answer one question (/lofoten/summer/ and so on).

Facts were read on 1 January 2027 from the sources linked at the bottom of each page. Light and midnight sun are
calculated here. Timetables and prices change, so the text says when a number was checked.
"""
import json, math, os
from datetime import date, timedelta
from html import escape as e

from climate import _declination, midnight_sun

HERO = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "summer.svg.html")).read()
CHECKED = "Checked 1 January 2027."
S = {"vl": ("Visit Lofoten", "https://visitlofoten.com/en/"),
     "vlsun": ("Visit Lofoten, midnight sun", "https://visitlofoten.com/en/top-10-places-to-see-the-midnight-sun-in-lofoten/"),
     "vlhike": ("Visit Lofoten, popular hikes", "https://visitlofoten.com/en/10-popular-hikes-in-lofoten/"),
     "vlfly": ("Visit Lofoten, flights", "https://visitlofoten.com/en/topic/fly-to-lofoten/"),
     "vlryten": ("Visit Lofoten, Kvalvika and Ryten", "https://visitlofoten.com/en/guide/kvalvika-and-ryten-543-m/"),
     "vlbunes": ("Visit Lofoten, Bunes beach", "https://visitlofoten.com/en/guide/bunes-beach-hiking-trail-in-lofoten/"),
     "vlmannen": ("Visit Lofoten, Mannen", "https://visitlofoten.com/en/guide/mannen-400-m/"),
     "vlfloya": ("Visit Lofoten, Fløya", "https://visitlofoten.com/en/guide/floya-and-djevelporten-590-m/"),
     "offer": ("In A Faraway Land, Offersøykammen", "https://inafarawayland.com/offersoykammen-hike-lofoten-islands/"),
     "ferry": ("Guide to Lofoten, Bodø to Moskenes ferry", "https://guidetolofoten.com/ferry-bodo-moskenes/"),
     "bus": ("Guide to Lofoten, without a car", "https://guidetolofoten.com/getting-around-lofoten-without-a-car/"),
     "rein": ("Guide to Lofoten, Reinebringen", "https://guidetolofoten.com/reinebringen-hike/"),
     "air": ("Guide to Lofoten, airports", "https://guidetolofoten.com/lofoten-airports/"),
     "boat": ("Havspor, Bodø to Svolvær", "https://havspor.no/en/reise/bodo-til-svolvaer"),
     "clim": ("Climates to Travel, Svolvær 1991 to 2020", "https://climatestotravel.com/climate/norway/svolv%C3%A6r"),
     "season": ("68 North, seasons", "https://www.68north.com/info/seasons-on-lofoten/"),
     "route": ("Visit Norway, scenic route", "https://www.visitnorway.com/places-to-go/northern-norway/scenic-route-lofoten/"),
     "camp": ("Outdoor regulation for Lofoten (PDF, Norwegian)", "https://vagan.kommune.no/_f/p1/i1e5c7579-cf06-4ecc-b8fd-de1549b42fb1/friluftsforskrift-for-lofoten.pdf"),
     "tax": ("Vesterålen Online, visitor fee (Norwegian)", "https://www.vol.no/nyheter/n/oMA0Kj/naa-faar-hele-lofoten-turistskatt-slik-blir-den-i-vaagan"),
     "troll": ("Visit Lofoten, Trollfjord cruise", "https://visitlofoten.com/en/activity/boat-trips/silent-trollfjord-cruise")}

# slug, name in menus
MENU = [("summer", "Lofoten in summer"), ("summer-tours", "Summer tours"), ("midnight-sun", "Midnight sun"), ("getting-there", "Getting there"),
        ("without-a-car", "Without a car"), ("hikes", "Hikes"), ("how-many-days", "How many days")]
NAMES = dict(MENU)
# Averages for Svolvær 1991 to 2020: low and high temperature, days with rain
WEATHER = {4: (5, 9, 15), 5: (8, 13, 14), 6: (11, 16, 14), 7: (11, 16, 16), 8: (8, 12, 18)}
MONTH = {4: ("May", "Quiet, and the islands turn green during the month. Snow stays in the mountains, and some places have not opened for the season."),
         5: ("June", "Midnight sun all month. Early June is calmer than the second half, and only a few high peaks still have snow."),
         6: ("July", "The busiest and most expensive month. Book rooms, cars and the ferry early. The midnight sun ends in the middle of the month."),
         7: ("August", "Still summer, with fewer people from the middle of the month. Real darkness, and the first northern lights, come back late in the month."),
         8: ("September", "Autumn colours, few people and dark evenings with northern lights. More rain, and some summer businesses close.")}
MORE = {4: "<p>Low trails along the coast are often free of snow by the middle of May, while higher routes can still have snow, rockfall and avalanche risk. Ask locally before you go up. Check opening dates for restaurants, museums and boat trips before you book, because many run limited hours until June.</p>",
        5: "<p>June gives you the most light of the year, and you can hike or paddle in the evening when the day visitors have gone. If you can choose, come in the first half: it is easier to find a room and a rental car. Pack for 10 degrees and wind, also in the middle of summer.</p>",
        6: "<p>Expect full parking areas in Reine and at the best-known beaches, and start hikes early or late. Some evenings are warm enough to sit outside, and some weeks are cold and wet. If you have not booked a place to stay by spring, look at Leknes, Stamsund and Ballstad as well as Reine and Svolvær.</p>"}


def sun_times(p, d):
    """Hours (Norwegian summer time, may run past 24) for solar midnight, and half the time the sun is below -0.833 and -10 degrees."""
    n = (d - date(d.year, 1, 1)).days
    b = math.radians(360 / 365 * (n - 80))
    eot = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
    mid = 26 - p["lon"] / 15 - eot / 60  # 24 + UTC+2

    def half(alt):
        la, de = math.radians(p["lat"]), math.radians(_declination(d + timedelta(days=1)))  # the night after this day
        c = (math.sin(math.radians(alt)) - math.sin(la) * math.sin(de)) / (math.cos(la) * math.cos(de))
        return 0 if c <= -1 else (math.pi - math.acos(min(1, c))) * 12 / math.pi
    ms = midnight_sun(p, d.year)
    return mid, (0 if ms[0] <= d <= ms[1] else max(half(-.833), .15)), half(-10)


def light_data(p, year=2027):
    d, out = date(year, 5, 1), []
    while d <= date(year, 9, 30):
        m, s, k = sun_times(p, d)
        out.append([round(m, 2), round(s, 2), round(k, 2)])
        d += timedelta(days=1)
    return out


def light_chart(p):
    """Day, twilight and darkness from May to September. The slider reads out one date."""
    L = light_data(p)
    X0, Y0, W, H = 66, 8, 726, 330
    x = lambda i: round(X0 + i * W / (len(L) - 1), 1)
    y = lambda t: round(Y0 + (t - 13) * H / 24, 1)

    def shape(k, col):
        runs, run = [], []
        for i, r in enumerate(L):
            if r[k] > 0:
                run.append((i, r[0], r[k]))
            elif run:
                runs.append(run); run = []
        if run: runs.append(run)
        return "".join(f'<path fill="{col}" stroke="var(--band)" stroke-width="2" d="M' + "L".join(f"{x(i)} {y(m - h)}" for i, m, h in r) + "L" + "L".join(f"{x(i)} {y(m + h)}" for i, m, h in reversed(r)) + 'Z"/>' for r in runs)
    starts = [(date(2027, m, 1) - date(2027, 5, 1)).days for m in range(5, 10)]
    ax = "".join(f'<text x="{x(s) + 4}" y="{Y0 + H + 20}">{n}</text><path d="M{x(s)} {Y0 + H}v6"/>' for s, n in zip(starts, ("May", "June", "July", "August", "September")))
    ax += "".join(f'<text x="{X0 - 8}" y="{y(t) + 4}" text-anchor="end">{t % 24:02d}:00</text>' for t in (18, 24, 30, 36))
    return (f'<div class="lt"><div class="ltl"><span><i style="background:#c98500"></i>Sun is up</span><span><i style="background:#5b78c9"></i>Twilight, too light for northern lights</span><span><i style="background:#199e70"></i>Dark enough for northern lights</span></div>'
            f'<svg id="ltc" viewBox="0 0 800 370" role="img" aria-label="Sun, twilight and darkness in Lofoten from May to September. The same facts are in the table below."><rect x="{X0}" y="{Y0}" width="{W}" height="{H}" fill="#c98500"/>{shape(1, "#5b78c9")}{shape(2, "#199e70")}<g class="ax">{ax}</g><path id="ltm" d="M0 {Y0}v{H}" stroke="#fff" stroke-width="2"/></svg>'
            f'<label for="ltr">Pick your date</label><input type="range" id="ltr" min="0" max="{len(L) - 1}" value="45"><p class="lto" id="lto" aria-live="polite"></p></div>'
            f'<script>{{const L={json.dumps(L, separators=(",", ":"))},r=document.getElementById("ltr"),o=document.getElementById("lto"),m=document.getElementById("ltm"),c=document.getElementById("ltc"),X0={X0},W={W},n=L.length-1,'
            'f=t=>{let q=Math.round((t%24)*12)*5%1440;return String(q/60|0).padStart(2,"0")+":"+String(q%60).padStart(2,"0")},'
            'u=()=>{const i=+r.value,[a,s,k]=L[i],d=new Date(Date.UTC(2027,4,1+i)).toLocaleDateString("en-GB",{day:"numeric",month:"long",timeZone:"UTC"});'
            'o.replaceChildren(Object.assign(document.createElement("b"),{textContent:d+": "}),s===0?"midnight sun. The sun is up all night, lowest around "+f(a)+". No northern lights.":"the sun sets around "+f(a-s)+" and rises around "+f(a+s)+". "+(k===0?"The night never gets dark enough for northern lights.":"Dark enough for northern lights from about "+f(a-k)+" to "+f(a+k)+", if the sky is clear."));'
            'm.setAttribute("transform","translate("+(X0+i*W/n)+" 0)")};r.oninput=u;const g=e=>{const b=c.getBoundingClientRect();r.value=Math.round(((e.clientX-b.left)/b.width*800-X0)/W*n);u()};c.onclick=g;c.onpointermove=e=>{if(e.pointerType==="mouse")g(e)};u()}</script>')


def weather_row(i):
    lo, hi, rain = WEATHER[i]
    return f"{lo} to {hi} °C", f"{rain} days with rain"


def month_table(up):
    return ('<div class="scroll"><table class="grid txt st"><tr><th>Month</th><th>Normal temperature</th><th>Rain</th><th>What to expect</th></tr>'
            + "".join(f'<tr><td><a href="{up}{MONTH[i][0].lower()}/">{MONTH[i][0]}</a></td><td>{weather_row(i)[0]}</td><td>{weather_row(i)[1]}</td><td>{MONTH[i][1]}</td></tr>' for i in range(4, 9))
            + '</table></div><p class="note">Average low and high, and days with rain, in Svolvær 1991 to 2020.</p>')


def links(cur, up):
    return '<div class="links">' + "".join(f'<a href="{up}{s}/">{n}</a>' for s, n in MENU if s != cur) + "</div>"


def src(*keys):
    return f'<p class="note">{CHECKED} Times, prices and rules can change, so check with the operator before you travel. Sources: ' + ", ".join(f'<a href="{S[k][1]}">{S[k][0]}</a>' for k in keys) + ".</p>"


def write(page, cards, gyg, faq, p, fc):
    """Writes the pages and returns their addresses."""
    ms = midnight_sun(p)
    sun = f"{ms[0].day} {ms[0]:%B} to {ms[1].day} {ms[1]:%B}"
    out = []

    def put(slug, title, desc, h1, short, body, qs, sources, tours="Tours that fit a summer trip", first=False):
        tb = f'<section id="tours" class="alt"><div class="w"><h2>{tours}</h2><p class="k">Popular tours in Lofoten with prices and reviews. Check the dates, since many only run part of the summer.</p>{cards(p)}</div></section>'
        crumb = '<a href="../../">Home</a> · <a href="../">Lofoten</a>' + ("" if slug == "summer" else ' · <a href="../summer/">Summer</a>')
        html = (f'<div class="hero sol{"" if slug == "summer" else " sm"}">{HERO}<div class="w t"><p class="k crumb">{crumb}</p><h1>{h1}</h1>'
                + ('<div class="ctas"><a class="btn" href="#tours">See summer tours</a><a class="btn s" href="#light">What is the light like on my dates?</a></div>' if slug == "summer" else "") + '</div></div>'
                f'<section><div class="w prose"><div class="take" style="margin-top:0"><p style="margin:0"><b>Short answer:</b> {short}</p></div>{"" if first else body}</div></section>'
                + tb + (f'<section><div class="w prose">{body}</div></section>' if first else "")
                + f'<section{"" if not first else " class=alt"}><div class="w prose"><h2>Questions visitors ask</h2>{faq(qs)}<h2>More about Lofoten in summer</h2>{links(slug, "../")}{src(*sources)}</div></section>')
        page(f"lofoten/{slug}/", title, desc, html, 2, fc, place=p, summer=True)
        out.append(f"lofoten/{slug}/")

    put("summer", "Lofoten in summer: when to go and what to do", "When to visit Lofoten between May and September: light, weather and crowds month by month, what to do, and how to get around.",
        "Lofoten in summer",
        f"Come in the first half of June for midnight sun without the biggest crowds, or from late August if you want mild days and a chance of northern lights. The midnight sun lasts from about {sun}. Stay five days if you can.",
        f'<h2 id="light">What is the light like on your dates?</h2><p>Drag the slider, or point at the chart. Each column is one night.</p>{light_chart(p)}'
        '<p class="note">Our own calculation for Svolvær with a flat horizon. Mountains can hide the sun earlier. Norwegian summer time.</p>'
        f'<h2>Month by month</h2>{month_table("../")}'
        '<h2>What to do</h2><ul><li><b>Go out on the water.</b> Trollfjord, sea eagles and kayaking are the classics. <a href="../summer-tours/">Which tour should you pick?</a></li>'
        '<li><b>Stay up late.</b> The beaches on the north side face the midnight sun. <a href="../midnight-sun/">Best places to see it</a></li>'
        '<li><b>Walk up to a view.</b> There are good hikes from about two hours. <a href="../hikes/">Eight hikes compared</a></li>'
        '<li><b>Drive the E10 slowly.</b> Henningsvær, Nusfjord, Reine and Å are all on or near the same road. <a href="../how-many-days/">Plans for 3, 5 and 7 days</a></li></ul>'
        '<h2>Good to know before you book</h2><ul><li><b>Rooms fill up.</b> In July almost everything is taken, so book early.</li>'
        '<li><b>Visitor fee.</b> From 1 January 2027 the municipality of Vågan, which includes Svolvær and Henningsvær, adds 3 percent to the price of a night. Nights in your own tent or motorhome are exempt. The other Lofoten municipalities have been approved to do the same, but we found no start dates.</li>'
        '<li><b>Camping.</b> Keep at least 150 metres from houses and cabins. Tents are banned in some popular places, such as Reine and the top of Reinebringen, and Haukland has its own marked camping area. Follow the signs.</li></ul>',
        [("What is the best month to visit Lofoten in summer?", "Early June is a good choice: midnight sun, green hills and fewer people than in July. Late August and September are quieter and bring back dark nights."),
         ("Can you see the northern lights in Lofoten in summer?", "Not in May, June or July, because the nights are too light. The first dark nights come back in late August."),
         ("How warm is Lofoten in July?", "Normal temperatures in Svolvær are between 11 and 16 °C. Bring a warm layer and a windproof jacket.")],
        ("clim", "season", "tax", "camp", "route"))

    def typ(t, d, who, q):
        return f'<tr><td><b>{t}</b></td><td>{d}</td><td>{who}</td><td><a href="{e(gyg(q))}" rel="sponsored noopener" target="_blank">See tours</a></td></tr>'
    put("summer-tours", "Lofoten summer tours: which one should you pick?", "Trollfjord cruise, sea eagle safari, midnight sun kayaking or a guided hike? How Lofoten's summer tours differ, who they suit and where to book.",
        "Lofoten summer tours",
        "If you only book one, take a boat trip to Trollfjord from Svolvær. Pick the large, quiet boat for comfort or a RIB for speed. If the sky is clear in June or early July, an evening kayak trip in the midnight sun is the one to remember.",
        '<h2>Compare the tours</h2><div class="scroll"><table class="grid txt st"><tr><th>Tour</th><th>What it is like</th><th>Best for</th><th></th></tr>'
        + typ("Trollfjord by large boat", "About 3 hours from Svolvær. You can sit inside, and eagles often follow the boat.", "Families, photographers, rainy days", "Lofoten Trollfjord cruise")
        + typ("RIB and sea eagles", "An open rubber boat: faster, closer to the water and wetter. You get an overall to wear.", "Those who want speed", "Lofoten RIB sea eagle safari")
        + typ("Midnight sun kayaking", "A calm evening on the water with a guide. Usually no experience needed, but check the tour.", "Late May to mid July", "Lofoten midnight sun kayak")
        + typ("Guided hike", "A guide chooses the route after the weather and your fitness, and some go at night.", "First-time hikers", "Lofoten guided hike")
        + typ("Sightseeing by bus or minibus", "Villages, beaches and viewpoints in one day without driving.", "Visitors without a car", "Lofoten sightseeing tour")
        + '</table></div><h2>How to choose</h2><ul><li><b>Check where it starts.</b> Most boat trips leave from Svolvær. Reine is about 125 km away, so allow 2.5 to 3 hours to drive.</li>'
        '<li><b>Put it early in the trip.</b> Boats stay in the harbour when the wind is strong. If you book for the first days, you have time to move it.</li>'
        '<li><b>Book ahead in July.</b> In May and September you can often wait for the weather forecast.</li><li><b>Read the cancellation rules.</b> Free cancellation is worth paying a little extra for here.</li></ul>'
        '<p>Looking for whales? Summer whale tours go from Andenes in Vesterålen, several hours north of Svolvær. Set aside a full day, or spend a night there.</p>',
        [("Is the Trollfjord cruise worth it?", "Yes, if you have not been on a narrow fjord before. The mountains rise straight from the water, and you have a good chance of seeing sea eagles."),
         ("Do I need to book Lofoten tours in advance?", "In July, yes. In early June and late August a few days ahead is often enough, but the most popular evening trips have few places.")],
        ("troll", "vl"), tours="Tours you can book", first=True)

    spots = [("Laukvik, Austvågøya", "24 May to 20 July", "Fishing village north of Svolvær. Walk along the shore or the pier."),
             ("Hov, Gimsøya", "25 May to 19 July", "Beaches right by the road. Hoven (368 m) is a fairly short climb."),
             ("Eggum, Vestvågøya", "25 May to 19 July", "Drive to the end of the road. Easy path along the coast."),
             ("Unstad, Vestvågøya", "25 May to 19 July", "Surfing beach between two mountains."),
             ("Skagsanden, Flakstadøya", "26 May to 18 July", "Wide beach close to the E10."),
             ("Kvalvika, Moskenesøya", "27 May to 17 July", "Beach you have to walk to. Very popular."),
             ("Bunes beach, Moskenesøya", "28 May to 16 July", "Boat from Reine, then a walk. Plan to stay the night if you want the midnight sun.")]
    put("midnight-sun", "Midnight sun in Lofoten: dates and best places to see it", f"The midnight sun in Lofoten lasts from about {sun}. Dates place by place, beaches that face north, and how to plan the evening.",
        "Midnight sun in Lofoten",
        f"From about {sun}. Go to the north side of the islands, where beaches such as Gimsøya, Eggum and Unstad face the open sea. In Svolvær, Henningsvær and Reine, mountains block the view.",
        '<h2>Dates and places</h2><div class="scroll"><table class="grid txt st"><tr><th>Place</th><th>Midnight sun</th><th>Good to know</th></tr>' + "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in spots)
        + '</table></div><p class="note">Dates from Visit Lofoten. They can move by a day from year to year.</p>'
        '<h2>Plan the evening</h2><ul><li><b>Be there from about 23:00.</b> The sun is at its lowest around 01:00, because of summer time. The hours around it give the warmest light.</li>'
        '<li><b>Check the clouds to the north.</b> A low bank of cloud over the sea hides the sun even if the sky above you is clear.</li>'
        '<li><b>Dress for autumn.</b> It can be 8 degrees and windy on the beach at midnight.</li>'
        '<li><b>Have your own transport.</b> Buses do not run to these places at night. Without a car, book an evening tour.</li><li><b>Park only where it is allowed,</b> and keep the noise down. People live here.</li></ul>'
        '<h2>Outside the dates</h2><p>For about two weeks before and after, the sun only dips just below the horizon, and the sky stays orange and pink for hours. That is often just as beautiful. <a href="../summer/#light">See the light on your dates</a>.</p>',
        [("When is the midnight sun in Lofoten?", f"From about {sun} with an open view to the north. The dates vary by a few days between the islands."),
         ("Can you see the midnight sun from Reine?", "Not from the village, because the mountains are in the way. Walk or take the boat to the outer side, or drive to Skagsanden."),
         ("What time is the sun lowest?", "Around 01:00, not midnight, because Norway uses summer time and Lofoten lies west in its time zone.")],
        ("vlsun", "bus"), tours="Midnight sun tours and other trips")

    put("getting-there", "How to get to Lofoten: flights, ferry, boat and road", "Four ways to get to Lofoten in summer: small planes to Svolvær and Leknes, the Bodø ferry, the express boat, or Evenes airport and the E10.",
        "How to get to Lofoten",
        "With a rental car, fly to Evenes and drive about three hours. Without a car, fly to Bodø and take the ferry, the express boat or a small plane. Those heading for Reine save a lot of driving with the Bodø to Moskenes ferry.",
        '<h2>Compare the routes</h2><div class="scroll"><table class="grid txt st"><tr><th>Route</th><th>Time</th><th>Choose it if</th></tr>'
        '<tr><td><b>Fly to Evenes, then drive</b></td><td>About 165 km and 3 hours to Svolvær, 5 hours to Reine</td><td>You want a car. Flights from Oslo all year, and from several European cities in summer.</td></tr>'
        '<tr><td><b>Fly to Evenes, then bus</b></td><td>About 3 hours to Svolvær</td><td>You stay in or near Svolvær. Check that the last bus fits your flight.</td></tr>'
        '<tr><td><b>Ferry Bodø to Moskenes</b></td><td>3 to 4 hours</td><td>You are going to Reine, or bring a car from the south.</td></tr>'
        '<tr><td><b>Express boat Bodø to Svolvær</b></td><td>About 3.5 hours</td><td>You travel without a car. It does not take cars.</td></tr>'
        '<tr><td><b>Small plane to Svolvær or Leknes</b></td><td>Short flight from Bodø</td><td>You are short of time. Few seats and light luggage.</td></tr></table></div>'
        '<h2>The Bodø to Moskenes ferry</h2><ul><li>Travellers on foot and by bike go free. A car up to 6 metres cost 605 kroner plus 130 kroner for a reservation in December 2026.</li>'
        '<li>Reserve a place for the car in summer. You must book before 20:00 the day before and be there 45 minutes before departure.</li>'
        '<li>Some departures go by Værøy or Røst and take 7 hours or more. Look for the direct ones.</li><li>The crossing is over open sea. Take seasickness tablets before you board if you need them.</li>'
        '<li>Buses do not always meet the ferry in Moskenes. Book a taxi or a lift in advance if you arrive on foot.</li></ul><p>The summer 2027 timetable was not out when we checked.</p>'
        '<h2>By car</h2><p>There is no ferry on the E10 from Evenes: bridges and tunnels connect the main islands all the way to Å. From Tromsø, count on a full day. The route by Senja and Andøya is beautiful, but one of its ferries only runs in summer.</p>',
        [("Can you fly directly to Lofoten?", "Small planes fly to Svolvær and Leknes, mainly from Bodø. In recent summers there have also been direct flights from Oslo to Lofoten. Larger planes land at Evenes and Bodø."),
         ("Is the ferry from Bodø to Lofoten free?", "For people on foot and cyclists, yes. Cars pay. You can pay a small fee to reserve a place."),
         ("Do I need a car in Lofoten?", "It makes the trip much easier, but you can manage without one if you choose your base well.")],
        ("ferry", "boat", "air", "vlfly", "bus"))

    put("without-a-car", "Lofoten without a car: buses, bases and tours", "Yes, you can visit Lofoten without a car. Which bus goes where, the best places to stay, what you can walk to, and what you need a tour for.",
        "Lofoten without a car",
        "Yes, it works, if you stay in one or two places and accept a few waits. Stay in Svolvær for boat trips and buses, and in Reine for hikes and the fjord boat. Use tours for the beaches and the midnight sun.",
        '<h2>Where to stay</h2><ul><li><b>Svolvær</b> is the easiest. The express boat and airport bus stop here, most boat trips start here, and the hikes to Tjeldbergtind and Fløya start from town. Buses run to Kabelvåg and Henningsvær.</li>'
        '<li><b>Reine</b> puts you close to Reinebringen and the boat to Bunes beach. The bus stops here, and the Bodø ferry lands a few kilometres away in Moskenes.</li>'
        '<li><b>Leknes</b> is less charming, but it is where the bus lines meet, and a summer bus runs to Haukland and Uttakleiv beaches.</li></ul>'
        '<h2>Which bus goes where?</h2><div class="scroll"><table class="grid txt st"><tr><th>Line</th><th>Route</th><th>Good to know</th></tr>'
        '<tr><td><b>300</b></td><td>Narvik, Evenes airport, Svolvær, Leknes, Å</td><td>About twice a day, all year</td></tr><tr><td><b>741</b></td><td>Svolvær to Leknes</td><td>Few buses at weekends</td></tr>'
        '<tr><td><b>742</b></td><td>Leknes to Å, through Reine</td><td>Few buses at weekends</td></tr><tr><td><b>743</b></td><td>Svolvær, Kabelvåg, Henningsvær</td><td>Several a day, also at weekends</td></tr>'
        '<tr><td><b>765</b></td><td>Leknes to Haukland and Uttakleiv</td><td>Summer only, two trips a day, last listed from 21 June to 22 August</td></tr></table></div>'
        '<p>Buy tickets in the Reis app. It costs 20 kroner more to pay by card on the bus. If you plan many trips, look at the 7-day Travel Pass Nordland, which covers buses and express boats.</p>'
        '<h2>What is hard without a car</h2><p>Eggum, Unstad and Nusfjord have only school buses or none at all. For Kvalvika and Ryten, the nearest stop is 4 to 5.5 km from the trail. No buses go to the midnight sun beaches at night. A day tour or a rental car for one or two days solves most of it.</p>'
        '<h2>A plan for five days</h2><ol><li>Express boat from Bodø to Svolvær.</li><li>Trollfjord by boat, then Henningsvær by bus.</li><li>Hike above Svolvær in the morning, bus to Reine in the afternoon.</li><li>Boat from Reine and the walk to Bunes beach.</li><li>Reinebringen early, then the ferry from Moskenes to Bodø.</li></ol><p class="note">Check that the bus and ferry run on your days before you book rooms.</p>',
        [("Can you get around Lofoten by bus?", "Yes, between the main villages. Buses run from Svolvær to Å with a change in Leknes, or directly on line 300. There are few departures, so plan the day around them."),
         ("Is Svolvær or Reine better without a car?", "Svolvær for tours, restaurants and connections. Reine for scenery and hiking from the door. With four nights or more, stay in both.")],
        ("bus", "boat", "vlbunes", "ferry"), tours="Tours that solve the transport")

    hk = [("Tjeldbergtind", "367 m", "2 hours", "Medium, steep at the end", "From Svolvær, no car needed"),
          ("Hoven", "368 m", "2.5 hours", "Medium", "Gimsøya, car needed"),
          ("Mannen", "400 m", "2 to 3 hours", "Medium, exposed near the top", "Haukland beach, summer bus"),
          ("Bunes beach", "80 m", "2 to 4 hours plus boat", "Easy", "Boat from Reine to Vindstad"),
          ("Reinebringen", "448 m", "2 to 3 hours", "About 2,000 stone steps", "Reine, bus stop about 1.5 km away"),
          ("Offersøykammen", "430 m", "3 to 3.5 hours", "Medium", "By the E10 west of Leknes"),
          ("Kvalvika and Ryten", "543 m", "3 to 5 hours", "Medium to demanding", "Near Fredvang, car is easiest"),
          ("Fløya and Djevelporten", "590 m", "About 4 hours", "Demanding, steep drops", "From Svolvær, no car needed")]
    put("hikes", "Lofoten hikes: 8 summer walks compared by time and effort", "Reinebringen, Ryten, Mannen and five more Lofoten hikes side by side: height, time, difficulty, where they start and which you can reach without a car.",
        "Lofoten hikes compared",
        "Short of time? Walk Tjeldbergtind from Svolvær or Reinebringen from Reine. Want a beach and little climbing? Bunes. Want the big view for a full half day? Ryten and Kvalvika.",
        '<h2>Eight hikes side by side</h2><div class="scroll"><table class="grid txt st"><tr><th>Hike</th><th>Height</th><th>Time, there and back</th><th>Difficulty</th><th>Start</th></tr>' + "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{d}</td><td>{f}</td></tr>" for a, b, c, d, f in hk) + "</table></div>"
        '<h2>Reinebringen: what to know</h2><ul><li>The stone stairs closed for winter on 11 November 2026 and are expected to open again in spring. Look up the status before you go.</li><li>You cannot leave the car by the road in Reine. Use the marked parking areas. Steffenakken is free for up to four hours.</li><li>There is no railing at the top, and the steps are slippery when wet. Turn around in strong wind.</li><li>Go before 8 in the morning or after 8 in the evening in July. It is light anyway.</li></ul>'
        '<h2>Ryten and Kvalvika</h2><p>The trails were being rebuilt in summer 2026, with some days closed. Check if the work is finished. The cliff at the top of Ryten is higher and steeper than it looks in photos.</p>'
        '<h2>When can you hike?</h2><p>Low coastal trails are often clear of snow from the middle of May. June to September is the normal season for the hikes here. In May, ask locally about snow before you go above the tree line.</p>'
        '<h2>What to bring</h2><p>Shoes with a good grip, a windproof jacket, a warm layer, water and food. The weather can turn in half an hour. Check the forecast on <a href="https://www.yr.no/en">yr.no</a> for the mountain, not just for the village.</p>',
        [("How hard is Reinebringen?", "The route is easy to follow, but it is about 2,000 steep steps and 448 metres of height. Most people need 2 to 3 hours there and back."),
         ("Which Lofoten hike is best for the midnight sun?", "Hoven on Gimsøya and Ryten both have an open view to the north. On a calm evening they are hard to beat."),
         ("Can children hike in Lofoten?", "Yes. Bunes beach is a good choice, and families also walk up Hoven. Avoid Reinebringen and Djevelporten with small children because of the drops.")],
        ("vlhike", "rein", "vlryten", "vlmannen", "vlbunes", "vlfloya", "offer", "season"), tours="Guided hikes and other trips")

    put("how-many-days", "How many days in Lofoten? Plans for 3, 5 and 7 days", "Three days is enough for the highlights, five is better. Simple day-by-day plans for Lofoten in summer, with driving distances and where to stay.",
        "How many days do you need in Lofoten?",
        "Five days suits most first visits. Three is enough for the highlights if the weather is kind. With seven you can wait out a rainy day and still see it all. Count full days on the islands, not travel days.",
        '<h2>3 days: the highlights</h2><ol><li><b>Svolvær and Henningsvær.</b> Trollfjord by boat, dinner in Henningsvær.</li><li><b>The beaches.</b> Drive west by Haukland and Uttakleiv, stop in Nusfjord, sleep near Reine.</li><li><b>Reine and Å.</b> Reinebringen early, then the fishing villages.</li></ol>'
        '<h2>5 days: our pick</h2><ol><li><b>Svolvær.</b> Short hike to Tjeldbergtind.</li><li><b>Trollfjord and Henningsvær.</b></li><li><b>The north side.</b> Gimsøya, Eggum or Unstad, and the midnight sun.</li><li><b>Haukland, Nusfjord and Ramberg.</b> Sleep near Reine.</li><li><b>Reine.</b> Reinebringen, or the boat to Bunes beach.</li></ol>'
        '<h2>7 days: room for weather</h2><p>Take the five-day plan and add a day for Ryten and Kvalvika and one with nothing planned. Use the free day when the sun comes out.</p>'
        '<h2>Where to stay</h2><p>Split the nights between the east and the west, so you drive less. Svolvær, Kabelvåg and Henningsvær are in the east. Reine, Hamnøy and Å are in the west. Leknes and Ballstad lie in the middle and work well if you want one base. Cabins on the waterfront, called rorbuer, are the local classic and sell out first.</p>'
        '<h2>Distances</h2><p>Svolvær to Reine is about 125 km. Allow 2.5 to 3 hours without long stops: the road is narrow, and you will want to stop. Evenes airport to Reine is about 284 km and 5 hours, so do not plan that after a late flight.</p>',
        [("Is 3 days enough for Lofoten?", "Enough for the best-known places, but one day of bad weather takes a third of the trip. Five days is safer."),
         ("Is 7 days too long in Lofoten?", "No. It gives you time for hikes, a boat trip and a rest day, and you can choose the best weather for each."),
         ("Where should I stay in Lofoten?", "One base in the east, such as Svolvær, and one in the west, near Reine. With only one base, choose around Leknes.")],
        ("route", "air", "vlhike"))
    return out
