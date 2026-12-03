"""End-to-end: register -> request guru -> approve -> chant over WebSocket -> limits -> chat."""
import asyncio
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_tmp}/test.db"
os.environ["PASSWORD_ITERATIONS"] = "1000"
os.environ["MEDIA_DIR"] = f"{_tmp}/media"

from datetime import date  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal, engine  # noqa: E402
from app.core.security import hash_password, verify_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (AuthGroup, AuthUser, Base, Guru, Mantra, RequestForGuru)  # noqa: E402

API = "/api/v1"


async def _seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        db.add_all([AuthGroup(name="User"), AuthGroup(name="Guru")])
        gu = AuthUser(username="guru@x.com", email="guru@x.com", password=hash_password("pw"))
        db.add(gu)
        await db.flush()
        g = Guru(name="Swami", email="guru@x.com", phone="1", photo="", dob=date(1970, 1, 1), gender="M",
                 description="d", place="p", pin="1", post="p", district="d", state="s", auth_user_id=gu.id)
        db.add(g)
        await db.flush()
        db.add_all([
            Mantra(guru_id=g.id, title="Om Namah Shivaya", mantra_text="ॐ", total_count_goal=10,
                   daily_limit=5, sort_order=1),
            Mantra(guru_id=g.id, title="Gayatri", mantra_text="g", total_count_goal=100,
                   daily_limit=50, sort_order=2),
        ])
        await db.commit()
        return g.id, gu.id


async def _approve(guru_id):
    async with SessionLocal() as db:
        r = (await db.execute(select(RequestForGuru))).scalars().first()
        r.status = "approved"
        await db.commit()
    assert guru_id


@pytest.fixture(scope="module")
def client():
    ids = asyncio.run(_seed())
    with TestClient(app) as c:
        c.ids = ids
        yield c


def test_django_hash_compat():
    # hash produced by Django's make_password('secret', salt='abc', hasher='pbkdf2_sha256') w/ 1000 iters
    import base64, hashlib
    d = base64.b64encode(hashlib.pbkdf2_hmac("sha256", b"secret", b"abc", 1000)).decode()
    assert verify_password("secret", f"pbkdf2_sha256$1000$abc${d}")
    assert not verify_password("wrong", f"pbkdf2_sha256$1000$abc${d}")


def test_full_flow(client):
    guru_id, guru_auth = client.ids

    reg = client.post(f"{API}/auth/register", data=dict(
        name="Ravi", email="Ravi@x.com", phone="9", gender="M", dob="1990-01-01", birth_star="Ashwini",
        place="a", district="b", post="c", pincode="680001", state="Kerala", country="India",
        password="secret1", confirm_password="secret1"),
        files={"photo": ("p.jpg", b"\xff\xd8\xff fake", "image/jpeg")})
    assert reg.status_code == 201, reg.text
    assert client.post(f"{API}/auth/register", data=dict(
        name="Dup", email="ravi@x.com", phone="9", gender="M", dob="1990-01-01", birth_star="x", place="a",
        district="b", post="c", pincode="1", state="s", country="c", password="secret1",
        confirm_password="secret1")).status_code == 409

    login = client.post(f"{API}/auth/login", json={"username": "ravi@x.com", "password": "secret1"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    H = {"Authorization": f"Bearer {token}"}
    assert client.post(f"{API}/auth/login", json={"username": "ravi@x.com", "password": "bad"}).status_code == 401
    assert client.get(f"{API}/me").status_code == 401
    assert client.get(f"{API}/me", headers=H).json()["name"] == "Ravi"
    # guru account must NOT be able to log in on the user side
    assert client.post(f"{API}/auth/login", json={"username": "guru@x.com", "password": "pw"}).status_code == 403

    gurus = client.get(f"{API}/gurus", headers=H).json()
    assert gurus[0]["auth_user_id"] == guru_auth

    # not approved yet -> blocked
    assert client.get(f"{API}/gurus/{guru_id}/mantras", headers=H).status_code == 403
    assert client.post(f"{API}/gurus/{guru_id}/request", headers=H).status_code == 201
    assert client.post(f"{API}/gurus/{guru_id}/request", headers=H).status_code == 409
    asyncio.run(_approve(guru_id))

    m = client.get(f"{API}/gurus/{guru_id}/mantras", headers=H).json()
    assert m["active_mantra"]["title"] == "Om Namah Shivaya"
    mid = m["data"][0]["id"]

    # ---- realtime ----
    with client.websocket_connect(f"{API}/ws?token={token}") as ws, \
         client.websocket_connect(f"{API}/ws?token={token}") as ws2:
        assert ws.receive_json()["type"] == "connected"
        assert ws2.receive_json()["type"] == "connected"

        ws.send_json({"type": "chant", "mantra_id": mid, "count": 3, "ref": "a"})
        r = ws.receive_json()
        assert (r["type"], r["daily_count"], r["applied"], r["ref"]) == ("japa_update", 3, 3, "a")
        other = ws2.receive_json()                     # second device is synced instantly
        assert other["daily_count"] == 3

        ws.send_json({"type": "chant", "mantra_id": mid, "count": 10})   # only 2 left today
        r = ws.receive_json()
        assert r["applied"] == 2 and r["daily_limit_reached"] and r["daily_count"] == 5
        ws2.receive_json()

        ws.send_json({"type": "chant", "mantra_id": mid, "count": 1})    # limit hit -> nothing added
        r = ws.receive_json()
        assert r["status"] == "daily_limit_reached" and r["applied"] == 0 and r["total_chanted"] == 5

        ws.send_json({"type": "chant", "mantra_id": 9999})
        assert ws.receive_json()["type"] == "error"
        ws.send_json({"type": "nope"})
        assert ws.receive_json()["type"] == "error"
        ws.send_text("not json")
        assert ws.receive_json()["detail"] == "Invalid JSON"

        # chat both ways over the socket
        ws.send_json({"type": "chat", "to": guru_auth, "message": "Namaste"})
        assert ws.receive_json()["message"] == "Namaste"
        ws2.receive_json()  # echo on device 2 (drain the japa_update first)  # noqa

    # REST sees the same numbers
    st = client.get(f"{API}/mantras/{mid}/status", headers=H).json()
    assert st["daily_count"] == 5 and st["total_chanted"] == 5
    stats = client.get(f"{API}/stats", headers=H).json()
    assert stats["total_chants_all_time"] == 5 and stats["current_streak"] == 1
    assert client.get(f"{API}/stats/today", headers=H).json()["today_count"] == 5
    assert client.get(f"{API}/chat/{guru_auth}", headers=H).json()[0]["message"] == "Namaste"

    # misc
    assert client.post(f"{API}/gurus/{guru_id}/reviews", headers=H,
                       json={"review": "Great", "rating": 5}).status_code == 201
    assert client.post(f"{API}/gurus/{guru_id}/reviews", headers=H,
                       json={"review": "Bad", "rating": 9}).status_code == 422
    assert client.get(f"{API}/gurus", headers=H).json()[0]["avg_rating"] == 5.0
    assert client.post(f"{API}/complaints", headers=H, json={"complaint": "help"}).status_code == 201
    assert client.get(f"{API}/stats/dashboard", headers=H).json()["mantra"] == 2

    # bad token on websocket is rejected
    with pytest.raises(Exception):
        with client.websocket_connect(f"{API}/ws?token=bad"):
            pass

    # change password then login with the new one
    assert client.post(f"{API}/auth/change-password", headers=H, json={
        "current_password": "secret1", "new_password": "newpass1", "confirm_password": "newpass1"}).status_code == 200
    assert client.post(f"{API}/auth/login", json={"username": "ravi@x.com", "password": "newpass1"}).status_code == 200
