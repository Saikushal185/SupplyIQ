from __future__ import annotations

import unittest
from datetime import date

from backend.services import db_service
from backend.services.cache_service import CacheService


class _ExplodingCacheClient:
    async def get(self, key: str):
        raise RuntimeError(f"boom:{key}")

    async def setex(self, key: str, ttl: int, value: str):
        raise RuntimeError(f"boom:{key}:{ttl}:{value}")

    async def ping(self):
        raise RuntimeError("boom:ping")

    async def aclose(self):
        return None


class RuntimeFallbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_cache_service_falls_back_when_redis_is_unreachable(self) -> None:
        cache_service = CacheService(client=_ExplodingCacheClient(), ttl_seconds=30)

        cached = await cache_service.get_json("analytics:test")
        await cache_service.set_json("analytics:test", {"ok": True})
        ping_ok = await cache_service.ping()

        self.assertIsNone(cached)
        self.assertFalse(ping_ok)

    async def test_malformed_cache_is_a_miss(self) -> None:
        from unittest.mock import AsyncMock
        cache = CacheService(client=AsyncMock(), ttl_seconds=30)
        cache._client.get.return_value = b"invalid"
        self.assertIsNone(await cache.get_json("forecast:test"))

    def test_utc_day_bounds_are_timezone_normalized_for_timestamp_columns(self) -> None:
        start_dt, end_dt = db_service.utc_day_bounds(date(2026, 3, 31))

        self.assertIsNone(start_dt.tzinfo)
        self.assertIsNone(end_dt.tzinfo)
        self.assertEqual(start_dt.isoformat(), "2026-03-31T00:00:00")
        self.assertEqual(end_dt.isoformat(), "2026-04-01T00:00:00")


if __name__ == "__main__":
    unittest.main()
