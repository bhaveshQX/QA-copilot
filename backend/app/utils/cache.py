"""Cache utility with Redis + in-memory fallback.

Redis is free and open-source. If Redis is not available locally,
the system automatically falls back to an in-memory LRU cache.
"""

import json
import logging
import time
from typing import Optional, Any
from collections import OrderedDict
from app.config import settings

logger = logging.getLogger(__name__)

_redis_client = None
_redis_available = None  # None = not checked yet


class InMemoryCache:
    """Simple LRU in-memory cache as Redis fallback."""

    def __init__(self, max_size: int = 1000):
        self._cache: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self._max_size = max_size

    async def get(self, key: str) -> Optional[str]:
        if key in self._cache:
            value, expiry = self._cache[key]
            if expiry == 0 or time.time() < expiry:
                self._cache.move_to_end(key)
                return value
            else:
                del self._cache[key]
        return None

    async def set(self, key: str, value: str, ttl: int = 0):
        if key in self._cache:
            self._cache.move_to_end(key)
        self._cache[key] = (value, time.time() + ttl if ttl > 0 else 0)
        if len(self._cache) > self._max_size:
            self._cache.popitem(last=False)

    async def delete(self, key: str):
        self._cache.pop(key, None)

    async def exists(self, key: str) -> bool:
        result = await self.get(key)
        return result is not None

    async def flush(self):
        self._cache.clear()

    async def close(self):
        self._cache.clear()


_memory_cache = InMemoryCache()


async def _get_redis():
    """Try to connect to Redis. Returns None if unavailable."""
    global _redis_client, _redis_available

    if _redis_available is False:
        return None

    if _redis_client is not None:
        return _redis_client

    if not settings.REDIS_URL:
        _redis_available = False
        logger.info("No REDIS_URL configured, using in-memory cache")
        return None

    try:
        import redis.asyncio as aioredis
        client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
        )
        await client.ping()
        _redis_client = client
        _redis_available = True
        logger.info("Connected to Redis successfully")
        return client
    except Exception as e:
        _redis_available = False
        logger.warning(f"Redis unavailable ({e}), falling back to in-memory cache")
        return None


async def cache_get(key: str) -> Optional[Any]:
    """Get value from cache (Redis or in-memory)."""
    redis = await _get_redis()
    if redis:
        try:
            value = await redis.get(key)
            if value:
                return json.loads(value)
        except Exception as e:
            logger.warning(f"Redis get error: {e}")
    else:
        value = await _memory_cache.get(key)
        if value:
            return json.loads(value)
    return None


async def cache_set(key: str, value: Any, ttl: Optional[int] = None):
    """Set value in cache (Redis or in-memory)."""
    ttl = ttl or settings.CACHE_TTL
    serialized = json.dumps(value)

    redis = await _get_redis()
    if redis:
        try:
            await redis.set(key, serialized, ex=ttl)
        except Exception as e:
            logger.warning(f"Redis set error: {e}")
    else:
        await _memory_cache.set(key, serialized, ttl)


async def cache_delete(key: str):
    """Delete value from cache."""
    redis = await _get_redis()
    if redis:
        try:
            await redis.delete(key)
        except Exception as e:
            logger.warning(f"Redis delete error: {e}")
    else:
        await _memory_cache.delete(key)


async def cache_exists(key: str) -> bool:
    """Check if key exists in cache."""
    redis = await _get_redis()
    if redis:
        try:
            return bool(await redis.exists(key))
        except Exception:
            return False
    else:
        return await _memory_cache.exists(key)


async def close_cache():
    """Clean up cache connections."""
    global _redis_client, _redis_available
    if _redis_client:
        await _redis_client.close()
        _redis_client = None
    _redis_available = None
    await _memory_cache.close()
