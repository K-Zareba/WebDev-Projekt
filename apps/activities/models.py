from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class ActivityPreference(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activity_preferences")
    activity_name = models.CharField(max_length=100)
    min_temp_c = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(60)])
    max_temp_c = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(60)])
    max_precipitation_mm = models.FloatField(validators=[MinValueValidator(0)])
    max_wind_speed_kmh = models.FloatField(validators=[MinValueValidator(0)])
    max_cloud_cover_pct = models.PositiveSmallIntegerField(validators=[MaxValueValidator(100)])

    class Meta:
        ordering = ["activity_name"]
        constraints = [models.UniqueConstraint(fields=["user", "activity_name"], name="uniq_user_activity")]
