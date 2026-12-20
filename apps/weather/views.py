from datetime import datetime, timedelta, timezone as dt_tz
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.locations.errors import ExternalServiceError
from apps.locations.models import Location
from apps.locations.permissions import IsOwnerOrAdmin

from .models import UserMeasurement, WeatherReading
from .serializers import MeasurementSerializer, WeatherReadingSerializer
from .services import weather_provider as provider


def _parse_valid_for(value):
    if len(value) == 10:  # data dobowa -> południe UTC
        return datetime.fromisoformat(value).replace(hour=12, tzinfo=dt_tz.utc)
    return datetime.fromisoformat(value).replace(tzinfo=dt_tz.utc)



class CurrentWeatherView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=WeatherReadingSerializer, summary="Aktualna pogoda dla lokalizacji")
    def get(self, request, pk):
        loc = get_object_or_404(Location, pk=pk)
        try:
            data = provider.fetch_current(float(loc.latitude), float(loc.longitude))
        except ExternalServiceError as exc:
            return Response({"error": {"code": 502, "message": str(exc), "details": None}}, status=502)
        data["valid_for"] = _parse_valid_for(data["valid_for"])
        reading = WeatherReading.objects.create(location=loc, reading_type=WeatherReading.CURRENT, **data)
        return Response({"location": loc.name, **WeatherReadingSerializer(reading).data})


class ForecastView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(parameters=[OpenApiParameter("days", int, description="Liczba dni (1-16), domyślnie 7")], responses=OpenApiTypes.OBJECT,
                   summary="Prognoza pogody na kolejne dni")
    def get(self, request, pk):
        loc = get_object_or_404(Location, pk=pk)
        raw = request.query_params.get("days", "7")
        try:
            days = int(raw)
        except ValueError:
            raise ValidationError({"days": "Parametr musi być liczbą całkowitą."})
        if not 1 <= days <= 16:
            raise ValidationError({"days": "Dozwolony zakres to 1-16."})
        try:
            items = provider.fetch_forecast(float(loc.latitude), float(loc.longitude), days)
        except ExternalServiceError as exc:
            return Response({"error": {"code": 502, "message": str(exc), "details": None}}, status=502)
        readings = [WeatherReading(location=loc, reading_type=WeatherReading.FORECAST,
                                   **{**i, "valid_for": _parse_valid_for(i["valid_for"])}) for i in items]
        WeatherReading.objects.bulk_create(readings)
        return Response({"location": loc.name, "days": days,
                         "forecast": [{"date": i["valid_for"], **{k: v for k, v in i.items() if k != "valid_for"}}
                                      for i in items]})


class MeasurementListCreateView(generics.ListCreateAPIView):
    """GET: pomiary z lokalizacji (domyślnie z ostatnich 24 h). POST: dodanie pomiaru (zalogowany)."""
    serializer_class = MeasurementSerializer

    def _location(self):
        return get_object_or_404(Location, pk=self.kwargs["pk"])

    def get_queryset(self):
        hours = self.request.query_params.get("hours", "24")
        try:
            hours = int(hours)
        except ValueError:
            raise ValidationError({"hours": "Parametr musi być liczbą całkowitą."})
        if not 1 <= hours <= 720:
            raise ValidationError({"hours": "Dozwolony zakres to 1-720."})
        since = timezone.now() - timedelta(hours=hours)
        return UserMeasurement.objects.filter(location=self._location(), measured_at__gte=since).select_related("user")

    def perform_create(self, serializer):
        loc = self._location()
        serializer.save(user=self.request.user, location=loc)


class MeasurementDeleteView(generics.DestroyAPIView):
    queryset = UserMeasurement.objects.all()
    serializer_class = MeasurementSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]


class HistoryView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(parameters=[OpenApiParameter("location_id", int), OpenApiParameter("from", str),
                               OpenApiParameter("to", str)],
                   responses=WeatherReadingSerializer(many=True), summary="Historia zapisanych odczytów")
    def get(self, request):
        p = request.query_params
        if "location_id" not in p:
            raise ValidationError({"location_id": "Parametr jest wymagany."})
        try:
            qs = WeatherReading.objects.filter(location_id=int(p["location_id"]))
        except ValueError:
            raise ValidationError({"location_id": "Parametr musi być liczbą całkowitą."})
        for key, lookup in (("from", "fetched_at__date__gte"), ("to", "fetched_at__date__lte")):
            if key in p:
                try:
                    qs = qs.filter(**{lookup: datetime.strptime(p[key], "%Y-%m-%d").date()})
                except ValueError:
                    raise ValidationError({key: "Oczekiwany format daty: RRRR-MM-DD."})
        return Response(WeatherReadingSerializer(qs[:500], many=True).data)
