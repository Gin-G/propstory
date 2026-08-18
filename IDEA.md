---
status: active
progress: 65
---

# PropStory

<!--
IdeaBRD parses this file. It is the source of truth for this idea's tile:
the app re-reads it on every open and commits its own edits back here, so
the shape below matters more than it looks. Anything the parser
(backend/app/ideafile.py) can't read is dropped silently.

  frontmatter  status: one of idea, active, paused, done. progress: 0-100.
               Any other key is ignored.
  # heading    The idea title (first H1).
  prose        Everything outside the Todos section becomes the tile's
               notes, shown on the board — so keep it short. Documentation
               written here is published, not filed away.
  ## Todos     That heading exactly (or "## To-Dos"); "## ToDo", "## TODO"
               and "## Tasks" do not match and the whole list is lost.
               Inside it, only "- [ ] open" / "- [x] done" lines survive:
               sub-headings and blank-line grouping are discarded, and a
               wrapped item is cut at the line break, so keep each to-do on
               one line. The next "## " heading ends the list.
  (#12)        A to-do ending in an issue reference is backed by that issue
               in this repo. The issue wins: its title becomes the to-do's
               text and its open/closed state the checkbox, both here and on
               the board. Ticking the box in the app closes the issue.

Working in this repo? This file is the to-do list — use it rather than
starting a parallel one. Tick items off as you finish them, add new ones as
you find them, and keep status/progress honest: a TODO.md, a plan in a chat
window or a checklist in a commit message is invisible to everyone reading
the board. For work worth assigning, discussing, or writing up at length,
open a real issue and append its "(#12)" to the line — the item is then
tracked by number instead of text, and the issue holds the detail this file
has no room for (prose here is published to the board, not filed away).

To-dos without an issue are matched to the board by exact text, so rewording
one replaces it rather than editing it in place — expect a checked item to
come back unchecked if you reword it. Issue-backed to-dos are matched by
number instead, so keep the "(#12)" and reword freely; drop the reference and
the item becomes an ordinary to-do again (the issue itself is left alone).

HTML comments are stripped on read, so this block never reaches the board.
-->

Enter an address, get that property's climate history — snow, wind, temperature,
records — built from NSF NCAR's Geoscience Data Exchange (GDEX, ERA5 reanalysis).
It started as one question about a ridgetop lot near Kremmling, CO: does it hold
enough snow to ski out the back yard?

Working today: a static web app (address → 0.25° grid cell → snapshot, charts,
year-by-year table, map), per-cell JSON precomputed from GDEX in CI, uncached
cells built on demand from a `[cell-request]` issue, and a time-contiguous ERA5
rechunk under `web/arco/` that the browser reads live for any Colorado-region
cell. The finding that shaped the design: GDEX's ERA5 is area-chunked (~12 MB per
chunk), so a live point history would pull gigabytes — hence the precompute
layer. Full write-up in `README.md`; the property answer so far is in
`reports/564-ridge-drive-kremmling.md`.

## Todos

- [x] Reverse-engineer GDEX access: ERA5 Zarr v2 read via PelicanFS/OSDF + xarray in CI
- [x] Prove GDEX serves no CORS via its nginx alias, and that the Pelican director does
- [x] Measure ERA5 chunk geometry (~12 MB/chunk) — live in-browser point histories are impractical
- [x] Precompute point-optimized per-cell JSON (daily + climatology + records) with build_cache.py
- [x] Front end: geocode → snap to grid → snapshot, charts, records, year table, map
- [x] On-demand cells: `[cell-request]` issue → CI builds from GDEX → commits → Pages redeploys
- [x] Build the time-contiguous ARCO rechunk (Colorado bbox) and read it live in the browser
- [x] Headless-browser smoke test of the real flow in CI
- [x] Deploy: GitHub Pages workflow plus a containerized nginx image for k8s
- [x] Manual web-research report for 564 Ridge Drive (snow, wind, ridge-scour thesis)
- [x] App logo: Android/PWA icons, maskable icon, favicons, idea_logo.png
- [ ] Answer the original question with data: GDEX-driven report for 564 Ridge Drive
- [ ] Extend cached cells past WY2021-2024 to the full ERA5 record (1940-present) for trends
- [ ] Historical imagery over the years (Sentinel-2/NAIP) — the "what does it look like" half is unanswered
- [ ] Correct for terrain: 0.25 deg (~31 km) cell means under-represent ridgetop wind and snow scour
- [ ] Ground-truth snow numbers against nearby SNOTEL / station records
- [ ] Report wind-scour risk explicitly (gusts + snow-holding), not just mean wind speed
- [ ] Expand the ARCO rechunk beyond the Colorado bbox, or generate regions on demand
- [ ] Decide the CONUS404 4 km path: sparse-sample deep dive vs waiting on a rechunked store
- [ ] Verify the public deployment (Pages URL and propstory.nickknows.net) end to end
- [ ] Report the GDEX CORS gap upstream (nginx 301 drops Access-Control-Allow-Origin)
