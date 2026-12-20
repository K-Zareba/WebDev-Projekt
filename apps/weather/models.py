from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class WeatherReading(models.Model):
    CURRENT = "current"
    FORECAST = "forecast"
    TYPES = [(CURRENT, "Aktualna"), (FORECAST, "Prognoza")]

    location = models.ForeignKey("locations.Location", on_delete=models.CASCADE, related_name="readings")
    reading_type = models.CharField(max_length=16, choices=TYPES)
    fetched_at = models.DateTimeField(auto_now_add=True)
    valid_for = models.DateTimeField()
    temperature_c = models.FloatField(null=True, blank=True)
    precipitation_mm = models.FloatField(null=True, blank=True)
    wind_speed_kmh = models.FloatField(null=True, blank=True)
    cloud_cover_pct = models.PositiveSmallIntegerField(null=True, blank=True)
    source = models.CharField(max_length=100, default="open-meteo")

    class Meta:
        ordering = ["-fetched_at"]
        indexes = [models.Index(fields=["location", "reading_type", "valid_for"])]


class UserMeasurement(models.Model):
    """Rzeczywisty pomiar wykonany przez użytkownika."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="measurements")
    location = models.ForeignKey("locations.Location", on_delete=models.CASCADE, related_name="measurements")
    measured_at = models.DateTimeField(default=timezone.now)
    temperature_c = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(60)])
    precipitation_mm = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0)])
    wind_speed_kmh = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0)])
    cloud_cover_pct = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(100)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-measured_at"]
        indexes = [models.Index(fields=["location", "measured_at"])]
