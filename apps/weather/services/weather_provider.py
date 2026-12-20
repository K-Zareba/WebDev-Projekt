"""Klient zewnętrznego API pogodowego (Open-Meteo)."""
import requests
from django.conf import settings

from apps.locations.errors import ExternalServiceError


def _get(url, params):
    try:
        resp = requests.get(url, params=params, timeout=settings.WEATHER_HTTP_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise ExternalServiceError("Zewnętrzny serwis pogodowy jest niedostępny.") from exc


def geocode(query, count=5):
    data = _get(settings.OPEN_METEO_GEOCODING_URL,
                {"name": query, "count": count, "language": "pl", "format": "json"})
    return [
        {"name": r["name"], "country": r.get("country", ""),
         "latitude": r["latitude"], "longitude": r["longitude"]}
        for r in data.get("results", [])
    ]


def fetch_current(lat, lon):
    data = _get(settings.OPEN_METEO_FORECAST_URL, {
        "latitude": lat, "longitude": lon, "timezone": "UTC",
        "current": "temperature_2m,precipitation,wind_speed_10m,cloud_cover",
    })
    try:
        c = data["current"]
        return {
            "valid_for": c["time"],
            "temperature_c": c["temperature_2m"],
            "precipitation_mm": c["precipitation"],
            "wind_speed_kmh": c["wind_speed_10m"],
            "cloud_cover_pct": c["cloud_cover"],
        }
    except KeyError as exc:
        raise ExternalServiceError("Nieoczekiwana odpowiedź serwisu pogodowego.") from exc


def fetch_forecast(lat, lon, days):
    data = _get(settings.OPEN_METEO_FORECAST_URL, {
        "latitude": lat, "longitude": lon, "timezone": "UTC", "forecast_days": days,
        "daily": "temperature_2m_mean,precipitation_sum,wind_speed_10m_max,cloud_cover_mean",
    })
    try:
        d = data["daily"]
        return [
            {"valid_for": d["time"][i],
             "temperature_c": d["temperature_2m_mean"][i],
             "precipitation_mm": d["precipitation_sum"][i],
             "wind_speed_kmh": d["wind_speed_10m_max"][i],
             "cloud_cover_pct": d["cloud_cover_mean"][i]}
            for i in range(len(d["time"]))
        ]
    except (KeyError, IndexError) as exc:
        raise ExternalServiceError("Nieoczekiwana odpowiedź serwisu pogodowego.") from exc
