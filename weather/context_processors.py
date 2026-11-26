"""
Context processors – values available in every template.
"""

from .models import WeatherAlert


def unread_alerts(request):
    """Add unread_alert_count to every template context."""
    if request.user.is_authenticated:
        count = WeatherAlert.objects.filter(user=request.user, is_read=False).count()
        return {"unread_alert_count": count if count > 0 else 0}
    return {"unread_alert_count": 0}
