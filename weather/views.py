import json
import logging
from django.core.serializers.json import DjangoJSONEncoder

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods, require_POST

from .forms import RegisterForm, LoginForm, PreferenceForm, LocationSearchForm
from .models import UserPreference, SavedLocation, WeatherAlert
from .recommendations import generate_insights, generate_alerts
from .services import (
    get_current_weather,
    get_forecast,
    search_cities,
    reverse_geocode,
)
from .demo_data import DEMO_WEATHER, DEMO_FORECAST

logger = logging.getLogger(__name__)

API_CONFIGURED = bool(settings.OPENWEATHER_API_KEY)
DEMO_MODE = getattr(settings, "DEMO_MODE", not API_CONFIGURED)

# ──────────────────────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────────────────────

def _get_or_create_prefs(user) -> "UserPreference":
    prefs, _ = UserPreference.objects.get_or_create(user=user)
    return prefs


def _unit_for_request(request):
    """Return temperature unit: session overrides preference."""
    if request.user.is_authenticated:
        prefs = _get_or_create_prefs(request.user)
        return prefs.temperature_unit
    return request.session.get("temperature_unit", "C")


def _resolve_location(request):
    """Return (city, lat, lon) tuple from query params / prefs / session."""
    city = request.GET.get("city", "").strip()
    lat_raw = request.GET.get("lat", "")
    lon_raw = request.GET.get("lon", "")

    try:
        lat = float(lat_raw) if lat_raw else None
        lon = float(lon_raw) if lon_raw else None
    except ValueError:
        lat = lon = None

    # If neither provided, check user preferences or session
    if not city and lat is None:
        if request.user.is_authenticated:
            prefs = _get_or_create_prefs(request.user)
            if prefs.preferred_lat and prefs.preferred_lon:
                lat = prefs.preferred_lat
                lon = prefs.preferred_lon
            elif prefs.preferred_city:
                city = prefs.preferred_city
        if not city and lat is None:
            city = request.session.get("last_city", "London")

    return city, lat, lon


# ──────────────────────────────────────────────────────────────
#  Home
# ──────────────────────────────────────────────────────────────

def _make_demo(unit):
    """Return a deep-copied, unit-adjusted demo weather + forecast pair."""
    import copy
    weather = copy.deepcopy(DEMO_WEATHER)
    weather["unit"] = unit
    weather["unit_symbol"] = "°C" if unit == "C" else "°F"
    weather["speed_unit"] = "m/s" if unit == "C" else "mph"
    forecast = copy.deepcopy(DEMO_FORECAST)
    forecast["unit_symbol"] = weather["unit_symbol"]
    return weather, forecast, True   # True = is_demo


def home(request):
    city, lat, lon = _resolve_location(request)
    unit = _unit_for_request(request)
    is_demo = False

    if DEMO_MODE:
        weather, forecast, is_demo = _make_demo(unit)
    else:
        weather = get_current_weather(city=city, lat=lat, lon=lon, unit=unit)
        forecast = get_forecast(city=city, lat=lat, lon=lon, unit=unit) if weather else None
        # API key present but call failed (e.g. key not yet activated) → show demo
        if weather is None:
            weather, forecast, is_demo = _make_demo(unit)

    if weather:
        request.session["last_city"] = weather["city"]
        insights = generate_insights(weather, forecast)
        alerts = generate_alerts(weather)   # generated for ALL users (guests see banners)
    else:
        insights = []
        alerts = []

    # ── Save alerts to DB for every authenticated user ────
    # Uses get_or_create so a fresh account gets preferences automatically.
    # Alerts are saved regardless of whether this is demo data, so the
    # alerts page is always useful once a user signs in.
    if request.user.is_authenticated and weather:
        prefs = _get_or_create_prefs(request.user)   # auto-creates if missing
        if prefs.weather_alerts_enabled:
            # Wipe stale unread alerts for this city to avoid duplicates,
            # then write the fresh set.
            WeatherAlert.objects.filter(
                user=request.user,
                city_name=weather["city"],
                is_read=False
            ).delete()
            for alert in alerts:
                WeatherAlert.objects.create(
                    user=request.user,
                    city_name=weather["city"],
                    alert_type=alert["type"],
                    severity=alert["severity"],
                    message=alert["message"],
                )

    saved_locations = []
    location_already_saved = False
    theme = "light"
    if request.user.is_authenticated:
        prefs = _get_or_create_prefs(request.user)
        saved_qs = SavedLocation.objects.filter(user=request.user)
        saved_locations = list(
            saved_qs.values("id", "city_name", "country_code", "latitude", "longitude")
        )
        theme = prefs.theme
        # Check if current city is already in saved locations
        if weather:
            location_already_saved = saved_qs.filter(
                city_name=weather["city"],
                country_code=weather["country"]
            ).exists()

    return render(
        request,
        "weather/home.html",
        {
            "weather": weather,
            "forecast": forecast,
            "insights": insights,
            "alerts": alerts,
            "saved_locations": json.dumps(saved_locations),
            "location_already_saved": location_already_saved,
            "api_configured": API_CONFIGURED,
            "demo_mode": is_demo,
            "api_error": API_CONFIGURED and is_demo,
            "unit": unit,
            "theme": theme,
            "page": "home",
        },
    )


# ──────────────────────────────────────────────────────────────
#  Forecast page
# ──────────────────────────────────────────────────────────────

def forecast_page(request):
    city, lat, lon = _resolve_location(request)
    unit = _unit_for_request(request)
    is_demo = False

    if DEMO_MODE:
        weather, forecast, is_demo = _make_demo(unit)
    else:
        weather = get_current_weather(city=city, lat=lat, lon=lon, unit=unit)
        forecast = get_forecast(city=city, lat=lat, lon=lon, unit=unit) if weather else None
        if weather is None:
            weather, forecast, is_demo = _make_demo(unit)

    if weather:
        request.session["last_city"] = weather["city"]

    theme = "light"
    if request.user.is_authenticated:
        prefs = _get_or_create_prefs(request.user)
        theme = prefs.theme

    forecast_hourly_json = json.dumps(forecast["hourly"], cls=DjangoJSONEncoder) if forecast else "[]"

    return render(
        request,
        "weather/forecast.html",
        {
            "weather": weather,
            "forecast": forecast,
            "forecast_hourly_json": forecast_hourly_json,
            "api_configured": API_CONFIGURED,
            "demo_mode": is_demo,
            "api_error": API_CONFIGURED and is_demo,
            "unit": unit,
            "theme": theme,
            "page": "forecast",
        },
    )


# ──────────────────────────────────────────────────────────────
#  Saved locations
# ──────────────────────────────────────────────────────────────

@login_required
def locations_page(request):
    unit = _unit_for_request(request)
    saved = SavedLocation.objects.filter(user=request.user)

    location_data = []
    for loc in saved:
        weather = get_current_weather(lat=loc.latitude, lon=loc.longitude, unit=unit)
        location_data.append({"location": loc, "weather": weather})

    prefs = _get_or_create_prefs(request.user)

    return render(
        request,
        "weather/locations.html",
        {
            "location_data": location_data,
            "unit": unit,
            "theme": prefs.theme,
            "page": "locations",
        },
    )


@login_required
@require_POST
def add_location(request):
    try:
        body = json.loads(request.body)
        city = body.get("city", "").strip()
        country = body.get("country", "").strip().upper()
        lat = float(body.get("lat", 0))
        lon = float(body.get("lon", 0))
    except (ValueError, KeyError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid data."}, status=400)

    if not city:
        return JsonResponse({"error": "City name required."}, status=400)

    if SavedLocation.objects.filter(user=request.user, city_name=city, country_code=country).exists():
        return JsonResponse({"error": "Location already saved.", "already_exists": True}, status=200)

    loc = SavedLocation.objects.create(
        user=request.user,
        city_name=city,
        country_code=country,
        latitude=lat,
        longitude=lon,
    )
    return JsonResponse({"success": True, "id": loc.id, "city": city, "country": country})


@login_required
@require_POST
def remove_location(request, location_id):
    loc = get_object_or_404(SavedLocation, id=location_id, user=request.user)
    loc.delete()
    return JsonResponse({"success": True})


# ──────────────────────────────────────────────────────────────
#  Alerts
# ──────────────────────────────────────────────────────────────

@login_required
def alerts_page(request):
    all_alerts = WeatherAlert.objects.filter(user=request.user).order_by("-created_at")
    unread_count = all_alerts.filter(is_read=False).count()
    alerts = all_alerts[:50]

    prefs = _get_or_create_prefs(request.user)

    return render(
        request,
        "weather/alerts.html",
        {
            "alerts": alerts,
            "unread_count": unread_count,
            "theme": prefs.theme,
            "page": "alerts",
        },
    )


@login_required
@require_POST
def mark_alerts_read(request):
    WeatherAlert.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return JsonResponse({"success": True})


# ──────────────────────────────────────────────────────────────
#  Settings
# ──────────────────────────────────────────────────────────────

@login_required
def settings_page(request):
    prefs = _get_or_create_prefs(request.user)

    if request.method == "POST":
        form = PreferenceForm(request.POST, instance=prefs)
        if form.is_valid():
            form.save()
            messages.success(request, "Settings saved successfully.")
            return redirect("settings")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PreferenceForm(instance=prefs)

    return render(
        request,
        "weather/settings.html",
        {
            "form": form,
            "prefs": prefs,
            "theme": prefs.theme,
            "page": "settings",
        },
    )


# ──────────────────────────────────────────────────────────────
#  Auth
# ──────────────────────────────────────────────────────────────

def register_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create preferences with alerts ON by default
            UserPreference.objects.create(
                user=user,
                weather_alerts_enabled=True,
                notifications_enabled=True,
            )
            login(request, user)
            messages.success(request, f"Welcome to Mausam, {user.first_name or user.username}!")
            return redirect("home")
    else:
        form = RegisterForm()

    return render(request, "registration/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next") or "home"
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            return redirect(next_url)
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm(request)

    return render(request, "registration/login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("login")


# ──────────────────────────────────────────────────────────────
#  Profile
# ──────────────────────────────────────────────────────────────

@login_required
def profile_view(request):
    prefs = _get_or_create_prefs(request.user)

    if request.method == "POST":
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()

        user = request.user
        user.first_name = first_name
        user.last_name = last_name
        if email:
            user.email = email
        user.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")

    return render(
        request,
        "weather/profile.html",
        {
            "prefs": prefs,
            "theme": prefs.theme,
            "page": "profile",
        },
    )


# ──────────────────────────────────────────────────────────────
#  API endpoints (JSON)
# ──────────────────────────────────────────────────────────────

def api_weather(request):
    """JSON endpoint: returns current weather for client-side refresh."""
    city = request.GET.get("city", "").strip()
    lat_raw = request.GET.get("lat", "")
    lon_raw = request.GET.get("lon", "")
    unit = request.GET.get("unit", _unit_for_request(request))

    try:
        lat = float(lat_raw) if lat_raw else None
        lon = float(lon_raw) if lon_raw else None
    except ValueError:
        lat = lon = None

    if not city and lat is None:
        city = "London"

    weather = get_current_weather(city=city, lat=lat, lon=lon, unit=unit)
    if weather is None:
        return JsonResponse({"error": "Could not retrieve weather data."}, status=503)

    return JsonResponse(weather)


def api_forecast(request):
    city = request.GET.get("city", "").strip()
    lat_raw = request.GET.get("lat", "")
    lon_raw = request.GET.get("lon", "")
    unit = request.GET.get("unit", _unit_for_request(request))

    try:
        lat = float(lat_raw) if lat_raw else None
        lon = float(lon_raw) if lon_raw else None
    except ValueError:
        lat = lon = None

    if not city and lat is None:
        city = "London"

    forecast = get_forecast(city=city, lat=lat, lon=lon, unit=unit)
    if forecast is None:
        return JsonResponse({"error": "Could not retrieve forecast data."}, status=503)

    return JsonResponse(forecast)


def api_search(request):
    query = request.GET.get("q", "").strip()
    results = search_cities(query)
    return JsonResponse({"results": results})


def api_reverse_geocode(request):
    try:
        lat = float(request.GET.get("lat", ""))
        lon = float(request.GET.get("lon", ""))
    except ValueError:
        return JsonResponse({"error": "Invalid coordinates."}, status=400)

    result = reverse_geocode(lat, lon)
    if result is None:
        return JsonResponse({"error": "Could not resolve location."}, status=503)
    return JsonResponse(result)


def api_set_unit(request):
    unit = request.GET.get("unit", "C").upper()
    if unit not in ("C", "F"):
        return JsonResponse({"error": "Invalid unit."}, status=400)
    if request.user.is_authenticated:
        prefs = _get_or_create_prefs(request.user)
        prefs.temperature_unit = unit
        prefs.save(update_fields=["temperature_unit"])
    request.session["temperature_unit"] = unit
    return JsonResponse({"success": True, "unit": unit})
