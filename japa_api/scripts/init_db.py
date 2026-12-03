"""OPTIONAL. Only for a brand-new empty database with no Django project.
If you already run Django migrations, DON'T use this - Django owns the schema."""
import asyncio

from app.core.database import engine
from app.models import Base


async def main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()
    print("tables created")


asyncio.run(main())
