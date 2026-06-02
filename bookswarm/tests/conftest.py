from typing import AsyncGenerator

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from bookswarm.config.settings import settings
from bookswarm.state.models import Base
from bookswarm.state.redis_client import RedisClient

pytest_plugins = ("pytest_asyncio",)


def get_test_db_url() -> str:
    url = settings.database_url
    if "/bookswarm" in url:
        url = url.replace("/bookswarm", "/bookswarm_test")
    return url


@pytest_asyncio.fixture
async def async_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(get_test_db_url(), echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async_session_factory = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.rollback()
            await session.close()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def redis_client() -> AsyncGenerator[RedisClient, None]:
    client = RedisClient()
    await client.connect()
    try:
        await client.client.flushdb()
        yield client
    finally:
        await client.close()
