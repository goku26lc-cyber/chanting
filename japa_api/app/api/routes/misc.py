from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_profile
from app.core.database import get_db
from app.models import Complaint, Guru, Mantra, UserProfile, Video
from app.schemas import ComplaintIn, ComplaintOut, DashboardOut, Message, StatsOut
from app.services import stats
from app.services.japa import today_local

router = APIRouter(tags=["Stats & Complaints"])


@router.get("/stats", response_model=StatsOut)
async def my_stats(profile: UserProfile = Depends(get_current_profile), db: AsyncSession = Depends(get_db)):
    return await stats.user_stats(db, profile)


@router.get("/stats/today")
async def today(profile: UserProfile = Depends(get_current_profile), db: AsyncSession = Depends(get_db)):
    return {"today_count": await stats.today_count(db, profile)}


@router.get("/stats/dashboard", response_model=DashboardOut)
async def dashboard(_: UserProfile = Depends(get_current_profile), db: AsyncSession = Depends(get_db)):
    async def count(model):
        return (await db.execute(select(func.count()).select_from(model))).scalar_one()
    return DashboardOut(guru=await count(Guru), mantra=await count(Mantra), video=await count(Video))


@router.post("/complaints", response_model=Message, status_code=201)
async def add_complaint(body: ComplaintIn, profile: UserProfile = Depends(get_current_profile),
                        db: AsyncSession = Depends(get_db)):
    db.add(Complaint(user_id=profile.id, complaint=body.complaint, reply="pending",
                     status="pending", date=today_local()))
    await db.commit()
    return Message(message="Complaint submitted")


@router.get("/complaints", response_model=list[ComplaintOut])
async def my_complaints(profile: UserProfile = Depends(get_current_profile),
                        db: AsyncSession = Depends(get_db)):
    rows = await db.execute(
        select(Complaint).where(Complaint.user_id == profile.id).order_by(Complaint.id.desc()))
    return rows.scalars().all()
