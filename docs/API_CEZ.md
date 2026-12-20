# WeatherWise API — sprawozdanie do CEZ (Etap 2)

## Konfiguracja i testowanie

- Adres lokalny: `http://127.0.0.1:8000`; żądania i odpowiedzi API używają JSON.
- Uwierzytelnianie: nagłówek `Authorization: Token <token>`; token zwracają rejestracja i logowanie.
- Swagger UI: [`/api/docs/`](http://127.0.0.1:8000/api/docs/); schemat OpenAPI: [`/api/schema/`](http://127.0.0.1:8000/api/schema/).
- Testy automatyczne uruchamia się poleceniem `python manage.py test tests`.
- Testy dostawcy pogody/geokodowania korzystają z mocków i nie sprawdzają dostępności Open-Meteo.

## Endpointy

Status „przetestowano” oznacza pokrycie automatycznymi testami w `tests/test_api.py`.

| Adres | Metoda | Przeznaczenie i dostęp | Test |
|---|---|---|---|
| `/api/auth/register/` | POST | Rejestracja i utworzenie tokenu; publiczny | Przetestowano: rejestracja i walidacja |
| `/api/auth/login/` | POST | Logowanie i wydanie tokenu; publiczny | Przetestowano: poprawne/błędne hasło |
| `/api/auth/logout/` | POST | Unieważnienie tokenu; wymaga tokenu | Przetestowano |
| `/api/auth/me/` | GET | Dane zalogowanego użytkownika; wymaga tokenu | Przetestowano |
| `/api/locations/search/?q={fraza}` | GET | Wyszukiwanie i zapis lokalizacji; publiczny, min. 2 znaki | Przetestowano: wynik, walidacja i błąd dostawcy |
| `/api/locations/` | GET, POST | Lista lokalizacji (GET publiczny); tworzenie (POST administrator) | Przetestowano |
| `/api/locations/{id}/` | GET, PUT, PATCH, DELETE | Szczegóły lokalizacji (GET publiczny); zmiany tylko administrator | Przetestowano: odczyt, uprawnienia, CRUD |
| `/api/favorites/` | GET, POST | Lista i dodawanie ulubionych; wymaga tokenu | Przetestowano: duplikat i izolacja użytkowników |
| `/api/favorites/{id}/` | DELETE | Usunięcie własnego ulubionego; wymaga tokenu | Przetestowano |
| `/api/locations/{id}/weather/current/` | GET | Bieżąca pogoda i zapis odczytu; publiczny | Przetestowano |
| `/api/locations/{id}/weather/forecast/?days={1..16}` | GET | Prognoza (domyślnie 7 dni); publiczny | Przetestowano: wynik i walidacja zakresu |
| `/api/weather/history/?location_id={id}&from=RRRR-MM-DD&to=RRRR-MM-DD` | GET | Historia odczytów, opcjonalne daty; publiczny | Przetestowano: wynik i walidacja parametrów |
| `/api/locations/{id}/measurements/` | GET, POST | Lista pomiarów (domyślnie ostatnie 24 h) i dodawanie; POST wymaga tokenu | Przetestowano: zapis, lista i walidacja |
| `/api/measurements/{id}/` | DELETE | Usunięcie własnego pomiaru; administrator może usuwać dowolne; wymaga tokenu | Przetestowano |
| `/api/activitypreferences/` | GET, POST | Lista i tworzenie własnych preferencji; wymaga tokenu | Przetestowano |
| `/api/activitypreferences/{id}/` | GET, PUT, PATCH, DELETE | Odczyt, edycja i usuwanie własnych preferencji; wymaga tokenu | Przetestowano: CRUD i izolacja użytkowników |

## Przykładowe żądania i odpowiedzi JSON

### Rejestracja

`POST /api/auth/register/`

```json
{
  "username": "anna",
  "email": "anna@example.com",
  "password": "BezpieczneHaslo123!"
}
```

Przykładowa odpowiedź `201 Created`:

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

### Utworzenie lokalizacji

`POST /api/locations/` wymaga tokenu administratora.

```json
{
  "name": "Kraków",
  "country": "Polska",
  "latitude": "50.06143",
  "longitude": "19.93658"
}
```

Odpowiedź `201 Created` zwraca obiekt lokalizacji z nadanym `id`.

### Dodanie ulubionej lokalizacji

`POST /api/favorites/` wymaga tokenu użytkownika.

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

### Błąd walidacji

Niepoprawne dane wejściowe zwracają `400 Bad Request`, np.:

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
