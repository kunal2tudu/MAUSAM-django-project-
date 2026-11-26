"""
Weather service layer: all OpenWeatherMap API calls live here.
Views should never make HTTP requests directly.
"""

import logging
import requests
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

BASE = settings.OPENWEATHER_BASE_URL
TTL = settings.WEATHER_CACHE_TTL


# ──────────────────────────────────────────────────────────────
#  Helpers
# ─────────────��────────────────────────────────────────────────

def _api_key() -> str:
    return settings.OPENWEATHER_API_KEY


def _units_param(unit: str) -> str:
    return "imperial" if unit == "F" else "metric"


def _get(endpoint: str, params: dict) -> dict | None:
    """Execute a GET request and return parsed JSON or None on failure."""
    if not _api_key():
        return None
    params["appid"] = _api_key()
    try:
        response = requests.get(
            f"{BASE}{endpoint}",
            params=params,
            timeout=8,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as exc:
        logger.warning("OWM HTTP error %s for %s", exc.response.status_code, endpoint)
    except requests.exceptions.RequestException as exc:
        logger.error("OWM request failed: %s", exc)
    return None


# ──────────────────────────────────────────────────────────────
#  Icon helpers
# ──────────────────────────────────────────────────────────────

ICON_MAP = {
    "01d": "sun",
    "01n": "moon",
    "02d": "cloud-sun",
    "02n": "cloud-moon",
    "03d": "cloud",
    "03n": "cloud",
    "04d": "clouds",
    "04n": "clouds",
    "09d": "cloud-drizzle",
    "09n": "cloud-drizzle",
    "10d": "cloud-rain",
    "10n": "cloud-rain",
    "11d": "cloud-lightning",
    "11n": "cloud-lightning",
    "13d": "snowflake",
    "13n": "snowflake",
    "50d": "wind",
    "50n": "wind",
}

CONDITION_THEME = {
    "clear sky": "sunny",
    "few clouds": "cloudy",
    "scattered clouds": "cloudy",
    "broken clouds": "cloudy",
    "overcast clouds": "overcast",
    "light rain": "rainy",
    "moderate rain": "rainy",
    "heavy intensity rain": "rainy",
    "thunderstorm": "stormy",
    "light snow": "snowy",
    "snow": "snowy",
    "mist": "misty",
    "fog": "misty",
    "haze": "misty",
}


def condition_to_theme(description: str, icon_code: str) -> str:
    desc = description.lower()
    for key, theme in CONDITION_THEME.items():
        if key in desc:
            return theme
    # Fall back on icon code
    if icon_code.endswith("n"):
        return "night"
    return "default"


def owm_icon_url(icon_code: str) -> str:
    return f"https://openweathermap.org/img/wn/{icon_code}@2x.png"


def lucide_icon(icon_code: str) -> str:
    return ICON_MAP.get(icon_code, "cloud")


# ──────────────────────────────────────────────────────────────
#  Current weather
# ──────────────────────────────────────────────────────────────

def get_current_weather(city: str = None, lat: float = None, lon: float = None, unit: str = "C") -> dict | None:
    """Return parsed current-weather dict or None."""
    units = _units_param(unit)

    if lat is not None and lon is not None:
        cache_key = f"weather_current_ll_{lat:.4f}_{lon:.4f}_{units}"
        params = {"lat": lat, "lon": lon, "units": units}
    elif city:
        cache_key = f"weather_current_city_{city.lower().replace(' ', '_')}_{units}"
        params = {"q": city, "units": units}
    else:
        return None

    cached = cache.get(cache_key)
    if cached:
        return cached

    data = _get("/weather", params)
    if not data:
        return None

    parsed = _parse_current(data, unit)
    cache.set(cache_key, parsed, TTL)
    return parsed


def _parse_current(data: dict, unit: str) -> dict:
    icon_code = data["weather"][0]["icon"]
    description = data["weather"][0]["description"]
    unit_symbol = "°C" if unit == "C" else "°F"
    speed_unit = "m/s" if unit == "C" else "mph"

    # OWM 'timezone' is offset from UTC in seconds – apply it so times
    # are shown in the city's local time, not UTC.
    tz_offset = data.get("timezone", 0)          # seconds east of UTC
    sunrise_local = datetime.fromtimestamp(
        data["sys"]["sunrise"] + tz_offset, tz=dt_timezone.utc
    )
    sunset_local = datetime.fromtimestamp(
        data["sys"]["sunset"] + tz_offset, tz=dt_timezone.utc
    )

    # Format as 12-hour with AM/PM for readability
    def fmt(dt):
        h = dt.hour
        m = dt.minute
        ampm = "AM" if h < 12 else "PM"
        h12 = h % 12 or 12
        return f"{h12}:{m:02d} {ampm}"

    return {
        "city": data["name"],
        "country": data["sys"]["country"],
        "lat": data["coord"]["lat"],
        "lon": data["coord"]["lon"],
        "temp": round(data["main"]["temp"]),
        "feels_like": round(data["main"]["feels_like"]),
        "temp_min": round(data["main"]["temp_min"]),
        "temp_max": round(data["main"]["temp_max"]),
        "humidity": data["main"]["humidity"],
        "pressure": data["main"]["pressure"],
        "visibility": round(data.get("visibility", 0) / 1000, 1),  # km
        "wind_speed": round(data["wind"]["speed"], 1),
        "wind_deg": data["wind"].get("deg", 0),
        "description": description.capitalize(),
        "icon_code": icon_code,
        "icon_url": owm_icon_url(icon_code),
        "lucide_icon": lucide_icon(icon_code),
        "theme": condition_to_theme(description, icon_code),
        "unit": unit,
        "unit_symbol": unit_symbol,
        "speed_unit": speed_unit,
        "sunrise": fmt(sunrise_local),
        "sunset": fmt(sunset_local),
        "sunrise_ts": data["sys"]["sunrise"],
        "sunset_ts": data["sys"]["sunset"],
        "tz_offset": tz_offset,
        "timestamp": data["dt"],
    }


# ──────────────────────────────────────────────────────────────
#  5-day forecast (3-hour intervals → grouped by day)
# ──────────────────────────────────────────────────────────────

def get_forecast(city: str = None, lat: float = None, lon: float = None, unit: str = "C") -> dict | None:
    """Return hourly + daily forecast dicts or None."""
    units = _units_param(unit)

    if lat is not None and lon is not None:
        cache_key = f"weather_forecast_ll_{lat:.4f}_{lon:.4f}_{units}"
        params = {"lat": lat, "lon": lon, "units": units, "cnt": 40}
    elif city:
        cache_key = f"weather_forecast_city_{city.lower().replace(' ', '_')}_{units}"
        params = {"q": city, "units": units, "cnt": 40}
    else:
        return None

    cached = cache.get(cache_key)
    if cached:
        return cached

    data = _get("/forecast", params)
    if not data:
        return None

    parsed = _parse_forecast(data, unit)
    cache.set(cache_key, parsed, TTL)
    return parsed


def _parse_forecast(data: dict, unit: str) -> dict:
    unit_symbol = "°C" if unit == "C" else "°F"
    hourly = []
    daily: dict[str, dict] = {}

    for item in data["list"]:
        dt = datetime.fromtimestamp(item["dt"], tz=dt_timezone.utc)
        icon_code = item["weather"][0]["icon"]
        description = item["weather"][0]["description"]
        temp = round(item["main"]["temp"])
        pop = round(item.get("pop", 0) * 100)  # precipitation probability %

        hourly.append({
            "time": dt.strftime("%H:%M"),
            "time_label": dt.strftime("%I %p").lstrip("0"),
            "dt": item["dt"],
            "temp": temp,
            "description": description.capitalize(),
            "icon_code": icon_code,
            "icon_url": owm_icon_url(icon_code),
            "lucide_icon": lucide_icon(icon_code),
            "pop": pop,
        })

        day_key = dt.strftime("%Y-%m-%d")
        day_label = dt.strftime("%A")  # Monday, Tuesday …
        short_day = dt.strftime("%a")  # Mon, Tue …

        if day_key not in daily:
            daily[day_key] = {
                "date": day_key,
                "day": day_label,
                "short_day": short_day,
                "temps": [],
                "descriptions": [],
                "icons": [],
                "pops": [],
            }

        daily[day_key]["temps"].append(temp)
        daily[day_key]["descriptions"].append(description)
        daily[day_key]["icons"].append(icon_code)
        daily[day_key]["pops"].append(pop)

    # Aggregate daily summaries
    daily_list = []
    for day_data in list(daily.values())[:6]:
        temps = day_data["temps"]
        icons = day_data["icons"]
        # Most frequent icon
        icon_code = max(set(icons), key=icons.count)
        description = max(set(day_data["descriptions"]), key=day_data["descriptions"].count)
        daily_list.append({
            "date": day_data["date"],
            "day": day_data["day"],
            "short_day": day_data["short_day"],
            "temp_min": min(temps),
            "temp_max": max(temps),
            "description": description.capitalize(),
            "icon_code": icon_code,
            "icon_url": owm_icon_url(icon_code),
            "lucide_icon": lucide_icon(icon_code),
            "pop": max(day_data["pops"]),
        })

    return {
        "hourly": hourly[:24],
        "daily": daily_list,
        "unit_symbol": unit_symbol,
        "city": data["city"]["name"],
        "country": data["city"]["country"],
    }


# ──────────────────────────────────────────────────────────────
#  City search (geocoding)
# ──────────────────────────────────────────────────────────────

def search_cities(query: str) -> list[dict]:
    """Return up to 5 city suggestions for autocomplete."""
    if not query or len(query) < 2:
        return []

    cache_key = f"city_search_{query.lower().replace(' ', '_')}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # Try live geocoding first
    if _api_key():
        try:
            resp = requests.get(
                "https://api.openweathermap.org/geo/1.0/direct",
                params={"q": query, "limit": 5, "appid": _api_key()},
                timeout=5,
            )
            resp.raise_for_status()
            results = []
            for item in resp.json():
                results.append({
                    "city": item["name"],
                    "country": item.get("country", ""),
                    "state": item.get("state", ""),
                    "lat": item["lat"],
                    "lon": item["lon"],
                    "label": f"{item['name']}{', ' + item.get('state','') if item.get('state') else ''}, {item.get('country','')}",
                })
            if results:
                cache.set(cache_key, results, 300)
                return results
        except Exception as exc:
            logger.warning("City search failed: %s", exc)

    # Offline fallback: built-in city list (demo/backup mode)
    return _local_city_search(query)


# A small offline catalogue so search works even when the geocoding
# API is unavailable (e.g. key pending activation).
_LOCAL_CITIES = [
    ("Mumbai", "IN", 19.0760, 72.8777), ("Delhi", "IN", 28.7041, 77.1025),
    ("Phagwara", "IN", 31.2242, 75.7698), ("Jalandhar", "IN", 31.3260, 75.5762),
    ("Ludhiana", "IN", 30.9010, 75.8573), ("Amritsar", "IN", 31.6340, 74.8723),
    ("Chandigarh", "IN", 30.7333, 76.7794), ("Pune", "IN", 18.5204, 73.8567),
    ("Bengaluru", "IN", 12.9716, 77.5946), ("Hyderabad", "IN", 17.3850, 78.4867),
    ("Chennai", "IN", 13.0827, 80.2707), ("Kolkata", "IN", 22.5726, 88.3639),
    ("Jaipur", "IN", 26.9124, 75.7873), ("Ahmedabad", "IN", 23.0225, 72.5714),
    ("London", "GB", 51.5074, -0.1278), ("Paris", "FR", 48.8566, 2.3522),
    ("New York", "US", 40.7128, -74.0060), ("Tokyo", "JP", 35.6762, 139.6503),
    ("Dubai", "AE", 25.2048, 55.2708), ("Singapore", "SG", 1.3521, 103.8198),
    ("Sydney", "AU", -33.8688, 151.2093), ("Toronto", "CA", 43.6532, -79.3832),
    ("Berlin", "DE", 52.5200, 13.4050), ("Madrid", "ES", 40.4168, -3.7038),
    ("Rome", "IT", 41.9028, 12.4964), ("Moscow", "RU", 55.7558, 37.6173),
    ("Beijing", "CN", 39.9042, 116.4074), ("Seoul", "KR", 37.5665, 126.9780),
    ("Bangkok", "TH", 13.7563, 100.5018), ("Jakarta", "ID", -6.2088, 106.8456),
    ("Karachi", "PK", 24.8607, 67.0011), ("Lahore", "PK", 31.5204, 74.3587),
    ("Dhaka", "BD", 23.8103, 90.4125), ("Kathmandu", "NP", 27.7172, 85.3240),
    ("Colombo", "LK", 6.9271, 79.8612), ("Kabul", "AF", 34.5553, 69.2075),
]


def _local_city_search(query: str) -> list[dict]:
    q = query.lower()
    matches = [
        {"city": name, "country": cc, "state": "", "lat": lat, "lon": lon, "label": f"{name}, {cc}"}
        for name, cc, lat, lon in _LOCAL_CITIES
        if q in name.lower()
    ]
    return matches[:5]


# ──────────────────────────────────────────────────────────────
#  Reverse geocoding (coordinates → city name)
# ──────────────────────────────────────────────────────────────

def reverse_geocode(lat: float, lon: float) -> dict | None:
    if not _api_key():
        return None
    try:
        resp = requests.get(
            "https://api.openweathermap.org/geo/1.0/reverse",
            params={"lat": lat, "lon": lon, "limit": 1, "appid": _api_key()},
            timeout=5,
        )
        resp.raise_for_status()
        items = resp.json()
        if items:
            return {"city": items[0]["name"], "country": items[0].get("country", "")}
    except Exception as exc:
        logger.warning("Reverse geocode failed: %s", exc)
    return None
