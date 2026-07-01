import json
import uuid

import redis.asyncio as redis

from app.config import settings

_redis: redis.Redis | None = None


async def get_redis() -> redis.Redis:
    global _redis
    if _redis is None:
        _redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


QUEUE_KEY = "task_queue"
DELAYED_SET_KEY = "delayed_jobs"


async def enqueue_job(job_id: uuid.UUID, priority: int = 0) -> None:
    """Push a job ID onto the Redis list. Higher priority = pushed to the front."""
    r = await get_redis()
    score = -priority  # lower score = higher priority in sorted set
    await r.zadd(QUEUE_KEY, {str(job_id): score})


async def enqueue_delayed_job(
    job_id: uuid.UUID, run_at_timestamp: float
) -> None:
    """Add a job to the delayed set, scored by its scheduled run time."""
    r = await get_redis()
    await r.zadd(DELAYED_SET_KEY, {str(job_id): run_at_timestamp})


async def dequeue_job() -> str | None:
    """Pop the highest-priority job ID from the queue (lowest score)."""
    r = await get_redis()
    result = await r.zpopmin(QUEUE_KEY, count=1)
    if result:
        job_id, _score = result[0]
        return job_id
    return None


async def promote_delayed_jobs() -> list[str]:
    """Move delayed jobs whose run_at has passed into the main queue."""
    import time

    r = await get_redis()
    now = time.time()
    ready_jobs = await r.zrangebyscore(DELAYED_SET_KEY, "-inf", now)
    promoted = []
    for job_id in ready_jobs:
        await r.zrem(DELAYED_SET_KEY, job_id)
        await r.zadd(QUEUE_KEY, {job_id: 0})
        promoted.append(job_id)
    return promoted


async def remove_from_queue(job_id: uuid.UUID) -> bool:
    """Remove a job from the queue (used for cancellation)."""
    r = await get_redis()
    removed_main = await r.zrem(QUEUE_KEY, str(job_id))
    removed_delayed = await r.zrem(DELAYED_SET_KEY, str(job_id))
    return bool(removed_main or removed_delayed)


async def queue_length() -> int:
    r = await get_redis()
    return await r.zcard(QUEUE_KEY)


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None
