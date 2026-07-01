import csv
import io
import logging
import os
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

OUTPUT_DIR = "/tmp/task_scheduler_output"

SAMPLE_DATA = [
    {"id": 1, "product": "Widget A", "quantity": 150, "price": 9.99},
    {"id": 2, "product": "Widget B", "quantity": 85, "price": 14.50},
    {"id": 3, "product": "Gadget X", "quantity": 320, "price": 4.75},
    {"id": 4, "product": "Gadget Y", "quantity": 42, "price": 29.99},
    {"id": 5, "product": "Thingamajig", "quantity": 200, "price": 7.25},
]


async def handle_generate_report(payload: dict) -> dict:
    """
    Generate a CSV report from provided data or sample data.

    Expected payload:
        - data (list[dict], optional): rows of data to include
        - report_name (str, optional): name for the report file
    """
    data = payload.get("data", SAMPLE_DATA)
    report_name = payload.get("report_name", "sales_report")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(OUTPUT_DIR, f"{report_name}_{timestamp}.csv")

    if not data:
        raise ValueError("No data provided and sample data is empty")

    fieldnames = list(data[0].keys())

    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

    total_revenue = sum(row.get("quantity", 0) * row.get("price", 0) for row in data)

    logger.info("Generated report with %d rows at %s", len(data), output_path)

    return {
        "output_path": output_path,
        "row_count": len(data),
        "columns": fieldnames,
        "total_revenue": round(total_revenue, 2),
    }
