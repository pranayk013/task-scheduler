import io
import logging
import os

from PIL import Image

logger = logging.getLogger(__name__)

OUTPUT_DIR = "/tmp/task_scheduler_output"


async def handle_resize_image(payload: dict) -> dict:
    """
    Resize an image to the specified dimensions.

    Expected payload:
        - width (int): target width
        - height (int): target height
        - input_path (str, optional): path to source image
        - color (str, optional): color for a generated test image (default "blue")

    If no input_path is provided, a sample image is generated for demonstration.
    """
    width = payload.get("width", 200)
    height = payload.get("height", 200)
    input_path = payload.get("input_path")
    color = payload.get("color", "blue")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if input_path and os.path.exists(input_path):
        img = Image.open(input_path)
    else:
        img = Image.new("RGB", (800, 600), color=color)
        logger.info("No input image provided — generated a sample %s image", color)

    original_size = img.size
    img = img.resize((width, height), Image.LANCZOS)

    output_path = os.path.join(OUTPUT_DIR, f"resized_{width}x{height}.png")
    img.save(output_path, "PNG")
    logger.info("Saved resized image to %s", output_path)

    return {
        "original_size": list(original_size),
        "new_size": [width, height],
        "output_path": output_path,
    }
