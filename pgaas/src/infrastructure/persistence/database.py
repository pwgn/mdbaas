"""
Database session management for SQLAlchemy async engine.

This module provides the database session factory and engine configuration
for the metadata persistence layer.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.pool import NullPool

from src.config.settings import settings


# Global engine instance (initialized on startup)
_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def init_database() -> None:
    """
    Initialize database engine and session factory.

    This should be called once during application startup (in FastAPI lifespan).

    Configuration:
        - Uses async PostgreSQL driver (asyncpg via postgresql+asyncpg://)
        - Connection pooling configured via settings
        - Echo SQL queries in development mode
    """
    global _engine, _session_factory

    _engine = create_async_engine(
        settings.database_url_str,
        echo=settings.database_echo,  # Log SQL in development
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_pre_ping=True,  # Verify connections before using
        # Use NullPool for testing to avoid connection issues
        poolclass=NullPool if settings.environment == "test" else None,
    )

    _session_factory = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,  # Allow access to objects after commit
        autocommit=False,
        autoflush=False,
    )


async def close_database() -> None:
    """
    Close database engine and release connections.

    This should be called during application shutdown (in FastAPI lifespan).
    """
    global _engine
    if _engine:
        await _engine.dispose()


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get an async database session (context manager).

    Yields:
        AsyncSession: SQLAlchemy async session for database operations

    Usage:
        async with get_session() as session:
            result = await session.execute(select(DatabaseInstance))
            session.add(new_instance)
            await session.commit()

    Note:
        Session is automatically committed on successful exit,
        rolled back on exception, and closed in all cases.
    """
    if _session_factory is None:
        raise RuntimeError(
            "Database not initialized. Call init_database() first."
        )

    async with _session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_session_dependency() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for injecting database sessions.

    Usage in route:
        @router.post("/databases")
        async def create_database(
            session: AsyncSession = Depends(get_session_dependency)
        ):
            # session automatically injected and managed
            ...
    """
    async with get_session() as session:
        yield session


# Alias for convenience
get_db_session = get_session_dependency
