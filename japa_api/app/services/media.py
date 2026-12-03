from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from app.core.config import settings

ALLOWED = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


async def save_image(upload: UploadFile) -> str:
    """Validate + store an uploaded image; returns the URL path saved in the DB (/media/xxx.jpg)."""
    ext = ALLOWED.get(upload.content_type or "")
    if not ext:
        raise HTTPException(415, "Photo must be a JPEG, PNG or WebP image")
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"Photo must be under {settings.MAX_UPLOAD_MB} MB")

    name = f"{datetime.now():%Y%m%d%H%M%S}_{uuid4().hex[:8]}{ext}"
    path = Path(settings.MEDIA_DIR) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    await run_in_threadpool(path.write_bytes, data)
    return f"{settings.MEDIA_URL}{name}"
