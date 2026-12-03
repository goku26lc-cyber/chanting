"""Single WebSocket per user:  ws://HOST/api/v1/ws?token=<JWT>

Client -> server (JSON):
  {"type":"chant",  "mantra_id": 3, "count": 1, "ref": "any-client-id"}
  {"type":"status", "mantra_id": 3}
  {"type":"chat",   "to": <guru auth_user_id>, "message": "Namaste"}
  {"type":"ping"}

Server -> client (JSON):
  {"type":"connected", ...}
  {"type":"japa_update", "ref":..., ...JapaState}   # to the sender AND the user's other devices
  {"type":"chat", id, from_id, to_id, message, date_time}
  {"type":"error", "detail": "...", "ref":...}
  {"type":"pong"}
"""
import json

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect

from app.api.deps import profile_from_token
from app.core.database import SessionLocal
from app.models import UserProfile
from app.services import chat as chat_service
from app.services import japa
from app.services.ws_manager import manager

router = APIRouter(tags=["Realtime"])


async def _handle(ws: WebSocket, profile: UserProfile, data: dict) -> None:
    kind, ref = data.get("type"), data.get("ref")
    me = profile.auth_user_id

    async with SessionLocal() as db:  # short-lived session per message, never held open
        if kind == "chant":
            state = await japa.chant(db, profile, int(data["mantra_id"]), int(data.get("count", 1)))
            payload = {"type": "japa_update", "ref": ref, **state.model_dump()}
            await ws.send_json(payload)                                   # confirm to sender
            await manager.send_to_user(me, payload, exclude=ws)           # sync other devices

        elif kind == "status":
            state = await japa.get_status(db, profile, int(data["mantra_id"]))
            await ws.send_json({"type": "japa_update", "ref": ref, **state.model_dump()})

        elif kind == "chat":
            peer = int(data["to"])
            msg = await chat_service.send_message(db, profile, peer, str(data["message"]))
            payload = {"type": "chat", **msg.model_dump(mode="json")}
            await manager.send_to_user(peer, payload)
            await manager.send_to_user(me, payload)

        elif kind == "ping":
            await ws.send_json({"type": "pong"})

        else:
            await ws.send_json({"type": "error", "detail": f"Unknown type: {kind}", "ref": ref})


@router.websocket("/ws")
async def realtime(ws: WebSocket, token: str = Query(...)):
    async with SessionLocal() as db:
        profile = await profile_from_token(db, token)
    if profile is None:
        await ws.close(code=4401)  # unauthorized
        return

    me = profile.auth_user_id
    await manager.connect(me, ws)
    await ws.send_json({"type": "connected", "user_id": profile.id, "auth_user_id": me})
    try:
        while True:
            raw = await ws.receive_text()
            try:
                data = json.loads(raw)
                if not isinstance(data, dict):
                    raise ValueError
            except ValueError:
                await ws.send_json({"type": "error", "detail": "Invalid JSON"})
                continue
            try:
                await _handle(ws, profile, data)
            except HTTPException as exc:
                await ws.send_json({"type": "error", "detail": exc.detail, "ref": data.get("ref")})
            except (KeyError, TypeError, ValueError):
                await ws.send_json({"type": "error", "detail": "Missing or invalid field", "ref": data.get("ref")})
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(me, ws)
