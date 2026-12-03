from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chat, Guru, UserProfile
from app.schemas import ChatOut
from app.services.access import ensure_guru_approved


async def _check_peer(db: AsyncSession, profile: UserProfile, peer_auth_id: int) -> None:
    """Users can only chat with a guru (by the guru's auth_user_id) who approved them."""
    guru = (await db.execute(select(Guru).where(Guru.auth_user_id == peer_auth_id))).scalar_one_or_none()
    if guru is None:
        raise HTTPException(404, "Guru not found")
    await ensure_guru_approved(db, profile.id, guru.id)


async def send_message(db: AsyncSession, profile: UserProfile, peer_auth_id: int, text: str) -> ChatOut:
    await _check_peer(db, profile, peer_auth_id)
    msg = Chat(from_id=profile.auth_user_id, to_id=peer_auth_id, message=text.strip()[:200])
    db.add(msg)
    await db.commit()
    return ChatOut.model_validate(msg)


async def history(db: AsyncSession, profile: UserProfile, peer_auth_id: int,
                  after_id: int = 0, limit: int = 100) -> list[ChatOut]:
    await _check_peer(db, profile, peer_auth_id)
    me = profile.auth_user_id
    rows = (await db.execute(
        select(Chat)
        .where(or_((Chat.from_id == me) & (Chat.to_id == peer_auth_id),
                   (Chat.from_id == peer_auth_id) & (Chat.to_id == me)),
               Chat.id > after_id)
        .order_by(Chat.id).limit(limit)
    )).scalars().all()
    return [ChatOut.model_validate(r) for r in rows]
