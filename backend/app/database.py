"""Database connection and session management."""

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.config import settings


engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


async def get_db() -> AsyncSession:
    """Dependency that provides a database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Create all tables and seed default project."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
        # Seed default project if it doesn't exist
        from sqlalchemy import text
        await conn.execute(text(
            "INSERT INTO projects (id, name, description) "
            "VALUES ('00000000-0000-0000-0000-000000000000', 'Default Project', 'Default development project') "
            "ON CONFLICT (id) DO NOTHING"
        ))


async def close_db():
    """Dispose engine on shutdown."""
    await engine.dispose()
