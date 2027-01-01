import os
import time


class MemoryStore:
    """For tests and quick local runs. Data is lost on restart."""

    def __init__(self):
        self.keys, self.used, self.hits = {}, {}, {}

    async def create_key(self, key_hash: str, rpm: int, budget: int):
        self.keys[key_hash] = {"rpm": rpm, "budget": budget}

    async def get_key(self, key_hash: str) -> dict | None:
        return self.keys.get(key_hash)

    async def hit(self, key_hash: str) -> int:
        """Count a request in the current one minute window."""
        slot = (key_hash, int(time.time() // 60))
        self.hits[slot] = self.hits.get(slot, 0) + 1
        return self.hits[slot]

    async def get_used(self, key_hash: str) -> int:
        return self.used.get(key_hash, 0)

    async def add_used(self, key_hash: str, tokens: int):
        self.used[key_hash] = self.used.get(key_hash, 0) + tokens


class RedisStore:
    def __init__(self, url: str):
        from redis.asyncio import from_url
        self.redis = from_url(url, decode_responses=True)

    async def create_key(self, key_hash: str, rpm: int, budget: int):
        await self.redis.hset(f"key:{key_hash}", mapping={"rpm": rpm, "budget": budget})

    async def get_key(self, key_hash: str) -> dict | None:
        data = await self.redis.hgetall(f"key:{key_hash}")
        return {name: int(value) for name, value in data.items()} or None

    async def hit(self, key_hash: str) -> int:
        slot = f"rate:{key_hash}:{int(time.time() // 60)}"
        async with self.redis.pipeline(transaction=True) as pipe:
            count, _ = await pipe.incr(slot).expire(slot, 60).execute()
        return count

    async def get_used(self, key_hash: str) -> int:
        return int(await self.redis.get(f"used:{key_hash}") or 0)

    async def add_used(self, key_hash: str, tokens: int):
        await self.redis.incrby(f"used:{key_hash}", tokens)


url = os.getenv("REDIS_URL")
store = RedisStore(url) if url else MemoryStore()
