from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import UserMeasurement, WeatherReading


class WeatherReadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeatherReading
        fields = ["id", "reading_type", "valid_for", "fetched_at", "temperature_c",
                  "precipitation_mm", "wind_speed_kmh", "cloud_cover_pct", "source"]


class MeasurementSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = UserMeasurement
        fields = ["id", "location", "username", "measured_at", "temperature_c", "precipitation_mm",
                  "wind_speed_kmh", "cloud_cover_pct", "created_at"]
        read_only_fields = ["id", "location", "username", "created_at"]

    def validate_measured_at(self, value):
        now = timezone.now()
        if value > now + timedelta(minutes=5):
            raise serializers.ValidationError("Czas pomiaru nie może być z przyszłości.")
        if value < now - timedelta(hours=24):
            raise serializers.ValidationError("Pomiar może być zgłoszony najwyżej 24 godziny po wykonaniu.")
        return value
