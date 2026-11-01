# Maintenance & Refresh Policy

The dataset is a set of expert priors with known decay rates. This is the process that keeps it
honest. Adopted v11 (2026-08-17) after Puro Surf — a flagship property missed by the coastline
row — proved the v4 blind spot recurs on its own schedule.

## What decays, and how fast

| Field class | Decay | Refresh trigger |
|---|---|---|
| **Universe membership** (new resorts/camps/pools, closures) | New property-level entrants appear ~yearly per region; this is the proven blind spot (Rancho Santana, Mizata, Nihi, Puro Surf were all missed by coastline rows) | Semi-annual re-audit |
| **Crowd scores** | Fastest-decaying number in the file (a spot can blow up in 2 years) | Annual pass |
| **Safety scores** | Advisory-driven; can step-change (El Salvador did) | Quarterly advisory check on rows with safety ≤ 7 |
| **Booking / cost_band / min-lead** | Operator churn, price drift, schedule changes | Annual pass; verify before any actual booking regardless |
| Wave quality / consistency / beginner terrain | Geology and climatology — effectively static (exception: uplift/sand events, e.g. Nias 2005) | Event-driven only |

## The cadence

1. **Semi-annual (Feb + Aug): coverage re-audit.** *(One-time exhaustive property sweep of covered
   corridors: **DONE 2026-08-19** — 5 regional web-verified sweeps, ~90 properties dispositioned,
   18 rows added, 3 rows corrected, 2 closures confirmed; see METHODOLOGY v14. From here the monthly
   recency scan covers new entrants.)* Re-run the v4 adversarial pattern — 3 regional
   gap-hunters + 1 construction skeptic, prompts recorded in METHODOLOGY v4 — with an explicit
   brief to hunt **property-level entrants** (new resorts/academies/pools) and closures, not just
   coastlines. Score survivors, add rows, record confirmed-correct exclusions in the changelog so
   they aren't relitigated.
2. **Annual (Aug): decay pass.** Re-verify crowd, cost_band, booking, and safety for the top ~40
   rows of each division (web-verified, like the v4 Africa audit). Changes go through the normal
   pipeline with per-row provenance notes.
3. **Quarterly: advisory check.** State Dept / FCDO advisories against every row with safety ≤ 7.
   Score changes only on advisory-level changes; log "checked, no change" in the changelog.
4. **Event-driven intake.** Candidate spots noticed between audits get a line in the Candidates
   list below — they are scored at the next semi-annual audit, not ad hoc, unless the user asks.

Every refresh: edit `data/trips.json` → `python3 score.py && python3 gen_report.py &&
python3 gen_radar.py` → verify null checks still pass → commit with a dated METHODOLOGY
changelog entry → republish the artifact → copy `strike_radar.json` to SurfBot if the strike
roster changed.

## Required fields for new trips

Every trip in `data/trips.json` must have all of these fields:

| Field | Type | Description |
|---|---|---|
| `name` | string | Destination + qualifier (e.g. "Playa Guiones (Nosara) — dry season") |
| `country` | string | Country name |
| `region` | string | Geographic region (Central America, Southeast Asia, etc.) |
| `window` | string | Season window (e.g. "Feb–Apr") |
| `months` | int[] | 1-indexed month numbers the window spans |
| `travel_note` | string | Door-to-door routing from BOS with approximate hours |
| `airport` | string | Destination IATA code for Google Flights fare search (e.g. "LIR") |
| `scores` | object | All 10 dimension scores (consistency through strikeability) |
| `note` | string | Free-text editorial note |
| `cost_band` | string | "$" / "$$" / "$$$" / "$$$$" |
| `min_days` | int | Minimum viable trip length in days |
| `booking` | string | Lead-time and booking notes |
| `water_f` | [int,int] | In-window sea temperature range in °F |
| `air_f` | [int,int] | In-window daytime air temperature range in °F |
| `nightly_usd` | [int,int] | Estimated nightly accommodation cost range in USD |
| `wetsuit` | string | Rubber required (e.g. "trunks", "3/2", "4/3 + booties") |

Optional: `pool` (bool), `resort_pool` (bool), `cluster` (string), `modes` (object).

## Candidates (intake list — score at next audit)

- 2026-11-01: Silvestre Nosara Hotel & Residences (Playa Guiones, Nosara, Costa Rica) — new 9-10 room boutique hotel/residences steps from the Guiones break with its own surf club; recurrence of the property-on-known-coast blind spot on a coastline the index already scores (rows #30/#38) [https://www.luxurytraveladvisor.com/hotels/silvestre-nosara-hotel-residences-debuts-costa-rica]
- 2026-11-01: Las Golondrinas KM59 (Surf City, El Salvador) — second hotel from the Las Golondrinas surf-hotel chain, ~100m from the beach in the K59/K61 corridor the index already scores (K59 Surf Resort #24, El Zonte+El Tunco #41); opening date unconfirmed — one report says already open, the chain's own copy says 2026-2027 — verify before scoring [https://dukesurf.com/en/Las-Golondrinas-opens-its-second-hotel-in-El-Salvador/]
- 2026-11-01: Amarena Canvas Beach Hotel (Playa Hermosa / Místico development, Costa Rica) — new tent-architecture eco-luxury hotel opened ~Apr 2026 on the UNCOVERED Jacó/Playa Hermosa coastline (zone question, not a property add onto an existing row) [https://ticotimes.net/2026/04/30/costa-rica-adds-new-sustainable-luxury-hotel-near-playa-hermosa]
- 2026-11-01: Crest Surf Clubs (Shirley, Long Island, NY) — private-membership Wavegarden-style pool + clubhouse targeting a 2026 opening; strongest strike-division fit found this cycle (domestic, no passport, ~4–5h from Boston — closer than any pool currently scored); verify it has actually opened before scoring [https://wavepoolmag.com/new-york-surf-club-updates-crest-aims-to-raise-45-million/]

- 2026-08-19: Majestic Surf Resort (Krui, Sumatra) — infinity-pool resort facing Ujung Bocur, opening summer 2026; score once proven operating [https://majesticsurfresort.com/]
- 2026-08-19: Soul & Surf Algarve (Burgau, Portugal) — brand's relocated all-inclusive retreat, opened Apr 2026; new location unproven [https://www.soulandsurf.com/retreats/portugal/]
- 2026-08-19: Mandla Resort (El Transito, Nicaragua) — coaching resort on an UNCOVERED coastline between the NW and SW corridors (zone question, not property add)
- 2026-08-19: Sansara Surf & Yoga (Playa Cambutal, Panama) — resort-grade on an uncovered coastline (zone question)
- 2026-08-19: Surf Synergy (Jacó/Herradura, Costa Rica) — luxury training resort on an uncovered corridor (zone question)
- 2026-08-19: Deep-south Maldives (Gaafu — Ayada et al.) — least-crowded Maldives zone has no row (zone question)

- 2026-08-17: Atlantic Park / Wavegarden Cove (Virginia Beach, VA) — 46-module wave pool + on-site hotel, opened Aug 2025, strongest strike-division fit found this cycle (domestic, no passport) [https://wavegarden.com/north-americas-first-wavegarden-cove-opens-at-atlantic-park-in-virginia-beach/]
- 2026-08-17: Cabo Real Surf Club (Los Cabos, Mexico) — gated residential community anchored by North America's first Endless Surf basin, opening 2026 [https://www.surfer.com/news/inside-cabo-real-surf-club-mexicos-first-luxury-wave-pool-community]
- 2026-08-17: DSRT Surf (Palm Desert, CA) — 52-module Wavegarden Cove + 139-room hotel, opening summer 2026, same archetype as Palm Springs Surf Club [https://wavegarden.com/6-new-wavegarden-world-class-surf-destinations-on-the-horizon/]
- 2026-08-17: Surfers Cove (Óbidos, Portugal) — Portugal's first Wavegarden Cove, between Ericeira and Nazaré, bookings opened July 2026 [https://www.idealista.pt/en/news/lifestyle-in-portugal/2026/07/17/76622-portugal-s-first-wave-pool-now-open-for-bookings]
- 2026-08-17: NIHI Rote (Rote Island, Indonesia) — sister property to NIHI Sumba, opens May 2026, same blind-spot pattern that produced the v11 Puro Surf/NIHI Sumba adds [https://www.surfer.com/culture/nihi-rote-indonesia-surf-resort-opening]
- 2026-08-17: The Point Surf Park (Fellsmere, FL) — Endless Surf pool with concurrent beginner/advanced basin, targeting 2026 [https://endlesssurf.com/2025/05/14/the-point-surf-park-breaks-ground-in-florida-powered-by-the-usas-first-endless-surf-lagoon/]
- 2026-08-17: Hotel Fermata (Santa Teresa, Costa Rica) — 35-room beachfront hotel on La Lora break, opened Dec 2025, lower-confidence source, verify before scoring [hospitality trade coverage — verify directly]
- 2026-08-17: Lamangata Luxury Surf Resort (Dominical, Costa Rica) — all-inclusive boutique resort on an already-scored coastline [https://www.surfer.com/culture/lamangata-luxury-surf-resort-costa-rica]

## Automation (enabled 2026-08-17 — findings only)

A monthly cloud routine ("Wave Index monthly discovery scan", 1st of each month 08:00 UTC) runs
the discovery half automatically: hunts new property-level entrants/wave pools, checks operator
closures for the top ~40 rows, and re-checks advisories for safety ≤ 7 rows — then reports and
appends candidates to the list above on a `maint/scan-YYYY-MM` branch (never main). The line that
stays human: **the routine never touches scores or trips.json** — candidates are scored at the
semi-annual audit after review. Manage the routine at claude.ai/code/routines.
