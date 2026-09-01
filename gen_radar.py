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
    },
    "Rincón": {
        "lat": 18.34, "lon": -67.25,
        "swell_ft": 4, "period_s": 8, "dir": [300, 360],
    },
    "Soup Bowl (Barbados) — autumn strike": {
        "lat": 13.21, "lon": -59.53,
        "swell_ft": 4, "period_s": 7, "dir": [0, 120],
    },
    "Barbados (Freights + Soup Bowl)": {
        "lat": 13.21, "lon": -59.53,
        "swell_ft": 4, "period_s": 7, "dir": [0, 120],
    },
    "Madeira (Jardim do Mar)": {
        "lat": 32.67, "lon": -17.10,
        "swell_ft": 5, "period_s": 10, "dir": [280, 360],
    },
    "Chicama + Pacasmayo": {
        "lat": -7.84, "lon": -79.45,
        "swell_ft": 4, "period_s": 10, "dir": [180, 270],
    },
    "Nova Scotia (Lawrencetown)": {
        "lat": 44.62, "lon": -63.32,
        "swell_ft": 4, "period_s": 8, "dir": [120, 220],
    },
    "Outer Banks (Cape Hatteras)": {
        "lat": 35.22, "lon": -75.53,
        "swell_ft": 4, "period_s": 8, "dir": [90, 200],
    },
    "Zicatela (Puerto Escondido proper)": {
        "lat": 15.86, "lon": -97.07,
        "swell_ft": 6, "period_s": 12, "dir": [180, 240],
    },
    "Puerto Escondido (La Punta base)": {
        "lat": 15.86, "lon": -97.07,
        "swell_ft": 4, "period_s": 10, "dir": [180, 240],
    },
    "Noah Surf House (Santa Cruz)": {
        "lat": 39.14, "lon": -9.38,
        "swell_ft": 4, "period_s": 9, "dir": [270, 350],
    },
    "Ericeira": {
        "lat": 38.96, "lon": -9.42,
        "swell_ft": 4, "period_s": 9, "dir": [270, 350],
    },
    "Peniche + Baleal": {
        "lat": 39.36, "lon": -9.37,
        "swell_ft": 4, "period_s": 9, "dir": [270, 350],
    },
    "Peniche + Baleal — early summer": {
        "lat": 39.36, "lon": -9.37,
        "swell_ft": 4, "period_s": 9, "dir": [270, 350],
    },
    "El Zonte + El Tunco (La Libertad)": {
        "lat": 13.49, "lon": -89.42,
        "swell_ft": 4, "period_s": 10, "dir": [180, 250],
    },
    "Bundoran + Sligo": {
        "lat": 54.47, "lon": -8.28,
        "swell_ft": 5, "period_s": 9, "dir": [260, 340],
    },
    "Hossegor + Capbreton": {
        "lat": 43.66, "lon": -1.44,
        "swell_ft": 4, "period_s": 9, "dir": [270, 330],
    },
    "Fuerteventura": {
        "lat": 28.39, "lon": -14.00,
        "swell_ft": 4, "period_s": 9, "dir": [310, 360],
    },
    "Famara (Lanzarote)": {
        "lat": 29.10, "lon": -13.56,
        "swell_ft": 4, "period_s": 9, "dir": [310, 360],
    },
    "São Miguel (Azores)": {
        "lat": 37.78, "lon": -25.50,
        "swell_ft": 5, "period_s": 9, "dir": [200, 330],
    },
    "Taghazout + Tamraght": {
        "lat": 30.54, "lon": -9.71,
        "swell_ft": 4, "period_s": 9, "dir": [290, 360],
    },
    "Scorpion Bay (San Juanico)": {
        "lat": 26.23, "lon": -111.41,
        "swell_ft": 4, "period_s": 10, "dir": [180, 260],
    },
    "Sagres / Algarve": {
        "lat": 37.00, "lon": -8.94,
        "swell_ft": 4, "period_s": 9, "dir": [250, 330],
    },
    "Galicia (Pantín / Razo)": {
        "lat": 43.56, "lon": -8.23,
        "swell_ft": 5, "period_s": 9, "dir": [280, 350],
    },
    "San Onofre + Doheny (San Clemente)": {
        "lat": 33.38, "lon": -117.59,
        "swell_ft": 3, "period_s": 8, "dir": [180, 270],
    },
    "North Shore (Oahu) — winter base": {
        "lat": 21.59, "lon": -158.10,
        "swell_ft": 6, "period_s": 12, "dir": [300, 360],
    },
    "La Saladita + Troncones": {
        "lat": 17.72, "lon": -101.75,
        "swell_ft": 4, "period_s": 10, "dir": [180, 260],
    },
    "Pavones": {
        "lat": 8.38, "lon": -83.15,
        "swell_ft": 4, "period_s": 12, "dir": [180, 240],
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
