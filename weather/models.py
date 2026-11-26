from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class UserPreference(models.Model):
    """Stores per-user display and notification preferences."""

    UNIT_CHOICES = [("C", "Celsius"), ("F", "Fahrenheit")]
    THEME_CHOICES = [("light", "Light"), ("dark", "Dark")]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="preferences"
    )
    preferred_city = models.CharField(max_length=100, blank=True, default="")
    preferred_lat = models.FloatField(null=True, blank=True)
    preferred_lon = models.FloatField(null=True, blank=True)
    temperature_unit = models.CharField(
        max_length=1, choices=UNIT_CHOICES, default="C"
    )
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default="light")
    notifications_enabled = models.BooleanField(default=True)
    weather_alerts_enabled = models.BooleanField(default=True)
    show_hourly = models.BooleanField(default=True)
    show_weekly = models.BooleanField(default=True)
    show_insights = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Preferences for {self.user.username}"


class SavedLocation(models.Model):
    """Cities saved/bookmarked by authenticated users."""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="saved_locations"
    )
    city_name = models.CharField(max_length=100)
    country_code = models.CharField(max_length=5)
    latitude = models.FloatField()
    longitude = models.FloatField()
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "city_name", "country_code")]
        ordering = ["-is_primary", "city_name"]

    def __str__(self):
        return f"{self.city_name}, {self.country_code} ({self.user.username})"


class WeatherAlert(models.Model):
    """Automatically generated weather alerts for logged-in users."""

    SEVERITY_CHOICES = [
        ("info", "Informational"),
        ("warning", "Warning"),
        ("danger", "Danger"),
    ]

    ALERT_TYPE_CHOICES = [
        ("rain", "Rain"),
        ("heat", "Extreme Heat"),
        ("cold", "Low Temperature"),
        ("wind", "Strong Winds"),
        ("uv", "High UV Index"),
        ("storm", "Storm"),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="weather_alerts", null=True, blank=True
    )
    city_name = models.CharField(max_length=100)
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPE_CHOICES)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default="info")
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.alert_type} alert for {self.city_name}"

    @property
    def is_active(self):
        if self.expires_at and self.expires_at < timezone.now():
            return False
        return True
