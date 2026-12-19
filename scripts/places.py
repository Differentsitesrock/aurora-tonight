PLACES = [
    {"slug": "tromso", "name": "Tromsø", "lat": 69.65, "lon": 18.96,
     "intro": "Tromsø is the biggest town in Northern Norway and the busiest base for aurora trips. The town centre is bright, so head out to darker spots such as Kvaløya or Ersfjordbotn, or join a tour that drives to wherever the sky is clear."},
    {"slug": "alta", "name": "Alta", "lat": 69.97, "lon": 23.27,
     "intro": "Alta calls itself the town of the northern lights. It lies further from the open sea than Tromsø and Lofoten, so the weather is often drier and the skies clearer. The world's first aurora observatory was built on the mountain Haldde nearby in 1899."},
    {"slug": "lofoten", "name": "Lofoten", "lat": 68.23, "lon": 14.57,
     "intro": "Lofoten gives you aurora over sharp peaks, beaches and fishing villages. The islands sit out in the sea, so the weather changes fast. Check the cloud cover close to departure and be ready to move between the north and south side of the islands."},
    {"slug": "senja", "name": "Senja", "lat": 69.3, "lon": 17.4,
     "intro": "Senja is Norway's second largest island, quiet and dark with dramatic fjords on the outer coast. It is a good choice if you want aurora without crowds, but you need a car or a guided trip."},
    {"slug": "lyngen", "name": "Lyngen", "lat": 69.58, "lon": 20.2,
     "intro": "The Lyngen Alps rise straight from the fjord east of Tromsø. Very little light pollution and wide views to the north make it a favourite for aurora photographers."},
    {"slug": "narvik", "name": "Narvik", "lat": 68.44, "lon": 17.43,
     "intro": "Narvik sits between mountains and fjord, close to the Swedish border. When the coast is cloudy, the inland side towards Sweden is sometimes clearer, so it is worth checking both."},
    {"slug": "kirkenes", "name": "Kirkenes", "lat": 69.73, "lon": 30.05,
     "intro": "Kirkenes lies far east, near the Russian and Finnish borders. Winters are cold and often dry, with good chances of clear skies, and many trips combine aurora with snowmobile or husky rides."},
    {"slug": "bodo", "name": "Bodø", "lat": 67.28, "lon": 14.4,
     "intro": "Bodø is the gateway to Lofoten and sits a little further south than the other places here, so it needs slightly stronger activity. On a good night the aurora is easy to see from the coast just outside town."},
]

# Affiliate ids go here once the partner programs are approved. Empty means plain links.
AFFILIATE = {"getyourguide": "LNJPLGB", "viator": "P00339132", "booking": ""}


def tour_links(p):
    q = f"northern lights {p['name']}"
    gyg = "https://www.getyourguide.com/s/?q=" + q.replace(" ", "+") + (f"&partner_id={AFFILIATE['getyourguide']}" if AFFILIATE["getyourguide"] else "")
    via = "https://www.viator.com/searchResults/all?text=" + q.replace(" ", "%20") + (f"&pid={AFFILIATE['viator']}&mcid=42383&medium=link" if AFFILIATE["viator"] else "")
    bk = "https://www.booking.com/searchresults.html?ss=" + p["name"] + (f"&aid={AFFILIATE['booking']}" if AFFILIATE["booking"] else "")
    return [("GetYourGuide", "Aurora tours from " + p["name"], gyg),
            ("Viator", "More aurora tours and chases", via),
            ("Booking.com", "Places to stay in " + p["name"], bk)]
