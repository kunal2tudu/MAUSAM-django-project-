from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import UserPreference


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Required.")
    first_name = forms.CharField(max_length=50, required=False)
    last_name = forms.CharField(max_length=50, required=False)

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data.get("first_name", "")
        user.last_name = self.cleaned_data.get("last_name", "")
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """Thin subclass so we can add Bootstrap classes in the template."""
    pass


class PreferenceForm(forms.ModelForm):
    class Meta:
        model = UserPreference
        fields = [
            "preferred_city",
            "temperature_unit",
            "theme",
            "notifications_enabled",
            "weather_alerts_enabled",
            "show_hourly",
            "show_weekly",
            "show_insights",
        ]
        widgets = {
            "preferred_city": forms.TextInput(attrs={"placeholder": "e.g. Mumbai, London"}),
        }


class LocationSearchForm(forms.Form):
    query = forms.CharField(
        max_length=100,
        label="Search city",
        widget=forms.TextInput(attrs={"placeholder": "Search for a city…", "autocomplete": "off"}),
    )
