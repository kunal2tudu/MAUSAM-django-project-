# Mausam — Personalized Weather Homepage

> **Weather that understands your day.**

A complete, production-quality Django weather application with smart automation, personalized recommendations, and a polished responsive UI.

---

## Features

- **Live weather** via OpenWeatherMap API (current + 5-day forecast)
- **Auto location detection** using the browser Geolocation API
- **City search** with autocomplete
- **Smart recommendations** generated from real weather data
- **Weather alerts** automatically created when conditions warrant
- **Personalized preferences** (unit, theme, default city, alert settings)
- **Saved locations** with per-city weather cards
- **Forecast page** with Chart.js temperature and precipitation charts
- **User accounts** (register, login, profile, settings)
- **Light / dark theme** with persistence
- **Fully responsive** (desktop, tablet, mobile)
- **Demo mode** when no API key is configured

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in:

```
DJANGO_SECRET_KEY=<generate one>
OPENWEATHER_API_KEY=<your key>
```

Get a free API key at: https://openweathermap.org/api

### 3. Run migrations

```bash
python manage.py migrate
```

### 4. Create an admin account

```bash
python manage.py createsuperuser
```

Or use the default credentials created for development:
- **Username:** `admin`
- **Password:** `mausam2024`

> Change this immediately for any real deployment.

### 5. Start the development server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

---

## Project Structure

```
mausam/
├── config/                  Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py / asgi.py
│
├── weather/                 Main app
│   ├── models.py            UserPreference, SavedLocation, WeatherAlert
│   ├── views.py             All page and API views
│   ├── urls.py              URL routing
│   ├── services.py          OpenWeatherMap API integration
│   ├── recommendations.py   Smart insight + alert generation engine
│   ├── forms.py             Auth and preference forms
│   ├── demo_data.py         Sample data for demo mode
│   ├── context_processors.py
│   │
│   ├── templates/
│   │   ├── base.html
│   │   ├── weather/
│   │   │   ├── home.html
│   │   │   ├── forecast.html
│   │   │   ├── locations.html
│   │   │   ├── alerts.html
│   │   │   ├── settings.html
│   │   │   ├── profile.html
│   │   │   └── setup.html
│   │   └── registration/
│   │       ├── login.html
│   │       └── register.html
│   │
│   └── static/
│       ├── css/
│       │   ├── style.css
│       │   └── responsive.css
│       └── js/
│           ├── main.js
│           ├── weather.js
│           └── charts.js
│
├── requirements.txt
├── .env.example
└── manage.py
```

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | Yes | Django secret key |
| `OPENWEATHER_API_KEY` | Yes (for live weather) | OpenWeatherMap API key |
| `DJANGO_DEBUG` | No | `True` or `False` (default: `True`) |
| `DJANGO_ALLOWED_HOSTS` | No | Comma-separated hosts (default: `127.0.0.1,localhost`) |
| `DEMO_MODE` | No | `True` to force demo data (auto-enabled if no API key) |

---

## Demo Mode

If no `OPENWEATHER_API_KEY` is set, the application runs in demo mode with clearly labelled sample data. All UI functionality still works. A yellow banner appears on weather pages to indicate demo mode.

---

## Admin Panel

Access the Django admin at http://127.0.0.1:8000/admin/

---

## API Endpoints (JSON)

| Endpoint | Description |
|---|---|
| `GET /api/weather/?city=London` | Current weather for a city |
| `GET /api/weather/?lat=51.5&lon=-0.1` | Current weather by coordinates |
| `GET /api/forecast/?city=London` | 5-day forecast |
| `GET /api/search/?q=Mumb` | City search/autocomplete |
| `GET /api/geocode/?lat=19.07&lon=72.87` | Reverse geocoding |
| `GET /api/unit/?unit=C` | Set temperature unit |
