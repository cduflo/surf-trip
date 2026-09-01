# surf-trip — The Family Wave Index

Scored ranking of 141 surf trips (destination + season window) from New England, rendered as
three divisions behind a dropdown — family (beginner-gated), solo/boys (advanced-gated), and
strike mission (fly on the forecast; strikeability-gated) — plus a wave-pool toggle (9 pools;
untiered calibration rows when off, fully ranked when on; family division requires resort pools).

- `METHODOLOGY.md` — dimensions, weights, anchors, caveats
- `data/trips.json` — the dataset (9 scores per trip + notes + `airport` IATA code for fare search)
- `score.py` — composite scores, tiers, ±25% weight-sensitivity bands, month calendar → `RANKINGS.md`, `rankings.csv`
- `gen_report.py` — builds `report.html` (the published artifact) from the dataset
- `gen_radar.py` — exports `data/strike_radar.json` (lat/lon, airport, swell thresholds) for SurfBot's strike radar
- `monthly_picks.py` — monthly Telegram digest: best trips 3 months out (fam/3 fares) via SerpApi; strike alerts live in SurfBot
- `docs/MAINTENANCE.md` — refresh cadence (semi-annual coverage audits, decay passes) + candidate intake

Regenerate everything after editing scores or weights:

```
python3 score.py && python3 gen_report.py
```

Send the monthly picks (or preview with `--dry-run`):

```
python3 monthly_picks.py --dry-run     # preview to stdout
python3 monthly_picks.py               # send to Telegram (needs .env)
```

Requires `google-search-results` (`pip install google-search-results`) and a `.env` with
`SERPAPI_KEY`, `TELEGRAM_BOT_TOKEN`, and `TELEGRAM_CHAT_ID`.
