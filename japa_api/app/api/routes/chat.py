from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_profile
from app.core.database import get_db
from app.models import UserProfile
from app.schemas import ChatIn, ChatOut
from app.services import chat as chat_service
from app.services.ws_manager import manager

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.get("/{peer_auth_id}", response_model=list[ChatOut])
async def history(peer_auth_id: int, after_id: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
                  profile: UserProfile = Depends(get_current_profile), db: AsyncSession = Depends(get_db)):
    """`peer_auth_id` = the guru's `auth_user_id` from GET /gurus."""
    return await chat_service.history(db, profile, peer_auth_id, after_id, limit)


@router.post("/{peer_auth_id}", response_model=ChatOut, status_code=201)
async def send(peer_auth_id: int, body: ChatIn, profile: UserProfile = Depends(get_current_profile),
               db: AsyncSession = Depends(get_db)):
    msg = await chat_service.send_message(db, profile, peer_auth_id, body.message)
    payload = {"type": "chat", **msg.model_dump(mode="json")}
    await manager.send_to_user(peer_auth_id, payload)
    await manager.send_to_user(profile.auth_user_id, payload)
    return msg
