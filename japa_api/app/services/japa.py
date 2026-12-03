"""Core japa-counting logic. Every tap goes through `chant()`.

Concurrency: the user's progress row and today's daily row are locked
(SELECT ... FOR UPDATE) inside one transaction, so two phones / rapid taps /
a WebSocket + REST call can never over-count or exceed the daily limit.
"""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import DailyChantingRecord, Mantra, UserMantraProgress, UserProfile, utcnow
from app.schemas import JapaState, MantraListOut, MantraOut
from app.services.access import ensure_guru_approved


def today_local() -> date:
    return datetime.now(ZoneInfo(settings.TIMEZONE)).date()


def _pct(done: int, goal: int) -> float:
    return round(done / goal * 100, 2) if goal > 0 else 0.0


async def _get_or_create_locked(db: AsyncSession, model, defaults: dict, **keys):
    """Row-locking get-or-create that is safe under concurrent inserts."""
    stmt = select(model).filter_by(**keys).with_for_update()
    obj = (await db.execute(stmt)).scalar_one_or_none()
    if obj:
        return obj
    try:
        async with db.begin_nested():
            obj = model(**keys, **defaults)
            db.add(obj)
            await db.flush()
    except IntegrityError:  # someone else created it first
        obj = (await db.execute(stmt)).scalar_one()
    return obj


def _state(mantra: Mantra, total: int, daily: int, completed: bool, *, status="ok",
           applied=0, next_mantra=None) -> JapaState:
    remaining_today = max(mantra.daily_limit - daily, 0)
    return JapaState(
        status=status,
        applied=applied,
        mantra_id=mantra.id,
        mantra_name=mantra.title,
        mantra_text=mantra.mantra_text,
        daily_count=daily,
        daily_limit=mantra.daily_limit,
        total_chanted=total,
        total_goal=mantra.total_count_goal,
        remaining_today=remaining_today,
        remaining_total=max(mantra.total_count_goal - total, 0),
        daily_limit_reached=daily >= mantra.daily_limit,
        mantra_completed=completed,
        progress_percentage=_pct(total, mantra.total_count_goal),
        next_mantra=next_mantra,
    )


async def _active_mantra(db: AsyncSession, mantra_id: int) -> Mantra:
    mantra = await db.get(Mantra, mantra_id)
    if not mantra or not mantra.is_active:
        raise HTTPException(404, "Mantra not found")
    return mantra


async def get_status(db: AsyncSession, profile: UserProfile, mantra_id: int) -> JapaState:
    """Read-only: does not create rows."""
    mantra = await _active_mantra(db, mantra_id)
    await ensure_guru_approved(db, profile.id, mantra.guru_id)

    progress = (await db.execute(
        select(UserMantraProgress).filter_by(user_id=profile.id, mantra_id=mantra.id)
    )).scalar_one_or_none()
    daily = (await db.execute(
        select(DailyChantingRecord).filter_by(user_id=profile.id, mantra_id=mantra.id, date=today_local())
    )).scalar_one_or_none()
    return _state(
        mantra,
        progress.total_chanted if progress else 0,
        daily.count if daily else 0,
        progress.is_completed if progress else False,
    )


async def chant(db: AsyncSession, profile: UserProfile, mantra_id: int, count: int = 1) -> JapaState:
    """Add `count` chants. Clamps to what is still allowed (daily limit / total goal)
    and reports how many were really `applied`, so an offline client can batch taps."""
    count = max(1, min(count, settings.MAX_CHANTS_PER_MESSAGE))
    mantra = await _active_mantra(db, mantra_id)
    await ensure_guru_approved(db, profile.id, mantra.guru_id)

    now = utcnow()
    progress = await _get_or_create_locked(
        db, UserMantraProgress,
        dict(total_chanted=0, is_completed=False, started_at=now, updated_at=now),
        user_id=profile.id, mantra_id=mantra.id,
    )
    daily = await _get_or_create_locked(
        db, DailyChantingRecord,
        dict(count=0, is_completed=False, created_at=now),
        user_id=profile.id, mantra_id=mantra.id, date=today_local(),
    )

    if progress.is_completed:
        await db.commit()
        return _state(mantra, progress.total_chanted, daily.count, True, status="mantra_already_completed")

    remaining_today = max(mantra.daily_limit - daily.count, 0)
    remaining_total = max(mantra.total_count_goal - progress.total_chanted, 0)
    applied = min(count, remaining_today, remaining_total)

    if applied == 0:
        await db.commit()
        return _state(mantra, progress.total_chanted, daily.count, False, status="daily_limit_reached")

    daily.count += applied
    if daily.count >= mantra.daily_limit and not daily.is_completed:
        daily.is_completed = True
        daily.completed_at = now
    progress.total_chanted += applied

    next_data = None
    status = "ok"
    if progress.total_chanted >= mantra.total_count_goal:
        progress.is_completed = True
        progress.completed_at = now
        status = "mantra_completed"
        nxt = (await db.execute(
            select(Mantra)
            .where(Mantra.guru_id == mantra.guru_id, Mantra.is_active.is_(True),
                   Mantra.sort_order > mantra.sort_order)
            .order_by(Mantra.sort_order, Mantra.created_at).limit(1)
        )).scalar_one_or_none()
        if nxt:
            next_data = {
                "id": nxt.id, "title": nxt.title, "mantra_text": nxt.mantra_text,
                "total_count_goal": nxt.total_count_goal, "daily_limit": nxt.daily_limit,
            }

    result = _state(mantra, progress.total_chanted, daily.count, progress.is_completed,
                    status=status, applied=applied, next_mantra=next_data)
    await db.commit()
    return result


async def list_mantras(db: AsyncSession, profile: UserProfile, guru_id: int) -> MantraListOut:
    await ensure_guru_approved(db, profile.id, guru_id)
    rows = (await db.execute(
        select(Mantra, UserMantraProgress)
        .outerjoin(UserMantraProgress, (UserMantraProgress.mantra_id == Mantra.id)
                   & (UserMantraProgress.user_id == profile.id))
        .where(Mantra.guru_id == guru_id, Mantra.is_active.is_(True))
        .order_by(Mantra.sort_order, Mantra.created_at)
    )).all()

    items: list[MantraOut] = []
    for m, p in rows:
        total = p.total_chanted if p else 0
        items.append(MantraOut(
            id=m.id, title=m.title, mantra_text=m.mantra_text, description=m.description,
            language=m.language, deity=m.deity, meaning=m.meaning, daily_limit=m.daily_limit,
            total_count_goal=m.total_count_goal, order=m.sort_order,
            total_chanted=total, is_completed=bool(p and p.is_completed),
            progress_percentage=_pct(total, m.total_count_goal),
        ))
    active = next((i for i in items if not i.is_completed), None)
    return MantraListOut(data=items, active_mantra=active)
