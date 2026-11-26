"""
Smart weather recommendation engine.
All rules are derived from live weather data only.
"""


def generate_insights(weather: dict, forecast: dict | None = None) -> list[dict]:
    """
    Return a list of insight dicts:
        icon  – Lucide icon name
        text  – insight message
        type  – 'info' | 'warning' | 'danger' | 'positive'
    """
    insights = []

    temp        = weather.get("temp", 20)
    unit        = weather.get("unit", "C")
    humidity    = weather.get("humidity", 50)
    wind_speed  = weather.get("wind_speed", 0)
    description = weather.get("description", "").lower()
    visibility  = weather.get("visibility", 10)

    # ── Temperature ──────────────────────────────────────
    if unit == "C":
        if temp >= 38:
            insights.append({"icon": "thermometer", "type": "danger",
                "text": "Extreme heat today. Avoid direct sun exposure and drink plenty of water."})
        elif temp >= 33:
            insights.append({"icon": "sun", "type": "warning",
                "text": f"Very hot outside ({temp}°C). Stay hydrated and wear light clothing."})
        elif temp >= 26:
            insights.append({"icon": "sun", "type": "positive",
                "text": "Warm and pleasant. Great conditions for outdoor activities."})
        elif temp >= 18:
            insights.append({"icon": "cloud-sun", "type": "positive",
                "text": "Comfortable temperatures. A light jacket may come in handy later."})
        elif temp >= 10:
            insights.append({"icon": "wind", "type": "info",
                "text": "It's cool outside. Layer up before heading out."})
        elif temp >= 2:
            insights.append({"icon": "thermometer", "type": "warning",
                "text": f"Cold day ahead ({temp}°C). Wear warm clothing."})
        else:
            insights.append({"icon": "snowflake", "type": "danger",
                "text": "Very cold today. Wear a heavy coat, gloves, and cover exposed skin."})
    else:
        if temp >= 100:
            insights.append({"icon": "thermometer", "type": "danger",
                "text": "Extreme heat advisory. Stay indoors if possible and stay hydrated."})
        elif temp >= 92:
            insights.append({"icon": "sun", "type": "warning",
                "text": f"Very hot today ({temp}°F). Limit outdoor activity and drink plenty of fluids."})
        elif temp >= 79:
            insights.append({"icon": "sun", "type": "positive",
                "text": "Warm and sunny. Enjoy your day outside."})
        elif temp >= 64:
            insights.append({"icon": "cloud-sun", "type": "positive",
                "text": "Comfortable temperatures. Great day to be outside."})
        elif temp >= 50:
            insights.append({"icon": "wind", "type": "info",
                "text": "Cold outside. Bundle up with warm clothing."})
        elif temp >= 36:
            insights.append({"icon": "thermometer", "type": "warning",
                "text": f"Cold day ({temp}°F). Dress in heavy layers."})
        else:
            insights.append({"icon": "snowflake", "type": "danger",
                "text": "Freezing conditions. Wear heavy winter clothing and watch for ice."})

    # ── Precipitation ──────────────────────────────────────
    if any(w in description for w in ("storm", "thunder")):
        insights.append({"icon": "cloud-lightning", "type": "danger",
            "text": "Thunderstorm alert. Stay indoors and avoid open spaces."})
    elif any(w in description for w in ("heavy rain", "heavy intensity rain")):
        insights.append({"icon": "cloud-rain", "type": "warning",
            "text": "Heavy rain today. Carry an umbrella and avoid flood-prone areas."})
    elif any(w in description for w in ("rain", "drizzle", "shower")):
        insights.append({"icon": "umbrella", "type": "warning",
            "text": "Rain expected. Carry an umbrella and watch for slippery surfaces."})
    elif "snow" in description:
        insights.append({"icon": "snowflake", "type": "warning",
            "text": "Snowfall expected. Dress warmly and allow extra travel time."})

    # ── Wind ───────────────────────────────────────────────
    if unit == "C":
        if wind_speed >= 15:
            insights.append({"icon": "wind", "type": "warning",
                "text": f"Strong winds at {wind_speed} m/s. Secure loose outdoor items."})
        elif wind_speed >= 8:
            insights.append({"icon": "wind", "type": "info",
                "text": f"Moderate winds today ({wind_speed} m/s). Hold onto your hat!"})
    else:
        if wind_speed >= 35:
            insights.append({"icon": "wind", "type": "warning",
                "text": f"Strong winds at {wind_speed} mph. Secure outdoor furniture."})
        elif wind_speed >= 15:
            insights.append({"icon": "wind", "type": "info",
                "text": f"Breezy conditions today ({wind_speed} mph)."})

    # ── Humidity ───────────────────────────────────────────
    if humidity >= 85:
        insights.append({"icon": "droplets", "type": "info",
            "text": "High humidity today. It will feel warmer than the actual temperature."})
    elif humidity <= 25:
        insights.append({"icon": "droplets", "type": "info",
            "text": "Low humidity. Keep your skin moisturised and drink extra water."})

    # ── Visibility ─────────────────────────────────────────
    if visibility < 1:
        insights.append({"icon": "eye-off", "type": "danger",
            "text": "Very low visibility. Drive carefully and use fog lights."})
    elif visibility < 3:
        insights.append({"icon": "eye", "type": "warning",
            "text": "Reduced visibility. Exercise caution on the roads."})

    # ── Clear/great day ────────────────────────────────────
    if not insights or all(i["type"] in ("positive", "info") for i in insights):
        if any(w in description for w in ("clear", "sunny", "few clouds")):
            if unit == "C" and 18 <= temp <= 28:
                insights.insert(0, {"icon": "sun", "type": "positive",
                    "text": "Beautiful day ahead. Perfect for a walk or outdoor plans."})

    return insights[:4]


def generate_alerts(weather: dict) -> list[dict]:
    """
    Generate weather alerts from live data for ALL users (authenticated or not).
    Alerts appear as banners on the homepage AND are saved to DB for logged-in users.

    Returns list of dicts with keys: type, severity, message, icon
    """
    alerts = []

    temp        = weather.get("temp", 20)
    unit        = weather.get("unit", "C")
    wind_speed  = weather.get("wind_speed", 0)
    description = weather.get("description", "").lower()
    humidity    = weather.get("humidity", 50)
    visibility  = weather.get("visibility", 10)

    # ── Heat ───────────────────────────────────────────────
    if unit == "C":
        if temp >= 38:
            alerts.append({"type": "heat", "severity": "danger", "icon": "thermometer",
                "message": f"Extreme heat warning: {temp}°C. Avoid outdoor activity and stay hydrated."})
        elif temp >= 33:
            alerts.append({"type": "heat", "severity": "warning", "icon": "sun",
                "message": f"High temperature alert: {temp}°C. Carry water and limit sun exposure."})
    else:
        if temp >= 100:
            alerts.append({"type": "heat", "severity": "danger", "icon": "thermometer",
                "message": f"Extreme heat warning: {temp}°F. Stay indoors and hydrate frequently."})
        elif temp >= 92:
            alerts.append({"type": "heat", "severity": "warning", "icon": "sun",
                "message": f"High temperature alert: {temp}°F. Limit outdoor activity."})

    # ── Cold ───────────────────────────────────────────────
    if unit == "C":
        if temp <= 0:
            alerts.append({"type": "cold", "severity": "danger", "icon": "snowflake",
                "message": f"Freezing temperatures: {temp}°C. Watch for ice and dress warmly."})
        elif temp <= 5:
            alerts.append({"type": "cold", "severity": "warning", "icon": "thermometer",
                "message": f"Near-freezing conditions: {temp}°C. Wear warm layers."})
    else:
        if temp <= 32:
            alerts.append({"type": "cold", "severity": "danger", "icon": "snowflake",
                "message": f"Freezing temperatures: {temp}°F. Watch for black ice."})
        elif temp <= 41:
            alerts.append({"type": "cold", "severity": "warning", "icon": "thermometer",
                "message": f"Near-freezing conditions: {temp}°F. Wear warm layers."})

    # ── Wind ───────────────────────────────────────────────
    if unit == "C":
        if wind_speed >= 15:
            alerts.append({"type": "wind", "severity": "warning", "icon": "wind",
                "message": f"Strong wind advisory: {wind_speed} m/s. Secure outdoor items."})
        elif wind_speed >= 10:
            alerts.append({"type": "wind", "severity": "info", "icon": "wind",
                "message": f"Moderate winds: {wind_speed} m/s. Take extra care outdoors."})
    else:
        if wind_speed >= 35:
            alerts.append({"type": "wind", "severity": "warning", "icon": "wind",
                "message": f"Strong wind advisory: {wind_speed} mph. Secure outdoor items."})
        elif wind_speed >= 20:
            alerts.append({"type": "wind", "severity": "info", "icon": "wind",
                "message": f"Moderate winds: {wind_speed} mph. Take extra care outdoors."})

    # ── Rain / storms ──────────────────────────────────────
    if any(w in description for w in ("storm", "thunder", "heavy rain")):
        alerts.append({"type": "rain", "severity": "danger", "icon": "cloud-lightning",
            "message": "Severe weather alert. Thunderstorms or heavy rain expected. Stay indoors."})
    elif any(w in description for w in ("rain", "drizzle", "shower")):
        alerts.append({"type": "rain", "severity": "info", "icon": "cloud-rain",
            "message": "Rain in the forecast. Carry an umbrella before you head out."})

    # ── Snow ───────────────────────────────────────────────
    if "snow" in description:
        alerts.append({"type": "rain", "severity": "warning", "icon": "snowflake",
            "message": "Snowfall expected. Allow extra travel time and dress warmly."})

    # ── Low visibility ─────────────────────────────────────
    if visibility < 1:
        alerts.append({"type": "wind", "severity": "danger", "icon": "eye-off",
            "message": f"Very low visibility: {visibility} km. Avoid driving if possible."})
    elif visibility < 3:
        alerts.append({"type": "wind", "severity": "warning", "icon": "eye",
            "message": f"Reduced visibility: {visibility} km. Drive with extra caution."})

    # ── High humidity ───────────────────────────────────────
    if humidity >= 90:
        alerts.append({"type": "heat", "severity": "info", "icon": "droplets",
            "message": f"Very high humidity ({humidity}%). It will feel significantly hotter outside."})

    return alerts
