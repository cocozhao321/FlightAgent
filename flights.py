"""
Serpapi Google Flights client — two tools exposed to the agent:

1. search_flights        — flight offers for a specific route + date
                           (includes price_insights: level, typical range, lowest ever)
2. search_cheapest_dates — sample 4 dates across a month, sorted by price

Results are cached to disk (default 4hr TTL) to conserve Serpapi quota.
"""

import json
import hashlib
import time
import calendar
from datetime import date
from config import SERPAPI_KEY, CHROMA_DIR, FLIGHT_CACHE_TTL_HOURS

_CABIN_MAP = {
    "ECONOMY": 1,
    "PREMIUM_ECONOMY": 2,
    "BUSINESS": 3,
    "FIRST": 4,
}

# ---------------------------------------------------------------------------
# Disk cache
# ---------------------------------------------------------------------------

_CACHE_FILE = CHROMA_DIR / "flight_cache.json"
_CACHE_TTL = FLIGHT_CACHE_TTL_HOURS * 3600


def _load_cache() -> dict:
    if _CACHE_FILE.exists():
        try:
            return json.loads(_CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_cache(cache: dict) -> None:
    _CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    _CACHE_FILE.write_text(json.dumps(cache), encoding="utf-8")


def _cache_key(**kwargs) -> str:
    return hashlib.md5(json.dumps(kwargs, sort_keys=True).encode()).hexdigest()


def _get_cached(key: str) -> str | None:
    cache = _load_cache()
    entry = cache.get(key)
    if entry and (time.time() - entry["ts"]) < _CACHE_TTL:
        return entry["value"]
    return None


def _set_cached(key: str, value: str) -> None:
    cache = _load_cache()
    cache[key] = {"ts": time.time(), "value": value}
    _save_cache(cache)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _no_credentials() -> str:
    return (
        "Serpapi key not configured. "
        "Set SERPAPI_KEY in your .env file. "
        "Register free at https://serpapi.com (100 searches/month)."
    )


def _serpapi_search(params: dict) -> dict:
    """Execute one Serpapi call. Raises on error."""
    from serpapi import GoogleSearch
    return GoogleSearch(params).get_dict()


def _base_params(origin: str, destination: str, departure_date: str, adults: int, cabin: str) -> dict:
    return {
        "engine": "google_flights",
        "departure_id": origin.upper(),
        "arrival_id": destination.upper(),
        "outbound_date": departure_date,
        "type": "2",  # one-way
        "adults": str(adults),
        "travel_class": str(_CABIN_MAP.get(cabin.upper(), 1)),
        "currency": "USD",
        "hl": "en",
        "api_key": SERPAPI_KEY,
    }


def _parse_flights(data: dict, max_results: int) -> list[dict]:
    raw = data.get("best_flights", []) + data.get("other_flights", [])
    flights = []
    for item in raw[:max_results]:
        segments = []
        for leg in item.get("flights", []):
            segments.append({
                "flight": leg.get("flight_number"),
                "airline": leg.get("airline"),
                "from": leg.get("departure_airport", {}).get("id"),
                "to": leg.get("arrival_airport", {}).get("id"),
                "departs": leg.get("departure_airport", {}).get("time"),
                "arrives": leg.get("arrival_airport", {}).get("time"),
                "duration_min": leg.get("duration"),
                "cabin": leg.get("travel_class"),
            })
        layovers = [
            {"airport": lv.get("id"), "duration_min": lv.get("duration")}
            for lv in item.get("layovers", [])
        ]
        flights.append({
            "price_usd": item.get("price"),
            "total_duration_min": item.get("total_duration"),
            "stops": len(layovers),
            "layovers": layovers,
            "segments": segments,
        })
    return flights


def _parse_price_insights(data: dict) -> dict:
    pi = data.get("price_insights", {})
    return {
        "price_level": pi.get("price_level"),          # "low" | "typical" | "high"
        "typical_range_usd": pi.get("typical_price_range"),
        "lowest_ever_usd": pi.get("lowest_price"),
    }


# ---------------------------------------------------------------------------
# Tool 1 — Flight Search  (1 Serpapi call, cached)
# ---------------------------------------------------------------------------

def search_flights(
    origin: str,
    destination: str,
    departure_date: str,
    adults: int = 1,
    cabin: str = "ECONOMY",
    max_results: int = 5,
) -> str:
    """
    Search for available flights on a specific route and date.
    Response includes flights AND price_insights (price level vs. historical range).

    Only call this when the user has specified a concrete route and date.
    """
    if not SERPAPI_KEY:
        return _no_credentials()

    key = _cache_key(fn="search_flights", origin=origin.upper(), destination=destination.upper(),
                     date=departure_date, adults=adults, cabin=cabin.upper())
    cached = _get_cached(key)
    if cached:
        return cached

    try:
        params = _base_params(origin, destination, departure_date, adults, cabin)
        data = _serpapi_search(params)
    except Exception as e:
        return f"Serpapi error: {e}"

    result = json.dumps({
        "flights": _parse_flights(data, max_results),
        "price_insights": _parse_price_insights(data),
    }, ensure_ascii=False, indent=2)

    _set_cached(key, result)
    return result


# ---------------------------------------------------------------------------
# Tool 2 — Cheapest Dates  (4 Serpapi calls max, each cached independently)
# ---------------------------------------------------------------------------

def search_cheapest_dates(
    origin: str,
    destination: str,
    departure_month: str,
) -> str:
    """
    Sample 4 dates spread across a month and return them sorted by cheapest price.
    Uses at most 4 Serpapi calls (each result cached individually).

    Only call this when the user is flexible on dates within a month.
    """
    if not SERPAPI_KEY:
        return _no_credentials()

    try:
        year, month = map(int, departure_month.split("-"))
    except ValueError:
        return "Invalid departure_month format. Use YYYY-MM."

    days_in_month = calendar.monthrange(year, month)[1]
    today = date.today()

    # 4 evenly-spaced sample points across the month
    candidate_days = [
        max(1, days_in_month // 8),
        max(1, days_in_month * 3 // 8),
        max(1, days_in_month * 5 // 8),
        max(1, days_in_month * 7 // 8),
    ]
    sample_days = sorted({
        d for d in candidate_days
        if date(year, month, min(d, days_in_month)) >= today
    })

    if not sample_days:
        return json.dumps({"error": "All sampled dates in this month are in the past."})

    date_results = []
    for day in sample_days:
        date_str = f"{year:04d}-{month:02d}-{day:02d}"

        # Re-use per-date cache
        key = _cache_key(fn="search_flights", origin=origin.upper(), destination=destination.upper(),
                         date=date_str, adults=1, cabin="ECONOMY")
        cached = _get_cached(key)
        if cached:
            data_parsed = json.loads(cached)
            flights = data_parsed.get("flights", [])
            lowest = flights[0]["price_usd"] if flights else None
            date_results.append({"date": date_str, "lowest_price_usd": lowest, "cached": True})
            continue

        try:
            params = _base_params(origin, destination, date_str, adults=1, cabin="ECONOMY")
            data = _serpapi_search(params)
            all_flights = _parse_flights(data, max_results=5)
            lowest = all_flights[0]["price_usd"] if all_flights else None

            # Cache the full result for potential reuse by search_flights
            full = json.dumps({
                "flights": all_flights,
                "price_insights": _parse_price_insights(data),
            }, ensure_ascii=False, indent=2)
            _set_cached(key, full)

            date_results.append({"date": date_str, "lowest_price_usd": lowest})
        except Exception as e:
            date_results.append({"date": date_str, "lowest_price_usd": None, "error": str(e)})

    date_results.sort(key=lambda x: x.get("lowest_price_usd") or 999999)
    return json.dumps({"cheapest_dates": date_results}, ensure_ascii=False, indent=2)
