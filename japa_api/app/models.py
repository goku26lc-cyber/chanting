"""SQLAlchemy models mapped onto the tables Django already created.

Table / column names are exactly what Django's migrations produced
(e.g. `myapp_users`, `USER_id`, `AUTHUSER_id`), so both apps can share one DB.
Django owns the schema (migrations); FastAPI only reads/writes it.
"""
from datetime import date, datetime, timezone

from sqlalchemy import (
    BigInteger, Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

BigInt = BigInteger().with_variant(Integer, "sqlite")  # sqlite autoincrement (tests)


def utcnow() -> datetime:
    """Django (USE_TZ=True) stores naive UTC datetimes in MySQL."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


# ---------------- Django auth tables ----------------
class AuthUser(Base):
    __tablename__ = "auth_user"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    password: Mapped[str] = mapped_column(String(128))
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    username: Mapped[str] = mapped_column(String(150), unique=True)
    first_name: Mapped[str] = mapped_column(String(150), default="")
    last_name: Mapped[str] = mapped_column(String(150), default="")
    email: Mapped[str] = mapped_column(String(254), default="")
    is_staff: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    date_joined: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AuthGroup(Base):
    __tablename__ = "auth_group"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)


class AuthUserGroup(Base):
    __tablename__ = "auth_user_groups"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("auth_user.id"))
    group_id: Mapped[int] = mapped_column(ForeignKey("auth_group.id"))


# ---------------- App tables ----------------
class Guru(Base):
    __tablename__ = "myapp_guru"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254))
    phone: Mapped[str] = mapped_column(String(20))
    photo: Mapped[str] = mapped_column(String(200))
    dob: Mapped[date] = mapped_column(Date)
    gender: Mapped[str] = mapped_column(String(10))
    description: Mapped[str] = mapped_column(String(200))
    place: Mapped[str] = mapped_column(String(100))
    pin: Mapped[str] = mapped_column(String(20))
    post: Mapped[str] = mapped_column(String(100))
    district: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(100))
    auth_user_id: Mapped[int] = mapped_column("AUTHUSER_id", ForeignKey("auth_user.id"), unique=True)


class UserProfile(Base):
    """Django model `Users` (table myapp_users)."""
    __tablename__ = "myapp_users"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254))
    phone: Mapped[str] = mapped_column(String(20))
    photo: Mapped[str] = mapped_column(String(200))
    dob: Mapped[date] = mapped_column(Date)
    gender: Mapped[str] = mapped_column(String(10))
    birthstar: Mapped[str] = mapped_column(String(20))
    place: Mapped[str] = mapped_column(String(100))
    pin: Mapped[str] = mapped_column(String(20))
    post: Mapped[str] = mapped_column(String(100))
    district: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(100))
    country: Mapped[str] = mapped_column(String(100))
    auth_user_id: Mapped[int] = mapped_column("AUTHUSER_id", ForeignKey("auth_user.id"), unique=True)


class Review(Base):
    __tablename__ = "myapp_review"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column("USER_id", ForeignKey("myapp_users.id"))
    guru_id: Mapped[int] = mapped_column("GURU_id", ForeignKey("myapp_guru.id"))
    review: Mapped[str] = mapped_column(String(200))
    rating: Mapped[int] = mapped_column(Integer)
    date: Mapped[date] = mapped_column(Date)


class Complaint(Base):
    __tablename__ = "myapp_complaint"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column("USER_id", ForeignKey("myapp_users.id"))
    complaint: Mapped[str] = mapped_column(String(200))
    reply: Mapped[str] = mapped_column(String(200), default="pending")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    date: Mapped[date] = mapped_column(Date)


class Chat(Base):
    """FROMID / TOID are *auth_user* ids (not myapp_users / myapp_guru ids)."""
    __tablename__ = "myapp_chat"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    from_id: Mapped[int] = mapped_column("FROMID_id", ForeignKey("auth_user.id"))
    to_id: Mapped[int] = mapped_column("TOID_id", ForeignKey("auth_user.id"))
    message: Mapped[str] = mapped_column(String(200))
    date_time: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Video(Base):
    __tablename__ = "myapp_video"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    guru_id: Mapped[int] = mapped_column("GURU_id", ForeignKey("myapp_guru.id"))
    title: Mapped[str] = mapped_column(String(200))
    video: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(200))
    date: Mapped[date] = mapped_column(Date)


class RequestForGuru(Base):
    __tablename__ = "myapp_request_for_guru"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column("USER_id", ForeignKey("myapp_users.id"))
    guru_id: Mapped[int] = mapped_column("GURU_id", ForeignKey("myapp_guru.id"))
    req_date: Mapped[date] = mapped_column(Date)
    apr_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="pending")


class Mantra(Base):
    __tablename__ = "myapp_mantra"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    guru_id: Mapped[int] = mapped_column("GURU_id", ForeignKey("myapp_guru.id"))
    title: Mapped[str] = mapped_column(String(200))
    mantra_text: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, default="")
    language: Mapped[str] = mapped_column(String(50), default="Sanskrit")
    deity: Mapped[str] = mapped_column(String(100), default="")
    meaning: Mapped[str] = mapped_column(Text, default="")
    total_count_goal: Mapped[int] = mapped_column(Integer, default=100000)
    daily_limit: Mapped[int] = mapped_column(Integer, default=108)
    sort_order: Mapped[int] = mapped_column("order", Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserMantraProgress(Base):
    __tablename__ = "myapp_usermantraprogress"
    __table_args__ = (UniqueConstraint("USER_id", "MANTRA_id"),)
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column("USER_id", ForeignKey("myapp_users.id"))
    mantra_id: Mapped[int] = mapped_column("MANTRA_id", ForeignKey("myapp_mantra.id"))
    total_chanted: Mapped[int] = mapped_column(Integer, default=0)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class DailyChantingRecord(Base):
    __tablename__ = "myapp_dailychantingrecord"
    __table_args__ = (UniqueConstraint("USER_id", "MANTRA_id", "date"),)
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column("USER_id", ForeignKey("myapp_users.id"))
    mantra_id: Mapped[int] = mapped_column("MANTRA_id", ForeignKey("myapp_mantra.id"))
    count: Mapped[int] = mapped_column(Integer, default=0)
    date: Mapped[date] = mapped_column(Date)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
