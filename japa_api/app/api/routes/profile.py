from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_profile
from app.core.database import get_db
from app.models import AuthUser, UserProfile
from app.schemas import UserOut
from app.services.media import save_image

router = APIRouter(prefix="/me", tags=["Profile"])


@router.get("", response_model=UserOut)
async def me(profile: UserProfile = Depends(get_current_profile)):
    return profile


@router.put("", response_model=UserOut)
async def update_me(
    name: str | None = Form(None),
    email: EmailStr | None = Form(None),
    phone: str | None = Form(None),
    gender: str | None = Form(None),
    dob: date | None = Form(None),
    birth_star: str | None = Form(None),
    place: str | None = Form(None),
    district: str | None = Form(None),
    post: str | None = Form(None),
    pincode: str | None = Form(None),
    state: str | None = Form(None),
    country: str | None = Form(None),
    photo: UploadFile | None = File(None),
    profile: UserProfile = Depends(get_current_profile),
    db: AsyncSession = Depends(get_db),
):
    """Partial update: only the fields you send are changed."""
    if email and email.lower() != profile.email:
        taken = (await db.execute(select(AuthUser.id).where(AuthUser.username == email.lower()))).first()
        if taken:
            raise HTTPException(409, "Email already in use")
        auth = await db.get(AuthUser, profile.auth_user_id)
        auth.username = auth.email = profile.email = email.lower()  # keep login in sync

    fields = dict(name=name, phone=phone, gender=gender, dob=dob, birthstar=birth_star, place=place,
                  district=district, post=post, pin=pincode, state=state, country=country)
    for attr, value in fields.items():
        if value is not None:
            setattr(profile, attr, value)
    if photo:
        profile.photo = await save_image(photo)

    await db.commit()
    return profile
