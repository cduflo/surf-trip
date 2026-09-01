#!/usr/bin/env python3
"""Export data/strike_radar.json — the strike-eligible portfolio for SurfBot's
strike-radar monitor.

Eligibility: passes the strike gate (advanced >= 7 AND strikeability >= 7),
not a pool, deduped by cluster (highest strike composite wins). Each entry
carries lat/lon (for Open-Meteo marine forecast), airport (for fare lookup),
season window, swell thresholds, and preferred swell direction.

Usage: python3 gen_radar.py
"""
import json
from pathlib import Path

from score import composite

ROOT = Path(__file__).parent

# Surf break coordinates and swell parameters for strike destinations.
# lat/lon is the actual break, not the airport. Swell direction is the
# optimal window in degrees (compass bearing the swell comes FROM).
SPOT_META = {
    "Santa Bárbara Eco-Beach Resort": {
        "lat": 37.78, "lon": -25.50,
        "swell_ft": 5, "period_s": 9, "dir": [200, 330],
        "strike_base": "Azores Surf Center — drop-in rental on Santa Bárbara Beach, guide for reef spots (azoressurfcenter.com)",
    },
    "Rincón": {
        "lat": 18.34, "lon": -67.25,
        "swell_ft": 4, "period_s": 8, "dir": [300, 360],
        "strike_base": "Surf 787 — daily guided sessions at Domes/Indicators/Maria's, boards + villa (surf787.com)",
    },
    "Soup Bowl (Barbados) — autumn strike": {
        "lat": 13.21, "lon": -59.53,
        "swell_ft": 4, "period_s": 7, "dir": [0, 120],
        "strike_base": "Round House Barbados — guesthouse on Soup Bowl, gear + guide contacts on arrival (roundhousebarbados.com)",
    },
    "Barbados (Freights + Soup Bowl)": {
        "lat": 13.21, "lon": -59.53,
        "swell_ft": 4, "period_s": 7, "dir": [0, 120],
        "strike_base": "Round House Barbados — guesthouse on Soup Bowl, gear + guide contacts on arrival (roundhousebarbados.com)",
    },
    "Madeira (Jardim do Mar)": {
        "lat": 32.67, "lon": -17.10,
        "swell_ft": 5, "period_s": 10, "dir": [280, 360],
        "strike_base": "Madeira Surf Center / guide Ruben Afonso — local guide at Jardim do Mar, gear + logistics (madeirasurfcenter.pt)",
    },
    "Chicama + Pacasmayo": {
        "lat": -7.84, "lon": -79.45,
        "swell_ft": 4, "period_s": 10, "dir": [180, 270],
        "strike_base": "My Surf Camp Peru — airport pickup, lodging, boards, zodiac back up the point (mysurfcampperu.com)",
    },
    "Nova Scotia (Lawrencetown)": {
        "lat": 44.62, "lon": -63.32,
        "swell_ft": 4, "period_s": 8, "dir": [120, 220],
        "strike_base": "East Coast Surf School — walk-up board + cold-water wetsuit rental at Lawrencetown Beach (ecsurfschool.com)",
    },
    "Outer Banks (Cape Hatteras)": {
        "lat": 35.22, "lon": -75.53,
        "swell_ft": 4, "period_s": 8, "dir": [90, 200],
        "strike_base": "Rodanthe Surf Shop — local shop since '89, board rental, daily reports, at the pier (rodanthesurfshop.com)",
    },
    "Zicatela (Puerto Escondido proper)": {
        "lat": 15.86, "lon": -97.07,
        "swell_ft": 6, "period_s": 12, "dir": [180, 240],
        "strike_base": "Central Surf — walk-up shop on Zicatela beach, board rental + local knowledge (WhatsApp)",
    },
    "Puerto Escondido (La Punta base)": {
        "lat": 15.86, "lon": -97.07,
        "swell_ft": 4, "period_s": 10, "dir": [180, 240],
        "strike_base": "Central Surf — walk-up shop on Zicatela beach, board rental + local knowledge (WhatsApp)",
    },
    "Noah Surf House (Santa Cruz)": {
        "lat": 39.14, "lon": -9.38,
        "swell_ft": 4, "period_s": 9, "dir": [270, 350],
        "strike_base": "Noah Surf House — on-site advanced program, daily transport to best break (noahsurfhouseportugal.com)",
    },
    "Ericeira": {
        "lat": 38.96, "lon": -9.42,
        "swell_ft": 4, "period_s": 9, "dir": [270, 350],
        "strike_base": "Sandhi House — guesthouse + surf guide for advanced surfers, flexible short stays (sandhihouse.com)",
    },
    "Peniche + Baleal": {
        "lat": 39.36, "lon": -9.37,
        "swell_ft": 4, "period_s": 9, "dir": [270, 350],
        "strike_base": "Sandhi House — guesthouse + surf guide for advanced surfers, flexible short stays (sandhihouse.com)",
    },
    "Peniche + Baleal — early summer": {
        "lat": 39.36, "lon": -9.37,
        "swell_ft": 4, "period_s": 9, "dir": [270, 350],
        "strike_base": "Sandhi House — guesthouse + surf guide for advanced surfers, flexible short stays (sandhihouse.com)",
    },
    "El Zonte + El Tunco (La Libertad)": {
        "lat": 13.49, "lon": -89.42,
        "swell_ft": 4, "period_s": 10, "dir": [180, 250],
        "strike_base": "LAOLA Surf Camp El Sunzal — on El Sunzal point, boards + van to Punta Roca when firing (lapointcamps.com)",
    },
    "Bundoran + Sligo": {
        "lat": 54.47, "lon": -8.28,
        "swell_ft": 5, "period_s": 9, "dir": [260, 340],
        "strike_base": "Bundoran Surf Co — Main St base, guided reef/beach sessions, day-trip reach to Mullaghmore (bundoransurfco.com)",
    },
    "Hossegor + Capbreton": {
        "lat": 43.66, "lon": -1.44,
        "swell_ft": 4, "period_s": 9, "dir": [270, 330],
        "strike_base": "Surf Guides Hossegor — guided sessions for advanced surfers, van to La Gravière/La Nord (surfguideshossegor.com)",
    },
    "Fuerteventura": {
        "lat": 28.39, "lon": -14.00,
        "swell_ft": 4, "period_s": 9, "dir": [310, 360],
        "strike_base": "Outer Reef Surf Camp — advanced program near north reef cluster, daily spot selection (outerreefsurftravel.com)",
    },
    "Famara (Lanzarote)": {
        "lat": 29.10, "lon": -13.56,
        "swell_ft": 4, "period_s": 9, "dir": [310, 360],
        "strike_base": "Calima Surf — in Caleta de Famara, advanced camp + trips to north-coast reefs (calimasurf.com)",
    },
    "São Miguel (Azores)": {
        "lat": 37.78, "lon": -25.50,
        "swell_ft": 5, "period_s": 9, "dir": [200, 330],
        "strike_base": "Azores Surf Center — drop-in rental on Santa Bárbara Beach, guide for reef spots (azoressurfcenter.com)",
    },
    "Taghazout + Tamraght": {
        "lat": 30.54, "lon": -9.71,
        "swell_ft": 4, "period_s": 9, "dir": [290, 360],
        "strike_base": "Surf Berbere — experienced surfer package, daily van to best break, on Hash Point (surfberbere.com)",
    },
    "Scorpion Bay (San Juanico)": {
        "lat": 26.23, "lon": -111.41,
        "swell_ft": 4, "period_s": 10, "dir": [180, 260],
        "strike_base": "Scorpion Bay Hotel — village base near the points, book via WhatsApp (scorpionbayhotel.com)",
    },
    "Sagres / Algarve": {
        "lat": 37.00, "lon": -8.94,
        "swell_ft": 4, "period_s": 9, "dir": [250, 330],
        "strike_base": "Sagres Natura — advanced surfer program, day-by-day booking, boards + pickup (sagresnatura.com)",
    },
    "Galicia (Pantín / Razo)": {
        "lat": 43.56, "lon": -8.23,
        "swell_ft": 5, "period_s": 9, "dir": [280, 350],
        "strike_base": "Galicia Surf Camp — beachfront at Razo, 100+ boards, airport transfers from A Coruña (nomadsurfers.com)",
    },
    "San Onofre + Doheny (San Clemente)": {
        "lat": 33.38, "lon": -117.59,
        "swell_ft": 3, "period_s": 8, "dir": [180, 270],
        "strike_base": "T Street Surf Shop — walk-in rental in San Clemente, short drive to San-O + Doheny (surfboardrental-sanclemente.com)",
    },
    "North Shore (Oahu) — winter base": {
        "lat": 21.59, "lon": -158.10,
        "swell_ft": 6, "period_s": 12, "dir": [300, 360],
        "strike_base": "Surf N Sea — Haleiwa shop since '65, walk-up gun/shortboard rental, daily swell reports (surfnsea.com)",
    },
    "La Saladita + Troncones": {
        "lat": 17.72, "lon": -101.75,
        "swell_ft": 4, "period_s": 10, "dir": [180, 260],
        "strike_base": "Capitan Mantarraya — Troncones base, board rental + guided runs to La Saladita (tronconestours.com)",
    },
    "Pavones": {
        "lat": 8.38, "lon": -83.15,
        "swell_ft": 4, "period_s": 12, "dir": [180, 240],
        "strike_base": "Pavones Surf Oasis — steps from the point, nightly stays + expert local guides (pavonessurfoasis.com)",
    },
}


def min_lead_days(t):
    """Days of forecast lead needed to launch, from the travel-ease score."""
    tr = t["scores"]["travel"]
    if tr >= 8:
        return 2
    if tr >= 5.5:
        return 3
    if tr >= 3:
        return 4
    return 5


def main():
    data = json.loads((ROOT / "data" / "trips.json").read_text())
    strike = data["modes"]["strike"]
    gates = strike["gates"]

    eligible = [t for t in data["trips"]
                if not t.get("pool")
                and all(t["scores"][d] >= mn for d, mn in gates)]

    best = {}
    for t in eligible:
        key = t.get("cluster") or t["name"]
        c = composite(t["scores"], strike["weights"])
        if key not in best or c > best[key][0]:
            best[key] = (c, t)

    spots = []
    missing_meta = []
    for c, t in sorted(best.values(), key=lambda x: -x[0]):
        meta = SPOT_META.get(t["name"])
        if not meta:
            missing_meta.append(t["name"])
            continue
        spots.append({
            "trip": t["name"],
            "country": t.get("country", ""),
            "airport": t["airport"],
            "lat": meta["lat"],
            "lon": meta["lon"],
            "months": t["months"],
            "strike_composite": round(c, 1),
            "min_lead_days": min_lead_days(t),
            "swell_threshold_ft": meta["swell_ft"],
            "period_threshold_s": meta["period_s"],
            "preferred_direction": meta["dir"],
            "cluster": t.get("cluster", ""),
            "water_f": t.get("water_f"),
            "air_f": t.get("air_f"),
            "nightly_usd": t.get("nightly_usd"),
            "wetsuit": t.get("wetsuit", ""),
            "strike_base": meta.get("strike_base", ""),
            "notes": t["booking"],
        })

    out = ROOT / "data" / "strike_radar.json"
    out.write_text(json.dumps(
        {"_doc": "Strike-radar portfolio for SurfBot. Regenerate with gen_radar.py; "
                 "do not hand-edit. Uses Open-Meteo marine API (lat/lon based). "
                 "Per-spot threshold overrides live on the SurfBot side.",
         "gate": {d: mn for d, mn in gates},
         "spots": spots}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {out}: {len(spots)} radar spots (from {len(eligible)} eligible rows)")
    for s in spots:
        m = s["months"]
        print(f"  {s['strike_composite']:>5}  lead≥{s['min_lead_days']}d  "
              f"{s['lat']:>7.2f},{s['lon']:>8.2f}  "
              f"months {min(m)}–{max(m)}  {s['trip']}")
    if missing_meta:
        print(f"\nWARNING: {len(missing_meta)} spots missing from SPOT_META (skipped):")
        for name in missing_meta:
            print(f"  {name}")


if __name__ == "__main__":
    main()
