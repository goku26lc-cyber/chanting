from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DailyChantingRecord, UserMantraProgress, UserProfile
from app.schemas import DayCount, StatsOut
from app.services.japa import today_local


async def user_stats(db: AsyncSession, profile: UserProfile) -> StatsOut:
    today = today_local()

    # one grouped query instead of 7 + N queries
    rows = (await db.execute(
        select(DailyChantingRecord.date, func.sum(DailyChantingRecord.count))
        .where(DailyChantingRecord.user_id == profile.id)
        .group_by(DailyChantingRecord.date)
        .order_by(DailyChantingRecord.date.desc())
    )).all()
    per_day = {d: int(total or 0) for d, total in rows}

    last_7 = [DayCount(date=today - timedelta(days=i), count=per_day.get(today - timedelta(days=i), 0))
              for i in range(7)]

    streak, cursor = 0, today
    while per_day.get(cursor, 0) > 0:
        streak += 1
        cursor -= timedelta(days=1)

    completed = (await db.execute(
        select(func.count()).select_from(UserMantraProgress)
        .where(UserMantraProgress.user_id == profile.id, UserMantraProgress.is_completed.is_(True))
    )).scalar_one()

    return StatsOut(
        last_7_days=last_7,
        total_mantras_completed=completed,
        total_chants_all_time=sum(per_day.values()),
        current_streak=streak,
    )


async def today_count(db: AsyncSession, profile: UserProfile) -> int:
    total = (await db.execute(
        select(func.sum(DailyChantingRecord.count))
        .where(DailyChantingRecord.user_id == profile.id, DailyChantingRecord.date == today_local())
    )).scalar_one()
    return int(total or 0)
