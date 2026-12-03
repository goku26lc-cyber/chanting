from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import auth, chat, gurus, japa, misc, profile, ws
from app.core.config import settings
from app.core.database import engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    Path(settings.MEDIA_DIR).mkdir(parents=True, exist_ok=True)
    yield
    await engine.dispose()


app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,  # we use Bearer tokens, not cookies
    allow_methods=["*"],
    allow_headers=["*"],
)

api = APIRouter(prefix=settings.API_PREFIX)
for r in (auth.router, profile.router, gurus.router, japa.router, misc.router, chat.router, ws.router):
    api.include_router(r)
app.include_router(api)

app.mount(settings.MEDIA_URL.rstrip("/"), StaticFiles(directory=settings.MEDIA_DIR, check_dir=False), name="media")


@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok"}


@app.get("/demo", include_in_schema=False)
async def demo():
    """Tiny browser client to try the real-time counter."""
    return FileResponse(Path(__file__).resolve().parent.parent / "static" / "demo.html")
