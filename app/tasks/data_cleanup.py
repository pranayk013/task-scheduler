import logging
import re

logger = logging.getLogger(__name__)


async def handle_data_cleanup(payload: dict) -> dict:
    """
    Clean and normalize a list of records.

    Expected payload:
        - records (list[dict]): list of records to clean
        - operations (list[str], optional): which cleanup operations to apply
          Supported: "trim_whitespace", "lowercase_emails", "remove_nulls",
                     "normalize_phones"

    If no records provided, uses sample dirty data for demonstration.
    """
    records = payload.get("records", _sample_dirty_data())
    operations = payload.get(
        "operations",
        ["trim_whitespace", "lowercase_emails", "remove_nulls", "normalize_phones"],
    )

    original_count = len(records)
    cleaned = [dict(r) for r in records]
    changes_made = 0

    for record in cleaned:
        for key, value in list(record.items()):
            if "trim_whitespace" in operations and isinstance(value, str):
                stripped = value.strip()
                if stripped != value:
                    record[key] = stripped
                    changes_made += 1

            if "lowercase_emails" in operations and key == "email" and isinstance(value, str):
                lower = value.lower().strip()
                if lower != value:
                    record[key] = lower
                    changes_made += 1

            if "remove_nulls" in operations and value is None:
                record[key] = ""
                changes_made += 1

            if "normalize_phones" in operations and key == "phone" and isinstance(value, str):
                digits = re.sub(r"\D", "", value)
                if len(digits) == 10:
                    normalized = f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
                    if normalized != value:
                        record[key] = normalized
                        changes_made += 1

    logger.info("Cleaned %d records with %d changes", original_count, changes_made)

    return {
        "original_count": original_count,
        "cleaned_count": len(cleaned),
        "changes_made": changes_made,
        "operations_applied": operations,
        "cleaned_records": cleaned,
    }


def _sample_dirty_data() -> list[dict]:
    return [
        {"name": "  John Doe  ", "email": "JOHN@EXAMPLE.COM", "phone": "1234567890"},
        {"name": "Jane Smith", "email": "  Jane@Test.Com  ", "phone": "123-456-7890"},
        {"name": "Bob ", "email": None, "phone": "(555) 1234567"},
        {"name": " Alice", "email": "alice@demo.com", "phone": "9876543210"},
    ]
