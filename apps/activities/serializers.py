from rest_framework import serializers

from .models import ActivityPreference


class ActivityPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityPreference
        fields = ["id", "activity_name", "min_temp_c", "max_temp_c", "max_precipitation_mm",
                  "max_wind_speed_kmh", "max_cloud_cover_pct"]

    def validate_activity_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Nazwa aktywności nie może być pusta.")
        user = self.context["request"].user
        qs = ActivityPreference.objects.filter(user=user, activity_name__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Masz już preferencje dla tej aktywności.")
        return value

    def validate(self, attrs):
        lo = attrs.get("min_temp_c", getattr(self.instance, "min_temp_c", None))
        hi = attrs.get("max_temp_c", getattr(self.instance, "max_temp_c", None))
        if lo is not None and hi is not None and lo >= hi:
            raise serializers.ValidationError({"min_temp_c": "Musi być mniejsza niż max_temp_c."})
        return attrs
