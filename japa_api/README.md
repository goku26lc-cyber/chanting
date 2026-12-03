# Japa Counter – FastAPI (user side)

Real-time japa counter API. Uses the **same MySQL database** as the Django project,
so the Django admin + guru panels keep working unchanged.

## Folder placement
Put this `japa_api` folder inside the Django project root (next to `manage.py`, `myapp`, `media`).
Run every command from inside `japa_api/`.

## Run
```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate (or just double-click run_api.bat)
pip install -r requirements.txt
# .env is already included; edit DATABASE_URL if your MySQL login differs
# Django (admin + guru) keeps port 8000, so run FastAPI on 8001
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```
* Swagger docs: http://localhost:8001/docs  (use **Authorize** with email + password)
* Realtime demo page: http://localhost:8001/demo
* Tests: `python -m pytest -q tests`

## WebSocket  `ws://HOST/api/v1/ws?token=<JWT>`
| client → server | meaning |
|---|---|
| `{"type":"chant","mantra_id":3,"count":1,"ref":"x"}` | add chants (saved to DB immediately) |
| `{"type":"status","mantra_id":3}` | current counts |
| `{"type":"chat","to":<guru auth_user_id>,"message":"..."}` | send chat |
| `{"type":"ping"}` | keep-alive → `{"type":"pong"}` |

Server replies `japa_update` (to the sender and the user's other devices), `chat`, or `error`.

## Production notes
* One worker = in-memory socket registry. For `--workers N` / several servers, publish
  `send_to_user` through Redis pub/sub.
* Set a long random `SECRET_KEY`, restrict `CORS_ORIGINS`, run behind HTTPS (so `wss://`).
* Django keeps owning migrations. `scripts/init_db.py` is only for an empty DB with no Django.

## Running next to the Django admin / guru site
* Two processes, one database: Django `:8000` (admin + guru), FastAPI `:8001` (users).
* Point `MEDIA_DIR` at Django's `media/` folder so photos/videos uploaded by either side are visible to both.
* If you change a Django model later, update `app/models.py` to match (and run Django migrations, not `init_db.py`).
* Guru -> user chat is saved by Django, so it is NOT pushed over the WebSocket. The app should
  re-fetch `GET /chat/{guru_auth_id}?after_id=<last id>` every few seconds (or when the chat screen opens).
