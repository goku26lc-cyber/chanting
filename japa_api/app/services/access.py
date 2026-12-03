from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import RequestForGuru


async def ensure_guru_approved(db: AsyncSession, user_id: int, guru_id: int) -> None:
    """A user may chant a guru's mantras / chat with the guru only after approval."""
    if not settings.REQUIRE_GURU_APPROVAL:
        return
    stmt = select(RequestForGuru.id).where(
        RequestForGuru.user_id == user_id,
        RequestForGuru.guru_id == guru_id,
        RequestForGuru.status == "approved",
    ).limit(1)
    if (await db.execute(stmt)).first() is None:
        raise HTTPException(403, "This guru has not approved your request yet")
