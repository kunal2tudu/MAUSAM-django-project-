from django.urls import path
from . import views

urlpatterns = [
    # Main pages
    path("", views.home, name="home"),
    path("forecast/", views.forecast_page, name="forecast"),
    path("locations/", views.locations_page, name="locations"),
    path("alerts/", views.alerts_page, name="alerts"),
    path("settings/", views.settings_page, name="settings"),
    path("profile/", views.profile_view, name="profile"),

    # Auth
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register_view, name="register"),

    # JSON API
    path("api/weather/", views.api_weather, name="api_weather"),
    path("api/forecast/", views.api_forecast, name="api_forecast"),
    path("api/search/", views.api_search, name="api_search"),
    path("api/geocode/", views.api_reverse_geocode, name="api_geocode"),
    path("api/unit/", views.api_set_unit, name="api_set_unit"),

    # Location actions
    path("locations/add/", views.add_location, name="add_location"),
    path("locations/<int:location_id>/remove/", views.remove_location, name="remove_location"),

    # Alert actions
    path("alerts/read/", views.mark_alerts_read, name="mark_alerts_read"),
]
