"""
Demo weather data — clearly labelled as sample, never presented as live weather.
Only used when DEMO_MODE = True (i.e. no API key configured).
"""

DEMO_WEATHER = {
    "city": "Mumbai",
    "country": "IN",
    "lat": 19.0760,
    "lon": 72.8777,
    "temp": 29,
    "feels_like": 32,
    "temp_min": 26,
    "temp_max": 31,
    "humidity": 78,
    "pressure": 1008,
    "visibility": 6.0,
    "wind_speed": 5.2,
    "wind_deg": 220,
    "description": "Partly cloudy",
    "icon_code": "02d",
    "icon_url": "https://openweathermap.org/img/wn/02d@2x.png",
    "lucide_icon": "cloud-sun",
    "theme": "cloudy",
    "unit": "C",
    "unit_symbol": "°C",
    "speed_unit": "m/s",
    # Mumbai local time (IST = UTC+5:30)
    "sunrise": "6:51 AM",
    "sunset":  "6:14 PM",
    "sunrise_ts": 1700017260,
    "sunset_ts":  1700062980,
    "tz_offset": 19800,   # IST = +5:30 = 19800 seconds
    "timestamp": 1700038800,
    "_demo": True,
}

DEMO_FORECAST = {
    "city": "Mumbai",
    "country": "IN",
    "unit_symbol": "°C",
    "_demo": True,
    "hourly": [
        {"time": f"{h:02d}:00", "time_label": f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}", "dt": 1700038800 + h * 3600,
         "temp": 27 + (h % 5), "description": "Partly cloudy", "icon_code": "02d",
         "icon_url": "https://openweathermap.org/img/wn/02d@2x.png", "lucide_icon": "cloud-sun", "pop": 10 if h < 12 else 40}
        for h in range(1, 25)
    ],
    "daily": [
        {"date": f"2024-11-{25 + i}", "day": day, "short_day": day[:3],
         "temp_min": 23 + i, "temp_max": 31 + i,
         "description": desc, "icon_code": icon,
         "icon_url": f"https://openweathermap.org/img/wn/{icon}@2x.png", "lucide_icon": "cloud", "pop": pop}
        for i, (day, desc, icon, pop) in enumerate([
            ("Monday", "Partly cloudy", "02d", 15),
            ("Tuesday", "Light rain", "10d", 65),
            ("Wednesday", "Sunny", "01d", 5),
            ("Thursday", "Cloudy", "03d", 20),
            ("Friday", "Thunderstorm", "11d", 80),
        ])
    ],
}
