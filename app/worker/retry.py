import time
import uuid

from app.config import settings
from app.services.queue import enqueue_delayed_job


def calculate_backoff(attempt: int) -> float:
    """Exponential backoff: base^attempt seconds (2s, 4s, 8s, 16s, ...)."""
    return settings.BACKOFF_BASE_SECONDS ** attempt


async def schedule_retry(job_id: uuid.UUID, attempt: int) -> None:
    """Re-enqueue a job with a delay based on exponential backoff."""
    delay = calculate_backoff(attempt)
    run_at = time.time() + delay
    await enqueue_delayed_job(job_id, run_at)
