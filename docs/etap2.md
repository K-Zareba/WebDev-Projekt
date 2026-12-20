# WeatherWise — API Etapu 2

## Jak uruchomić i korzystać z API

- Lokalny adres serwera: `http://127.0.0.1:8000`
- API przyjmuje dane i zwraca odpowiedzi w formacie JSON (`Content-Type: application/json`).
- Endpointy wymagające logowania korzystają z tokenu w nagłówku `Authorization: Token <token>`. Token otrzymuje się przy rejestracji lub logowaniu.
- Dokumentację można sprawdzić w [Swagger UI](http://127.0.0.1:8000/api/docs/) albo pobrać schemat z [`/api/schema/`](http://127.0.0.1:8000/api/schema/).
- W konfiguracji deweloperskiej używana jest baza SQLite. Instrukcja uruchomienia znajduje się w głównym `README.md`.

## Endpointy i testy

Statusy w tabeli wynikają z automatycznych testów API w pliku `tests/test_api.py`. Przy części endpointów dopisałem, jakie dokładnie przypadki sprawdza test. Testy pogody i wyszukiwania miejsc używają kontrolowanych odpowiedzi zamiast łączyć się z Open-Meteo — nie sprawdzają więc dostępności tego serwisu w internecie.

| Adres | Metoda | Przeznaczenie i dostęp | Test |
|---|---|---|---|
| `/api/auth/register/` | POST | Rejestracja użytkownika i wydanie tokenu; publiczny | Przetestowano: rejestracja, walidacja, duplikat e-mail |
| `/api/auth/login/` | POST | Logowanie i wydanie tokenu; publiczny | Przetestowano: poprawne i błędne hasło |
| `/api/auth/logout/` | POST | Unieważnienie tokenu bieżącego użytkownika; wymaga tokenu | Przetestowano: wylogowanie i unieważnienie tokenu |
| `/api/auth/me/` | GET | Dane zalogowanego użytkownika i jego rola; wymaga tokenu | Przetestowano: użytkownik, administrator i brak/niepoprawny token |
| `/api/locations/search/?q={fraza}` | GET | Wyszukiwanie miejscowości i zapis znalezionych lokalizacji; publiczny, fraza min. 2 znaki | Przetestowano: wynik, walidacja, niedostępność dostawcy |
| `/api/locations/` | GET | Lista lokalizacji; publiczny | Przetestowano |
| `/api/locations/` | POST | Dodanie lokalizacji; tylko administrator | Przetestowano: uprawnienia i walidacja współrzędnych |
| `/api/locations/{id}/` | GET | Szczegóły lokalizacji; publiczny | Przetestowano |
| `/api/locations/{id}/` | PUT, PATCH | Pełna lub częściowa edycja lokalizacji; tylko administrator | Przetestowano: edycja administratora i odmowa użytkownikowi |
| `/api/locations/{id}/` | DELETE | Usunięcie lokalizacji; tylko administrator | Przetestowano |
| `/api/favorites/` | GET | Lista ulubionych lokalizacji bieżącego użytkownika; wymaga tokenu | Przetestowano: uwierzytelnienie i izolacja danych |
| `/api/favorites/` | POST | Dodanie lokalizacji do ulubionych; wymaga tokenu | Przetestowano: dodanie, nieistniejąca lokalizacja i duplikat |
| `/api/favorites/{id}/` | DELETE | Usunięcie własnej ulubionej lokalizacji; wymaga tokenu | Przetestowano: usuwanie i izolacja danych |
| `/api/locations/{id}/weather/current/` | GET | Pobranie bieżącej pogody i zapis odczytu; publiczny | Przetestowano: zapis odczytu, brak lokalizacji i błąd dostawcy |
| `/api/locations/{id}/weather/forecast/?days={1..16}` | GET | Prognoza dla lokalizacji; `days` domyślnie 7; publiczny | Przetestowano: prognoza i walidacja zakresu |
| `/api/weather/history/?location_id={id}&from=RRRR-MM-DD&to=RRRR-MM-DD` | GET | Zapisane odczyty lokalizacji, opcjonalnie filtrowane po dacie pobrania; maks. 500 wyników; publiczny | Przetestowano: odczyt, wymagany identyfikator i format daty |
| `/api/locations/{id}/measurements/` | GET | Pomiary lokalizacji z ostatnich 24 godzin; `hours` można ustawić w zakresie 1–720; publiczny | Przetestowano: lista i walidacja zakresu |
| `/api/locations/{id}/measurements/` | POST | Dodanie własnego pomiaru; wymaga tokenu | Przetestowano: zapis, walidacja i działanie bez dostawcy pogody |
| `/api/measurements/{id}/` | DELETE | Usunięcie własnego pomiaru; administrator może usuwać dowolne; wymaga tokenu | Przetestowano: inny użytkownik otrzymuje odmowę, administrator usuwa pomiar; usunięcie przez właściciela nie jest osobno testowane |
| `/api/activitypreferences/` | GET | Lista własnych preferencji aktywności; wymaga tokenu | Przetestowano |
| `/api/activitypreferences/` | POST | Dodanie preferencji; wymaga tokenu | Przetestowano: zapis, zakresy, temperatury i duplikaty |
| `/api/activitypreferences/{id}/` | GET | Szczegóły własnych preferencji; wymaga tokenu | Przetestowano: odczyt i izolacja danych |
| `/api/activitypreferences/{id}/` | PUT, PATCH | Pełna lub częściowa edycja własnych preferencji; wymaga tokenu | Przetestowano: częściowa edycja i izolacja danych |
| `/api/activitypreferences/{id}/` | DELETE | Usunięcie własnych preferencji; wymaga tokenu | Przetestowano: usuwanie i izolacja danych |

## Przykładowe żądania i odpowiedzi

### Rejestracja i token

Przykładowe żądanie `POST /api/auth/register/`:

```json
{
  "username": "anna",
  "email": "anna@example.com",
  "password": "BezpieczneHaslo123!"
}
```

Przykładowa odpowiedź `201 Created` (wartość `<token>` jest miejscem na token zwrócony przez API):

```json
{
  "user": {
    "id": 1,
    "username": "anna",
    "email": "anna@example.com",
    "date_joined": "2026-12-20T17:30:00+01:00",
    "role": "user"
  },
  "token": "<token>"
}
```

Przy logowaniu przez `POST /api/auth/login/` wysyła się pola `username` i `password`. Odpowiedź `200 OK` ma taki sam format jak przy rejestracji. Zwrócony token należy dołączać do kolejnych żądań, np. w nagłówku `Authorization: Token <token>`.

### Lokalizacje

`GET /api/locations/search/?q=Kraków` zwraca listę znalezionych lokalizacji, na przykład:

```json
[
  {
    "id": 1,
    "name": "Kraków",
    "country": "Polska",
    "latitude": "50.06143",
    "longitude": "19.93658"
  }
]
```

Lokalizację dodaje administrator żądaniem `POST /api/locations/`:

```json
{
  "name": "Łódź",
  "country": "Polska",
  "latitude": "51.75925",
  "longitude": "19.45598"
}
```

Odpowiedź `201 Created` zawiera zapisane dane lokalizacji i nadane jej `id`.

### Ulubione lokalizacje

Zalogowany użytkownik dodaje lokalizację do ulubionych żądaniem `POST /api/favorites/`:

```json
{
  "location_id": 1
}
```

Odpowiedź `201 Created`:

```json
{
  "id": 1,
  "location": {
    "id": 1,
    "name": "Kraków",
    "country": "Polska",
    "latitude": "50.06143",
    "longitude": "19.93658"
  },
  "added_at": "2026-12-20T17:30:00+01:00"
}
```

### Pogoda i historia

`GET /api/locations/1/weather/current/` zwraca bieżący odczyt pogody:

```json
{
  "location": "Kraków",
  "id": 1,
  "reading_type": "current",
  "valid_for": "2026-12-20T17:45:00+01:00",
  "fetched_at": "2026-12-20T17:30:00+01:00",
  "temperature_c": 4.1,
  "precipitation_mm": 0.0,
  "wind_speed_kmh": 12.3,
  "cloud_cover_pct": 80,
  "source": "open-meteo"
}
```

`GET /api/locations/1/weather/forecast/?days=3` zwraca lokalizację, liczbę dni i listę `forecast`. Każdy element listy zawiera datę oraz temperaturę, opady, prędkość wiatru i zachmurzenie. Historię odczytów pobiera się przez `GET /api/weather/history/?location_id=1`. Można ją ograniczyć parametrami `from` i `to` w formacie `RRRR-MM-DD`.

### Pomiary użytkownika

Zalogowany użytkownik dodaje pomiar żądaniem `POST /api/locations/1/measurements/`:

```json
{
  "temperature_c": 1.2,
  "measured_at": "2026-12-20T16:30:00+01:00",
  "precipitation_mm": 0.0,
  "wind_speed_kmh": 8.5,
  "cloud_cover_pct": 60
}
```

Odpowiedź `201 Created` zawiera m.in. `id`, `location`, `username`, zapisany pomiar i `forecast_temperature_c`. Jeśli dostawca pogody jest niedostępny, `forecast_temperature_c` oraz `deviation_c` mogą mieć wartość `null`.

### Preferencje aktywności

Preferencje zapisuje się żądaniem `POST /api/activitypreferences/`:

```json
{
  "activity_name": "Bieganie",
  "min_temp_c": 5,
  "max_temp_c": 25,
  "max_precipitation_mm": 1,
  "max_wind_speed_kmh": 30,
  "max_cloud_cover_pct": 90
}
```

Odpowiedź `201 Created` zawiera zapisane preferencje i ich `id`. `min_temp_c` musi być mniejsze niż `max_temp_c`.

### Błędy walidacji

Przy błędnych danych API zwraca `400 Bad Request` z opisem błędu. Na przykład:

```json
{
  "error": {
    "code": 400,
    "message": "Nieprawidłowe dane wejściowe.",
    "details": {
      "temperature_c": [
        "Upewnij się, że ta wartość jest mniejsza lub równa 60."
      ]
    }
  }
}
```

