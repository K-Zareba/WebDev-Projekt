from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.locations.errors import ExternalServiceError
from apps.locations.models import Location

User = get_user_model()
P = "apps.weather.services.weather_provider"
CURRENT = {"valid_for": "2026-12-20T17:45", "temperature_c": 4.1, "precipitation_mm": 0.0,
           "wind_speed_kmh": 12.3, "cloud_cover_pct": 80}
FORECAST = [{"valid_for": f"2026-12-{21 + i}", "temperature_c": 3.0 + i, "precipitation_mm": 0.5 * i,
             "wind_speed_kmh": 15.0, "cloud_cover_pct": 70} for i in range(3)]


class Base(APITestCase):
    def setUp(self):
        self.loc = Location.objects.create(name="Kraków", country="Polska", latitude="50.06143", longitude="19.93658")
        self.user = User.objects.create_user("anna", "anna@example.com", "Haslo12345!")
        self.other = User.objects.create_user("jan", "jan@example.com", "Haslo12345!")
        self.admin = User.objects.create_user("admin", "a@example.com", "Haslo12345!", is_staff=True)

    def auth(self, user):
        from rest_framework.authtoken.models import Token
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.get_or_create(user=user)[0].key)


class AuthTests(Base):
    def test_register_ok(self):
        r = self.client.post("/api/auth/register/", {"username": "new", "email": "n@e.pl", "password": "Haslo12345!"})
        self.assertEqual(r.status_code, 201)
        self.assertIn("token", r.data)
        self.assertEqual(r.data["user"]["role"], "user")

    def test_register_validation(self):
        r = self.client.post("/api/auth/register/", {"username": "x", "email": "zly", "password": "123"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.data["error"]["details"])
        self.assertIn("password", r.data["error"]["details"])

    def test_register_duplicate_email(self):
        r = self.client.post("/api/auth/register/", {"username": "x", "email": "ANNA@example.com", "password": "Haslo12345!"})
        self.assertEqual(r.status_code, 400)

    def test_login_logout_me(self):
        r = self.client.post("/api/auth/login/", {"username": "anna", "password": "Haslo12345!"})
        self.assertEqual(r.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + r.data["token"])
        self.assertEqual(self.client.get("/api/auth/me/").data["username"], "anna")
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_login_bad_password(self):
        r = self.client.post("/api/auth/login/", {"username": "anna", "password": "zle"})
        self.assertEqual(r.status_code, 401)

    def test_admin_role(self):
        self.auth(self.admin)
        self.assertEqual(self.client.get("/api/auth/me/").data["role"], "admin")


class LocationTests(Base):
    @patch(f"{P}.geocode")
    def test_search(self, g):
        g.return_value = [{"name": "Gdańsk", "country": "Polska", "latitude": 54.35, "longitude": 18.65}]
        r = self.client.get("/api/locations/search/?q=Gdansk")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data[0]["name"], "Gdańsk")
        self.client.get("/api/locations/search/?q=Gdansk")
        self.assertEqual(Location.objects.filter(name="Gdańsk").count(), 1)

    def test_search_validation(self):
        self.assertEqual(self.client.get("/api/locations/search/?q=a").status_code, 400)

    @patch(f"{P}.geocode", side_effect=ExternalServiceError("Zewnętrzny serwis pogodowy jest niedostępny."))
    def test_search_provider_down(self, _):
        self.assertEqual(self.client.get("/api/locations/search/?q=Krakow").status_code, 502)

    def test_list_and_detail_public(self):
        self.assertEqual(len(self.client.get("/api/locations/").data), 1)
        self.assertEqual(self.client.get(f"/api/locations/{self.loc.id}/").status_code, 200)

    def test_create_requires_admin(self):
        body = {"name": "Łódź", "country": "Polska", "latitude": "51.75", "longitude": "19.45"}
        self.assertEqual(self.client.post("/api/locations/", body).status_code, 401)
        self.auth(self.user)
        self.assertEqual(self.client.post("/api/locations/", body).status_code, 403)
        self.auth(self.admin)
        self.assertEqual(self.client.post("/api/locations/", body).status_code, 201)

    def test_update_and_delete_require_admin(self):
        url = f"/api/locations/{self.loc.id}/"
        self.auth(self.user)
        self.assertEqual(self.client.patch(url, {"name": "Nowy Kraków"}).status_code, 403)
        self.auth(self.admin)
        self.assertEqual(self.client.patch(url, {"name": "Nowy Kraków"}).status_code, 200)
        replacement = {"name": "Kraków", "country": "Polska", "latitude": "50.06143", "longitude": "19.93658"}
        self.assertEqual(self.client.put(url, replacement).status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_coordinates_validation(self):
        self.auth(self.admin)
        r = self.client.post("/api/locations/", {"name": "X", "latitude": "95", "longitude": "10"})
        self.assertEqual(r.status_code, 400)


class FavoriteTests(Base):
    def test_requires_auth(self):
        self.assertEqual(self.client.get("/api/favorites/").status_code, 401)

    def test_add_list_delete_and_isolation(self):
        self.auth(self.user)
        r = self.client.post("/api/favorites/", {"location_id": self.loc.id})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["location"]["name"], "Kraków")
        self.assertEqual(self.client.post("/api/favorites/", {"location_id": self.loc.id}).status_code, 400)
        self.assertEqual(len(self.client.get("/api/favorites/").data), 1)
        self.auth(self.other)
        self.assertEqual(len(self.client.get("/api/favorites/").data), 0)
        self.assertEqual(self.client.delete(f"/api/favorites/{r.data['id']}/").status_code, 404)
        self.auth(self.user)
        self.assertEqual(self.client.delete(f"/api/favorites/{r.data['id']}/").status_code, 204)

    def test_unknown_location(self):
        self.auth(self.user)
        self.assertEqual(self.client.post("/api/favorites/", {"location_id": 9999}).status_code, 400)


class WeatherTests(Base):
    @patch(f"{P}.fetch_current", return_value=dict(CURRENT))
    def test_current_saves_reading(self, _):
        r = self.client.get(f"/api/locations/{self.loc.id}/weather/current/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["temperature_c"], 4.1)
        self.assertEqual(self.loc.readings.count(), 1)

    @patch(f"{P}.fetch_current", side_effect=ExternalServiceError("Zewnętrzny serwis pogodowy jest niedostępny."))
    def test_current_provider_down(self, _):
        self.assertEqual(self.client.get(f"/api/locations/{self.loc.id}/weather/current/").status_code, 502)

    def test_current_unknown_location(self):
        self.assertEqual(self.client.get("/api/locations/999/weather/current/").status_code, 404)

    @patch(f"{P}.fetch_forecast", return_value=[dict(f) for f in FORECAST])
    def test_forecast(self, _):
        r = self.client.get(f"/api/locations/{self.loc.id}/weather/forecast/?days=3")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data["forecast"]), 3)
        self.assertEqual(self.loc.readings.filter(reading_type="forecast").count(), 3)

    def test_forecast_days_validation(self):
        for bad in ("0", "17", "abc"):
            r = self.client.get(f"/api/locations/{self.loc.id}/weather/forecast/?days={bad}")
            self.assertEqual(r.status_code, 400, bad)

    @patch(f"{P}.fetch_current", return_value=dict(CURRENT))
    def test_history(self, _):
        self.client.get(f"/api/locations/{self.loc.id}/weather/current/")
        r = self.client.get(f"/api/weather/history/?location_id={self.loc.id}")
        self.assertEqual(len(r.data), 1)
        self.assertEqual(self.client.get("/api/weather/history/").status_code, 400)
        self.assertEqual(self.client.get(f"/api/weather/history/?location_id={self.loc.id}&from=20-12-2026").status_code, 400)


class MeasurementTests(Base):
    url = property(lambda s: f"/api/locations/{s.loc.id}/measurements/")

    def test_create_requires_auth_and_stores_user_and_location(self):
        self.assertEqual(self.client.post(self.url, {"temperature_c": 1.0}).status_code, 401)
        self.auth(self.user)
        r = self.client.post(self.url, {"temperature_c": 1.0})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["username"], "anna")
        self.assertEqual(r.data["location"], self.loc.id)

    def test_validation(self):
        self.auth(self.user)
        future = (timezone.now() + timedelta(hours=2)).isoformat()
        old = (timezone.now() - timedelta(days=3)).isoformat()
        for body in ({"temperature_c": 200}, {}, {"temperature_c": 1, "cloud_cover_pct": 150},
                     {"temperature_c": 1, "measured_at": future}, {"temperature_c": 1, "measured_at": old},
                     {"temperature_c": 1, "wind_speed_kmh": -5}):
            self.assertEqual(self.client.post(self.url, body).status_code, 400, body)

    @patch(f"{P}.fetch_current", return_value=dict(CURRENT))
    def test_list_and_delete_permissions(self, _):
        self.auth(self.user)
        mid = self.client.post(self.url, {"temperature_c": 2.0}).data["id"]
        self.assertEqual(len(self.client.get(self.url).data["results"] if isinstance(self.client.get(self.url).data, dict)
                             else self.client.get(self.url).data), 1)
        self.auth(self.other)
        self.assertEqual(self.client.delete(f"/api/measurements/{mid}/").status_code, 403)
        self.auth(self.admin)
        self.assertEqual(self.client.delete(f"/api/measurements/{mid}/").status_code, 204)

    def test_hours_validation(self):
        self.assertEqual(self.client.get(self.url + "?hours=0").status_code, 400)

class ActivityTests(Base):
    body = {"activity_name": "Bieganie", "min_temp_c": 5, "max_temp_c": 25, "max_precipitation_mm": 1,
            "max_wind_speed_kmh": 30, "max_cloud_cover_pct": 90}

    def test_requires_auth(self):
        self.assertEqual(self.client.get("/api/activitypreferences/").status_code, 401)

    def test_crud_and_isolation(self):
        self.auth(self.user)
        r = self.client.post("/api/activitypreferences/", self.body, format="json")
        self.assertEqual(r.status_code, 201)
        pid = r.data["id"]
        self.assertEqual(self.client.get(f"/api/activitypreferences/{pid}/").data["activity_name"], "Bieganie")
        self.assertEqual(len(self.client.get("/api/activitypreferences/").data), 1)
        r = self.client.patch(f"/api/activitypreferences/{pid}/", {"max_wind_speed_kmh": 20}, format="json")
        self.assertEqual(r.data["max_wind_speed_kmh"], 20)
        r = self.client.put(f"/api/activitypreferences/{pid}/", self.body, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["max_wind_speed_kmh"], 30)
        self.auth(self.other)
        self.assertEqual(self.client.get(f"/api/activitypreferences/{pid}/").status_code, 404)
        self.auth(self.user)
        self.assertEqual(self.client.delete(f"/api/activitypreferences/{pid}/").status_code, 204)

    def test_validation(self):
        self.auth(self.user)
        self.assertEqual(self.client.post("/api/activitypreferences/", {**self.body, "min_temp_c": 30}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/activitypreferences/", {**self.body, "max_cloud_cover_pct": 120}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/activitypreferences/", {**self.body, "activity_name": "  "}, format="json").status_code, 400)
        self.client.post("/api/activitypreferences/", self.body, format="json")
        self.assertEqual(self.client.post("/api/activitypreferences/", {**self.body, "activity_name": "bieganie"}, format="json").status_code, 400)


class SchemaTests(Base):
    def test_swagger_and_schema(self):
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)
        self.assertEqual(self.client.get("/api/schema/").status_code, 200)
