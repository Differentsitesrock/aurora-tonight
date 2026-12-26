# Aurora Tonight Norway

Static site showing tonight's northern lights chances in Northern Norway (NOAA Kp forecast + MET Norway cloud cover).

- `scripts/build.py` fetches data and writes the site to `dist/`. Scheduled hourly in GitHub Actions (GitHub runs it every 4–10 hours in practice) and deploys to GitHub Pages.
- Offline test: `python3 tests/make_fixtures.py && FIXTURES=tests/fixtures python3 scripts/build.py`
- Places and affiliate ids: `scripts/places.py`. Guides: `scripts/guides.py`. Styles: `static/style.css`.
- Set repository variable `SITE_URL` (e.g. `https://example.com`) to enable canonical links, sitemap and custom domain.
