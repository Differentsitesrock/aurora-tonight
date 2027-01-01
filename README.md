# Aurora Tonight Norway

Static site showing tonight's northern lights chances in Northern Norway (NOAA Kp forecast + MET Norway cloud cover).

- `scripts/build.py` fetches data and writes the site to `dist/`. Scheduled hourly in GitHub Actions (GitHub runs it every 4–10 hours in practice) and deploys to GitHub Pages.
- Offline test: `python3 tests/make_fixtures.py && FIXTURES=tests/fixtures python3 scripts/build.py`
- Check the built site: `python3 tests/check_site.py` (links, partner ids, summer pages, midnight sun dates).
- `data/climate.json` is made by hand with `tools/cloud_history.py` (NASA POWER). Facts such as midnight sun and darkness: `scripts/climate.py`.
- Places outside Norway have `country` and `tz` in `scripts/places.py`. They get their own pages but are kept out of the Norwegian grid, map and hotel boxes.
- Lofoten in summer (7 pages under `/lofoten/`, plus the text on the Lofoten pages for May, June and July): `scripts/lofoten.py`. Update dated facts (ferry, buses, visitor fee, Reinebringen) each spring.
- Places and affiliate ids: `scripts/places.py`. Guides: `scripts/guides.py`. Styles: `static/style.css`.
- Set repository variable `SITE_URL` (e.g. `https://example.com`) to enable canonical links, sitemap and custom domain.
