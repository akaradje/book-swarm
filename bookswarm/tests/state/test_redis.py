import time

import pytest

from bookswarm.state.redis_client import RedisClient
from bookswarm.state.redis_keys import (
    LORE_CACHE_TTL,
    draft_key,
    lore_cache_key,
    progress_key,
    style_guide_key,
)


def test_progress_key_format():
    assert progress_key("abc-123") == "book:abc-123:progress"


def test_draft_key_format():
    assert draft_key("abc-123", 3) == "book:abc-123:ch:3:draft"


def test_lore_cache_key_format():
    assert lore_cache_key("abc-123") == "book:abc-123:lore_cache"


def test_style_guide_key_format():
    assert style_guide_key("abc-123") == "book:abc-123:style_guide"


def test_lore_cache_ttl():
    assert LORE_CACHE_TTL == 3600


@pytest.mark.asyncio
async def test_set_and_get(redis_client: RedisClient):
    await redis_client.set("test:key", "hello")
    value = await redis_client.get("test:key")
    assert value == "hello"


@pytest.mark.asyncio
async def test_delete(redis_client: RedisClient):
    await redis_client.set("test:del", "value")
    await redis_client.delete("test:del")
    value = await redis_client.get("test:del")
    assert value is None


@pytest.mark.asyncio
async def test_set_with_ttl(redis_client: RedisClient):
    await redis_client.set("test:ttl", "expires", ttl=1)
    value = await redis_client.get("test:ttl")
    assert value == "expires"
    time.sleep(1.5)
    value = await redis_client.get("test:ttl")
    assert value is None


@pytest.mark.asyncio
async def test_lore_cache_ttl_applied(redis_client: RedisClient):
    key = lore_cache_key("test-book")
    await redis_client.set(key, '{"data": true}', ttl=LORE_CACHE_TTL)
    ttl = await redis_client.client.ttl(key)
    assert ttl > 0
    assert ttl <= LORE_CACHE_TTL
