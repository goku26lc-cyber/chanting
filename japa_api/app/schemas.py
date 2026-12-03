from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth ----------
class LoginIn(BaseModel):
    username: str  # the user's email
    password: str


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6)
    confirm_password: str


class UserOut(ORM):
    id: int
    auth_user_id: int
    name: str
    email: str
    phone: str
    gender: str
    birthstar: str
    place: str
    district: str
    post: str
    pin: str
    dob: date
    photo: str
    state: str
    country: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class Message(BaseModel):
    message: str


# ---------- gurus ----------
class GuruOut(ORM):
    id: int
    auth_user_id: int  # use this as `to` when chatting with the guru
    name: str
    email: str
    phone: str
    gender: str
    description: str
    place: str
    district: str
    post: str
    pin: str
    state: str
    dob: date
    photo: str
    avg_rating: float | None = None
    review_count: int = 0


class RequestOut(BaseModel):
    id: int
    guru_id: int
    guru_name: str
    status: str
    req_date: date
    apr_date: date


class VideoOut(ORM):
    id: int
    title: str
    video: str
    description: str
    date: date


class ReviewIn(BaseModel):
    review: str = Field(min_length=1, max_length=200)
    rating: int = Field(ge=1, le=5)


class ReviewOut(BaseModel):
    id: int
    user_name: str
    review: str
    rating: int
    date: date


# ---------- complaints ----------
class ComplaintIn(BaseModel):
    complaint: str = Field(min_length=1, max_length=200)


class ComplaintOut(ORM):
    id: int
    complaint: str
    reply: str
    status: str
    date: date


# ---------- japa ----------
class MantraOut(BaseModel):
    id: int
    title: str
    mantra_text: str
    description: str
    language: str
    deity: str
    meaning: str
    daily_limit: int
    total_count_goal: int
    order: int
    total_chanted: int = 0
    is_completed: bool = False
    progress_percentage: float = 0.0


class MantraListOut(BaseModel):
    data: list[MantraOut]
    active_mantra: MantraOut | None


class ChantIn(BaseModel):
    count: int = Field(default=1, ge=1)


class JapaState(BaseModel):
    status: str  # ok | daily_limit_reached | mantra_completed | mantra_already_completed
    applied: int = 0
    mantra_id: int
    mantra_name: str
    mantra_text: str
    daily_count: int
    daily_limit: int
    total_chanted: int
    total_goal: int
    remaining_today: int
    remaining_total: int
    daily_limit_reached: bool
    mantra_completed: bool
    progress_percentage: float
    next_mantra: dict | None = None


# ---------- stats ----------
class DayCount(BaseModel):
    date: date
    count: int


class StatsOut(BaseModel):
    last_7_days: list[DayCount]
    total_mantras_completed: int
    total_chants_all_time: int
    current_streak: int


class DashboardOut(BaseModel):
    guru: int
    mantra: int
    video: int


# ---------- chat ----------
class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=200)


class ChatOut(ORM):
    id: int
    from_id: int
    to_id: int
    message: str
    date_time: datetime
