from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models import AuthUser, UserProfile

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_PREFIX}/auth/token")


async def profile_from_token(db: AsyncSession, token: str) -> UserProfile | None:
    """Shared by REST (Authorization header) and WebSocket (?token=...)."""
    auth_id = decode_access_token(token)
    if auth_id is None:
        return None
    stmt = (
        select(UserProfile)
        .join(AuthUser, AuthUser.id == UserProfile.auth_user_id)
        .where(UserProfile.auth_user_id == auth_id, AuthUser.is_active.is_(True))
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_current_profile(
    token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
) -> UserProfile:
    profile = await profile_from_token(db, token)
    if profile is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return profile
