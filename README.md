# WeatherWise — backend Etapu 2

## Uruchomienie lokalne

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

W macOS/Linux aktywuj środowisko poleceniem `source .venv/bin/activate`.

- Swagger UI: <http://127.0.0.1:8000/api/docs/>
- Schemat OpenAPI: <http://127.0.0.1:8000/api/schema/>
- Testy: `python manage.py test tests`
- Dokumentacja endpointów i przykładowych żądań/odpowiedzi JSON do CEZ: [docs/API_CEZ.md](docs/API_CEZ.md)

