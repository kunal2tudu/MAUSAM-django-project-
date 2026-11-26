from django.contrib import admin
from .models import UserPreference, SavedLocation, WeatherAlert


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "preferred_city", "temperature_unit", "theme", "updated_at")
    list_filter = ("temperature_unit", "theme")
    search_fields = ("user__username", "preferred_city")


@admin.register(SavedLocation)
class SavedLocationAdmin(admin.ModelAdmin):
    list_display = ("user", "city_name", "country_code", "is_primary", "created_at")
    list_filter = ("country_code", "is_primary")
    search_fields = ("user__username", "city_name")


@admin.register(WeatherAlert)
class WeatherAlertAdmin(admin.ModelAdmin):
    list_display = ("city_name", "alert_type", "severity", "is_read", "created_at")
    list_filter = ("alert_type", "severity", "is_read")
    search_fields = ("city_name",)
