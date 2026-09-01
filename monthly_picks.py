#!/usr/bin/env python3
"""Monthly surf trip picks with fares via SerpApi Google Flights.

Two sections:
  1. STRIKE WINDOW — strike-eligible trips bookable in the next 2 weeks (solo fare)
  2. PLANNING — best trips 3 months out across all divisions, deduplicated,
     tagged by tier (family of 3 fare). Trips with no resolved fare are skipped.

Usage:
    python3 monthly_picks.py                     # send to Telegram
    python3 monthly_picks.py --dry-run           # preview to stdout
    python3 monthly_picks.py --dry-run --limit 3 # cap SerpApi calls (testing)

Requires .env with SERPAPI_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID.
"""
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
ORIGINS = ["BOS", "JFK", "EWR"]
STRIKE_DAYS = 5
PLAN_DAYS = 7
MAX_FARE_STRIKE = 2000
MAX_FARE_PLAN = 5000


def load_env():
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def composite(scores, weights):
    total_w = sum(weights.values())
    return sum(weights[d] * scores[d] for d in weights) / total_w * 10.0


def gate_check(mode, trip):
    for d, mn in mode["gates"]:
        if trip["scores"][d] < mn:
            return False
    return True


def upcoming_months(today, lookahead):
    return [(today.month + i - 1) % 12 + 1 for i in range(lookahead)]


def google_flights_url(origin, dest, depart, ret):
    return (f"https://www.google.com/travel/flights?q=Flights+to+{dest}"
            f"+from+{origin}+on+{depart}+through+{ret}")


# ---------------------------------------------------------------------------
# SerpApi fare lookup
# ---------------------------------------------------------------------------

_api_calls = 0
_api_limit = None


def _serpapi_search(origin, dest, outbound, ret, adults=1, children=0, sort="best"):
    """Single SerpApi Google Flights call. Returns (price, airlines, duration) or None."""
    global _api_calls
    if _api_limit is not None and _api_calls >= _api_limit:
        return None
    api_key = os.environ.get("SERPAPI_KEY", "")
    if not api_key:
        return None
    try:
        from serpapi import GoogleSearch
        params = {
            "engine": "google_flights",
            "departure_id": origin,
            "arrival_id": dest,
            "outbound_date": outbound,
            "return_date": ret,
            "adults": adults,
            "children": children,
            "currency": "USD",
            "hl": "en",
            "type": "1",  # round trip
            "api_key": api_key,
        }
        if sort == "cheapest":
            params["sort_by"] = "1"
        _api_calls += 1
        results = GoogleSearch(params).get_dict()
        flights = results.get("best_flights") or results.get("other_flights") or []
        if not flights:
            return None
        top = flights[0]
        price = top.get("price")
        if not price:
            return None
        legs = top.get("flights", [])
        airlines = list(dict.fromkeys(f.get("airline", "") for f in legs if f.get("airline")))
        duration = top.get("total_duration", 0)
        return (price, ", ".join(airlines), duration)
    except Exception as e:
        print(f"  [serpapi] {origin}→{dest}: {e}", file=sys.stderr)
        return None


def lookup_fare(dest, outbound, ret, adults=1, children=0, sort="best"):
    """Search across NE origins, return best result as (price, airlines, origin, duration) or None."""
    best = None
    for origin in ORIGINS:
        result = _serpapi_search(origin, dest, outbound, ret, adults, children, sort)
        if result is None:
            continue
        price, airlines, duration = result
        if sort == "cheapest":
            if best is None or price < best[0]:
                best = (price, airlines, origin, duration)
        else:
            score = price + duration * 2
            best_score = best[0] + best[3] * 2 if best else float("inf")
            if score < best_score:
                best = (price, airlines, origin, duration)
    return best


# ---------------------------------------------------------------------------
# Message formatting
# ---------------------------------------------------------------------------

TIER_EMOJI = {"family": "\U0001F3D6", "boys": "\U0001F30A", "strike": "⚡"}


def format_duration(mins):
    if not mins:
        return ""
    return f"{mins // 60}h{mins % 60:02d}m"


def format_temp(lo, hi):
    if lo == hi:
        return f"{lo}°F"
    return f"{lo}–{hi}°F"


def format_nightly(rng):
    if rng[0] == rng[1]:
        return f"~${rng[0]}/nt"
    return f"~${rng[0]}–{rng[1]}/nt"


def format_message(today, strike_picks, plan_picks):
    lines = [
        f"*{MONTHS[today.month - 1]} {today.year} — Surf Trip Picks*",
        "",
    ]

    # Strike section
    lines.append("⚡ *STRIKE WINDOW* (next 2 weeks)")
    if strike_picks:
        for i, p in enumerate(strike_picks, 1):
            t = p["trip"]
            tags = "".join(TIER_EMOJI[k] for k in p["tiers"])
            air = format_temp(*t.get("air_f", [0, 0]))
            water = format_temp(*t.get("water_f", [0, 0]))
            nightly = format_nightly(t["nightly_usd"]) if "nightly_usd" in t else ""
            line = f"  {i}\\. *{t['name']}* {tags}"
            line += f"\n     {t['country']} | {nightly}"
            line += f"\n     🌡 Air {air} / Water {water}"
            if p.get("fare"):
                price, airlines, origin, dur = p["fare"]
                dur_str = f" | {format_duration(dur)}" if dur else ""
                line += f"\n     ✈ ${price:,} RT solo from {origin} ({airlines}){dur_str}"
            if p.get("url"):
                line += f"\n     [Flights]({p['url']})"
            lines.append(line)
    else:
        lines.append("  No strike trips in window this month")
    lines.append("")

    # Planning section
    window_label = ", ".join(MONTHS[(today.month + 2 + i) % 12] for i in range(3))
    lines.append(f"\U0001F4C5 *BEST TRIPS* ({window_label} window)")
    if plan_picks:
        for i, p in enumerate(plan_picks, 1):
            t = p["trip"]
            tags = "".join(TIER_EMOJI[k] for k in p["tiers"])
            air = format_temp(*t.get("air_f", [0, 0]))
            water = format_temp(*t.get("water_f", [0, 0]))
            nightly = format_nightly(t["nightly_usd"]) if "nightly_usd" in t else ""
            line = f"  {i}\\. *{t['name']}* {tags}"
            line += f"\n     {t['country']} | {t['window']} | {nightly}"
            line += f"\n     🌡 Air {air} / Water {water}"
            if p.get("fare"):
                price, airlines, origin, dur = p["fare"]
                dur_str = f" | {format_duration(dur)}" if dur else ""
                line += f"\n     ✈ ${price:,} RT fam/3 from {origin} ({airlines}){dur_str}"
            if p.get("url"):
                line += f"\n     [Flights]({p['url']})"
            lines.append(line)
    else:
        lines.append("  No trips resolved fares for this window")
    lines.append("")
    lines.append(f"_Fares are estimates — click to see live prices_")
    return "\n".join(lines)


def send_telegram(text):
    import requests
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        print("ERROR: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env")
        sys.exit(1)
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    resp = requests.post(url, json={
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    })
    resp.raise_for_status()
    print(f"Sent to Telegram (chat_id={chat_id})")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    global _api_limit
    dry_run = "--dry-run" in sys.argv
    if "--limit" in sys.argv:
        idx = sys.argv.index("--limit")
        _api_limit = int(sys.argv[idx + 1])
        print(f"API call limit: {_api_limit}")

    load_env()
    today = date.today()
    data = json.loads((ROOT / "data" / "trips.json").read_text())
    trips, modes = data["trips"], data["modes"]

    # ---- Strike section: next 2 weeks, solo ----
    strike_mode = modes["strike"]
    strike_weights = strike_mode["weights"]
    strike_depart = today + timedelta(days=7)
    strike_return = strike_depart + timedelta(days=STRIKE_DAYS)
    this_month = today.month
    next_month = this_month % 12 + 1

    strike_eligible = [t for t in trips
                       if (this_month in t["months"] or next_month in t["months"])
                       and gate_check(strike_mode, t)
                       and not t.get("pool")]
    strike_eligible.sort(key=lambda t: -composite(t["scores"], strike_weights))

    strike_picks = []
    strike_seen_dests = set()
    for t in strike_eligible:
        if len(strike_picks) >= 3:
            break
        dest = t["airport"]
        if dest in strike_seen_dests:
            continue
        fare = lookup_fare(dest, strike_depart.isoformat(), strike_return.isoformat(),
                           adults=1, children=0, sort="cheapest")
        if fare is None or fare[0] > MAX_FARE_STRIKE:
            continue
        strike_seen_dests.add(dest)
        tiers = []
        for k, m in modes.items():
            if gate_check(m, t):
                tiers.append(k)
        origin = fare[2]
        url = google_flights_url(origin, dest, strike_depart.isoformat(), strike_return.isoformat())
        strike_picks.append({
            "trip": t,
            "score": round(composite(t["scores"], strike_weights), 1),
            "fare": fare, "url": url, "tiers": tiers,
        })

    # ---- Planning section: 3 months out, family of 3, deduplicated ----
    plan_months = upcoming_months(today + timedelta(days=90), lookahead=3)
    plan_depart = today + timedelta(days=90)
    plan_return = plan_depart + timedelta(days=PLAN_DAYS)

    candidates = {}
    for key, mode in modes.items():
        weights = mode["weights"]
        in_window = [t for t in trips
                     if any(m in t["months"] for m in plan_months)
                     and gate_check(mode, t)
                     and not t.get("pool")]
        in_window.sort(key=lambda t: -composite(t["scores"], weights))
        for t in in_window[:12]:
            name = t["name"]
            if name not in candidates:
                candidates[name] = {"trip": t, "tiers": [], "best_score": 0}
            candidates[name]["tiers"].append(key)
            score = composite(t["scores"], weights)
            if score > candidates[name]["best_score"]:
                candidates[name]["best_score"] = score

    ranked = sorted(candidates.values(), key=lambda c: -c["best_score"])

    plan_picks = []
    plan_seen_airports = set()
    for c in ranked:
        if len(plan_picks) >= 6:
            break
        t = c["trip"]
        dest = t["airport"]
        if dest in plan_seen_airports:
            continue
        fare = lookup_fare(dest, plan_depart.isoformat(), plan_return.isoformat(),
                           adults=2, children=1, sort="best")
        if fare is None or fare[0] > MAX_FARE_PLAN:
            continue
        plan_seen_airports.add(dest)
        origin = fare[2]
        url = google_flights_url(origin, dest, plan_depart.isoformat(), plan_return.isoformat())
        plan_picks.append({
            "trip": t,
            "score": round(c["best_score"], 1),
            "fare": fare, "url": url,
            "tiers": list(dict.fromkeys(c["tiers"])),
        })

    msg = format_message(today, strike_picks, plan_picks)

    if dry_run:
        print(msg)
        print(f"\n--- {_api_calls} SerpApi calls used ---")
    else:
        send_telegram(msg)


if __name__ == "__main__":
    main()
