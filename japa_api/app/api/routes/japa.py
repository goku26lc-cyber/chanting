"""REST endpoints for japa. The *real-time* path is the WebSocket in ws.py;
these are the fallback / initial-load endpoints and use the same service code."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_profile
from app.core.database import get_db
from app.models import UserProfile
from app.schemas import ChantIn, JapaState, MantraListOut
from app.services import japa
from app.services.ws_manager import manager

router = APIRouter(tags=["Japa"])


@router.get("/gurus/{guru_id}/mantras", response_model=MantraListOut)
async def guru_mantras(guru_id: int, profile: UserProfile = Depends(get_current_profile),
                       db: AsyncSession = Depends(get_db)):
    return await japa.list_mantras(db, profile, guru_id)


@router.get("/mantras/{mantra_id}/status", response_model=JapaState)
async def mantra_status(mantra_id: int, profile: UserProfile = Depends(get_current_profile),
                        db: AsyncSession = Depends(get_db)):
    return await japa.get_status(db, profile, mantra_id)


@router.post("/mantras/{mantra_id}/chant", response_model=JapaState)
async def chant(mantra_id: int, body: ChantIn = ChantIn(), profile: UserProfile = Depends(get_current_profile),
                db: AsyncSession = Depends(get_db)):
    state = await japa.chant(db, profile, mantra_id, body.count)
    # keep the user's other open devices in sync, even for REST taps
    await manager.send_to_user(profile.auth_user_id, {"type": "japa_update", **state.model_dump()})
    return state
