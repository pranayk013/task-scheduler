import pytest

from app.worker.retry import calculate_backoff
from app.tasks.data_cleanup import handle_data_cleanup
from app.tasks.report_gen import handle_generate_report


@pytest.mark.asyncio
async def test_data_cleanup_handler():
    payload = {
        "records": [
            {"name": "  John  ", "email": "JOHN@TEST.COM", "phone": "1234567890"},
            {"name": "Jane", "email": "jane@test.com", "phone": "555-123-4567"},
        ]
    }
    result = await handle_data_cleanup(payload)
    assert result["original_count"] == 2
    assert result["cleaned_count"] == 2
    assert result["changes_made"] > 0

    cleaned = result["cleaned_records"]
    assert cleaned[0]["name"] == "John"
    assert cleaned[0]["email"] == "john@test.com"
    assert cleaned[0]["phone"] == "(123) 456-7890"


@pytest.mark.asyncio
async def test_data_cleanup_default_data():
    result = await handle_data_cleanup({})
    assert result["original_count"] == 4
    assert result["changes_made"] > 0


@pytest.mark.asyncio
async def test_generate_report_handler():
    payload = {
        "data": [
            {"product": "A", "quantity": 10, "price": 5.0},
            {"product": "B", "quantity": 20, "price": 3.0},
        ],
        "report_name": "test_report",
    }
    result = await handle_generate_report(payload)
    assert result["row_count"] == 2
    assert result["total_revenue"] == 110.0
    assert "output_path" in result


@pytest.mark.asyncio
async def test_generate_report_default_data():
    result = await handle_generate_report({})
    assert result["row_count"] == 5
    assert "output_path" in result


def test_exponential_backoff():
    assert calculate_backoff(1) == 2.0
    assert calculate_backoff(2) == 4.0
    assert calculate_backoff(3) == 8.0
    assert calculate_backoff(4) == 16.0


def test_backoff_increases():
    prev = 0
    for attempt in range(1, 6):
        delay = calculate_backoff(attempt)
        assert delay > prev
        prev = delay
