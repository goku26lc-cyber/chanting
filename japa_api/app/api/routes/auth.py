import smtplib
import secrets
from datetime import date
from email.message import EmailMessage

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.deps import get_current_profile
from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models import AuthGroup, AuthUser, AuthUserGroup, UserProfile, utcnow
from app.schemas import ChangePasswordIn, ForgotPasswordIn, LoginIn, Message, TokenOut, UserOut
from app.services.media import save_image

router = APIRouter(prefix="/auth", tags=["Auth"])


async def _login(db: AsyncSession, username: str, password: str) -> TokenOut:
    auth = (await db.execute(select(AuthUser).where(AuthUser.username == username))).scalar_one_or_none()
    # PBKDF2 is CPU-heavy -> keep it off the event loop
    ok = auth and auth.is_active and await run_in_threadpool(verify_password, password, auth.password)
    if not ok:
        raise HTTPException(401, "Invalid credentials")

    profile = (await db.execute(
        select(UserProfile).where(UserProfile.auth_user_id == auth.id))).scalar_one_or_none()
    if profile is None:
        raise HTTPException(403, "Not a user account")

    auth.last_login = utcnow()
    await db.commit()
    return TokenOut(access_token=create_access_token(auth.id), user=UserOut.model_validate(profile))


@router.post("/login", response_model=TokenOut)
async def login(body: LoginIn, db: AsyncSession = Depends(get_db)):
    return await _login(db, body.username, body.password)


@router.post("/token", response_model=TokenOut, include_in_schema=True,
             summary="OAuth2 form login (powers the Authorize button in /docs)")
async def login_form(form: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    return await _login(db, form.username, form.password)


@router.post("/register", response_model=TokenOut, status_code=201)
async def register(
    name: str = Form(...),
    email: EmailStr = Form(...),
    phone: str = Form(...),
    gender: str = Form(...),
    dob: date = Form(...),
    birth_star: str = Form(...),
    place: str = Form(...),
    district: str = Form(...),
    post: str = Form(...),
    pincode: str = Form(...),
    state: str = Form(...),
    country: str = Form(...),
    password: str = Form(..., min_length=6),
    confirm_password: str = Form(...),
    photo: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
):
    if password != confirm_password:
        raise HTTPException(422, "Passwords don't match")
    username = email.lower()
    exists = (await db.execute(select(AuthUser.id).where(AuthUser.username == username))).first()
    if exists:
        raise HTTPException(409, "Email already registered")

    photo_url = await save_image(photo) if photo else ""

    group = (await db.execute(select(AuthGroup).where(AuthGroup.name == "User"))).scalar_one_or_none()
    if group is None:
        group = AuthGroup(name="User")
        db.add(group)
        await db.flush()

    auth = AuthUser(
        username=username, email=username,
        password=await run_in_threadpool(hash_password, password),
    )
    db.add(auth)
    await db.flush()
    db.add(AuthUserGroup(user_id=auth.id, group_id=group.id))

    profile = UserProfile(
        name=name, email=username, phone=phone, gender=gender, dob=dob, birthstar=birth_star,
        place=place, district=district, post=post, pin=pincode, state=state, country=country,
        photo=photo_url, auth_user_id=auth.id,
    )
    db.add(profile)
    await db.commit()
    return TokenOut(access_token=create_access_token(auth.id), user=UserOut.model_validate(profile))


@router.post("/change-password", response_model=Message)
async def change_password(
    body: ChangePasswordIn,
    profile: UserProfile = Depends(get_current_profile),
    db: AsyncSession = Depends(get_db),
):
    if body.new_password != body.confirm_password:
        raise HTTPException(422, "New passwords don't match")
    auth = await db.get(AuthUser, profile.auth_user_id)
    if not await run_in_threadpool(verify_password, body.current_password, auth.password):
        raise HTTPException(400, "Current password is incorrect")
    auth.password = await run_in_threadpool(hash_password, body.new_password)
    await db.commit()
    return Message(message="Password changed")


def _send_email(to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
        smtp.starttls()
        smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        smtp.send_message(msg)


@router.post("/forgot-password", response_model=Message)
async def forgot_password(body: ForgotPasswordIn, db: AsyncSession = Depends(get_db)):
    """Emails a temporary password. Same response whether or not the email exists."""
    generic = Message(message="If this email is registered, a temporary password has been sent")
    auth = (await db.execute(
        select(AuthUser).where(AuthUser.username == body.email.lower()))).scalar_one_or_none()
    if auth is None:
        return generic
    if not settings.SMTP_HOST:
        raise HTTPException(503, "Email service is not configured")

    temp = secrets.token_urlsafe(9)
    try:  # email first: if it fails the old password stays valid
        await run_in_threadpool(_send_email, auth.email, "Your temporary password",
                                f"Your temporary password is: {temp}\nPlease change it after logging in.")
    except Exception:
        raise HTTPException(502, "Could not send email, try again later")
    auth.password = await run_in_threadpool(hash_password, temp)
    await db.commit()
    return generic
