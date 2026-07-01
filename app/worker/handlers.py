import logging
from typing import Any, Callable, Coroutine

from app.tasks.data_cleanup import handle_data_cleanup
from app.tasks.image_resize import handle_resize_image
from app.tasks.report_gen import handle_generate_report

logger = logging.getLogger(__name__)

HandlerFunc = Callable[[dict], Coroutine[Any, Any, dict | None]]

HANDLER_REGISTRY: dict[str, HandlerFunc] = {
    "resize_image": handle_resize_image,
    "generate_report": handle_generate_report,
    "data_cleanup": handle_data_cleanup,
}


def get_handler(job_type: str) -> HandlerFunc | None:
    return HANDLER_REGISTRY.get(job_type)
