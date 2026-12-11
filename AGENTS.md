# AGENTS.md

PropStory: enter an address, get that property's climate history (snow, wind, temperature, records) from NSF NCAR GDEX ERA5. A static web app fed by per-cell JSON and a small ARCO Zarr store, both precomputed from GDEX in GitHub Actions.

Project status, goals and the open to-do list live in [IDEA.md](IDEA.md). The IdeaBRD tracker app reads and writes that file, so keep its YAML frontmatter (`status`, `progress`) and the `## Todos` checkbox list format intact when you edit it, and tick or add to-dos there when your change completes or creates one.

## Stack

- Front end: static `web/` (vanilla JS `app.js`, `index.html`, PWA manifest); zarrita from a CDN for live ARCO reads; Nominatim geocoding and Esri imagery called from the browser
- Data pipeline: Python 3.11 package `propstory/` (numpy, pandas, xarray, zarr, dask, fsspec, pelicanfs) reading GDEX ERA5 `d633000` (and CONUS404 `d559000`) over OSDF/Pelican
- Tests/probes: Node 20 + Playwright scripts in `web/test/`, installed ad hoc in CI (no `package.json` in the repo)
- Serving: GitHub Pages, and an nginx:1.27-alpine image for Kubernetes

## Layout

- `web/` – the app. `data/<lat>_<lon>.json` precomputed cells + `data/index.json`; `arco/era5_co_daily.zarr` + `arco/index.json` (Colorado 39–41N, 107–105W, time-contiguous); `icons/`; `test/*.mjs`
- `propstory/build_cache.py` – GDEX -> daily + monthly climatology + records -> `web/data/<cell>.json`, updates `index.json`; skips existing cells unless `FORCE=1`
- `propstory/build_arco.py` – reads a bbox once and rewrites it time-contiguous to `web/arco/`
- `propstory/build_era5.py` – standalone ERA5 report (CSV/PNG) to `artifacts/`
- `propstory/gdex.py` – GDEX access recipe (ERA5 per-variable Zarr, CONUS404, retries); `gdex_probe.py` – access probe
- `propstory/cli.py` (`python -m propstory`), `conus404.py`, `climatology.py`, `report.py`, `geocode.py`, `demo.py` – CONUS404 report CLI with an offline synthetic demo
- `deploy/` – `k8s.yaml` (Deployment/Service/Ingress), `nginx.conf`, `README.md`
- `tools/make_logo.py` – renders every icon, `web/icons/logo.svg` and `idea_logo.png` (Pillow)
- `reports/` – property write-ups; `reports/_*.md` is gitignored
- `.github/workflows/` – 13 workflows; see Build/Test/Deploy

## Setup

```bash
pip install -r requirements.txt
```

CI installs its own list instead (`numpy pandas xarray zarr "dask[array]" fsspec aiohttp pelicanfs`, plus `matplotlib h5netcdf h5py requests` for `build_era5`/probes); `requirements.txt` lacks `dask`, `fsspec`, `aiohttp` and `matplotlib`. Playwright: `npm init -y && npm i playwright && npx playwright install --with-deps chromium`.

## Build

Data builds read GDEX and are configured by env vars (defaults in each module):

```bash
PROP_LAT=40.06 PROP_LON=-106.39 START_WY=2021 END_WY=2025 OUT_DIR=web/data python -m propstory.build_cache
ARCO_LAT_MIN=39.0 ARCO_LAT_MAX=41.0 ARCO_LON_MIN=-107.0 ARCO_LON_MAX=-105.0 START_WY=2021 END_WY=2025 OUT_DIR=web/arco python -m propstory.build_arco
PROP_LAT=... PROP_LON=... START_WY=1991 END_WY=2025 OUT_DIR=artifacts python -m propstory.build_era5   # YEAR_BUDGET_S caps per-year time
python -m propstory analyze --lat 40.06 --lon -106.39 --dry-run   # also: --address, --backend osdf|hytest, --store, --out
python -m propstory demo --out reports/_demo.md                   # synthetic data, no network
```

Container: `docker build .` copies `web/` (cells baked in) and `deploy/nginx.conf`; `.dockerignore` excludes the Python package and reports.

## Test

No unit tests. Checks are headless-browser scripts run in CI:

- `pipeline.yml` (push to `claude/**` touching builder/web/test paths, or dispatch): build a cell, serve `web/` with `python3 -m http.server 8080`, run `node web/test/smoke.mjs` (`BASE_URL`, `YEARS`, `TIMEOUT_MS`), commit the cell to the branch
- `web-test.yml` (manual): smoke test against live GDEX via zarrita
- `pages-check.yml`: `web/test/live.mjs` against the deployed Pages URL (`SITE_URL`)
- Probes: `gdex-cors.yml`, `gdex-headers.yml`, `pelican-direct.yml`, `pelican-timing.yml`, `gdex-probe.yml`

Offline sanity check: `python -m propstory demo`.

## Run locally

```bash
python -m http.server 8080 --directory web   # http://localhost:8080
```

Precomputed and in-ARCO cells work without GDEX; other addresses fall back to the `[cell-request]` issue flow.

## Deploy

- GitHub Pages: `pages.yml` publishes `web/` on push to `main` or `claude/**` touching `web/**`. Pages must be enabled once by hand (Source: GitHub Actions).
- On-demand cells: `cell-request.yml` runs on issues titled `[cell-request]` with `lat:`/`lon:` lines, builds the cell, pushes to `main`, closes the issue, and deploys Pages in the same run (a `GITHUB_TOKEN` push does not trigger `pages.yml`).
- ARCO store: `arco-build.yml` (dispatch with bbox inputs, or push to `main` touching `build_arco.py`) commits `web/arco/` to `main`.
- Kubernetes: `docker.yml` pushes `ghcr.io/gin-g/propstory-ui:latest` and `:<sha>` on push to `claude/**` touching `web/**`, `Dockerfile`, `deploy/nginx.conf` (not on `main`). Apply with `kubectl apply -f deploy/k8s.yaml` (namespace `propstory`, host `propstory.nickknows.net`, `letsencrypt-prod` issuer, optional `ghcr` pull secret); roll with `kubectl -n propstory rollout restart deployment/propstory-ui`. No ArgoCD manifest in this repo; public deployment is not verified yet (IDEA.md).

## Conventions

- Cell key = coordinates snapped to the 0.25° ERA5 grid, formatted `%.2f_%.2f` (lon in -180..180). JSON schema id `propstory/era5-cell/v1`.
- GDEX is the only source for climate numbers. Keep that provenance; geocoding and imagery are the only other external calls.
- CI commits data back itself (`data: ...` messages). Pull before editing `web/data` or `web/arco`.
- Logo/icons are generated: edit `tools/make_logo.py` and run `python tools/make_logo.py`, don't hand-edit PNGs.

## Gotchas

- GDEX's `osdf-data.gdex.ucar.edu` nginx alias drops CORS on its 301, so browsers can't read it; the Pelican director (`osdf-director.osg-htc.org`) does send CORS. GDEX reads otherwise happen server-side in CI.
- ERA5 stores are area-chunked (~12 MB per chunk); live point histories pull gigabytes. That is why the precompute/ARCO layer exists. CONUS404 NetCDF is stored contiguous, which makes per-cell caching impractical too.
- `gdex_probe.py`/`gdex-probe.yml` note that the dev sandbox can't reach GDEX hosts. Expect data builds to work only in CI or with open egress.
- `deploy/k8s.yaml` pins `:latest`; use the SHA tag for reproducible rollouts.
- ERA5 0.25° (~31 km) under-represents ridgetop wind and snow.

## Other docs

- [README.md](README.md) – architecture, CORS and chunk-geometry findings, cell schema, open items
- [deploy/README.md](deploy/README.md) – Kubernetes deploy steps
- [reports/](reports/) – property reports (`EXAMPLE-demo-synthetic.md` is fabricated data)
- [IDEA.md](IDEA.md) – status and to-dos
