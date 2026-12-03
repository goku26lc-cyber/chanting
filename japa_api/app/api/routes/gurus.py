from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_profile
from app.core.database import get_db
from app.models import Guru, RequestForGuru, Review, UserProfile, Video
from app.schemas import GuruOut, Message, RequestOut, ReviewIn, ReviewOut, VideoOut
from app.services.japa import today_local

router = APIRouter(tags=["Gurus"])


async def _guru_or_404(db: AsyncSession, guru_id: int) -> Guru:
    guru = await db.get(Guru, guru_id)
    if not guru:
        raise HTTPException(404, "Guru not found")
    return guru


@router.get("/gurus", response_model=list[GuruOut])
async def list_gurus(_: UserProfile = Depends(get_current_profile), db: AsyncSession = Depends(get_db)):
    ratings = (
        select(Review.guru_id, func.avg(Review.rating).label("avg"), func.count().label("cnt"))
        .group_by(Review.guru_id).subquery()
    )
    rows = (await db.execute(
        select(Guru, ratings.c.avg, ratings.c.cnt)
        .outerjoin(ratings, ratings.c.guru_id == Guru.id).order_by(Guru.name)
    )).all()
    out = []
    for guru, avg, cnt in rows:
        item = GuruOut.model_validate(guru)
        item.avg_rating = round(float(avg), 2) if avg is not None else None
        item.review_count = cnt or 0
        out.append(item)
    return out


@router.post("/gurus/{guru_id}/request", response_model=Message, status_code=201)
async def request_guru(guru_id: int, profile: UserProfile = Depends(get_current_profile),
                       db: AsyncSession = Depends(get_db)):
    await _guru_or_404(db, guru_id)
    existing = (await db.execute(
        select(RequestForGuru).where(RequestForGuru.user_id == profile.id,
                                     RequestForGuru.guru_id == guru_id))).scalars().first()
    today = today_local()
    if existing:
        if existing.status != "rejected":
            raise HTTPException(409, f"You already have a {existing.status} request for this guru")
        existing.status, existing.req_date, existing.apr_date = "pending", today, today  # re-apply
    else:
        db.add(RequestForGuru(user_id=profile.id, guru_id=guru_id, req_date=today,
                              apr_date=today, status="pending"))
    await db.commit()
    return Message(message="Request sent")


@router.get("/requests/my", response_model=list[RequestOut])
async def my_requests(profile: UserProfile = Depends(get_current_profile),
                      db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(RequestForGuru, Guru.name).join(Guru, Guru.id == RequestForGuru.guru_id)
        .where(RequestForGuru.user_id == profile.id).order_by(RequestForGuru.id.desc())
    )).all()
    return [RequestOut(id=r.id, guru_id=r.guru_id, guru_name=name, status=r.status,
                       req_date=r.req_date, apr_date=r.apr_date) for r, name in rows]


@router.get("/gurus/{guru_id}/videos", response_model=list[VideoOut])
async def guru_videos(guru_id: int, _: UserProfile = Depends(get_current_profile),
                      db: AsyncSession = Depends(get_db)):
    rows = await db.execute(select(Video).where(Video.guru_id == guru_id).order_by(Video.id.desc()))
    return rows.scalars().all()


@router.get("/gurus/{guru_id}/reviews", response_model=list[ReviewOut])
async def guru_reviews(guru_id: int, _: UserProfile = Depends(get_current_profile),
                       db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(Review, UserProfile.name).join(UserProfile, UserProfile.id == Review.user_id)
        .where(Review.guru_id == guru_id).order_by(Review.id.desc())
    )).all()
    return [ReviewOut(id=r.id, user_name=n, review=r.review, rating=r.rating, date=r.date) for r, n in rows]


@router.post("/gurus/{guru_id}/reviews", response_model=Message, status_code=201)
async def add_review(guru_id: int, body: ReviewIn, profile: UserProfile = Depends(get_current_profile),
                     db: AsyncSession = Depends(get_db)):
    await _guru_or_404(db, guru_id)
    db.add(Review(user_id=profile.id, guru_id=guru_id, review=body.review,
                  rating=body.rating, date=today_local()))
    await db.commit()
    return Message(message="Review submitted")
