import pytest
import pytest_asyncio
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_create_job(client: AsyncClient):
    payload = {
        "type": "resize_image",
        "payload": {"width": 100, "height": 100},
        "priority": 5,
    }
    response = await client.post("/api/jobs", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "resize_image"
    assert data["status"] == "queued"
    assert data["priority"] == 5
    assert data["payload"] == {"width": 100, "height": 100}


@pytest.mark.asyncio
async def test_create_job_invalid_type(client: AsyncClient):
    payload = {"type": "nonexistent_type", "payload": {}}
    response = await client.post("/api/jobs", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_jobs_empty(client: AsyncClient):
    response = await client.get("/api/jobs")
    assert response.status_code == 200
    data = response.json()
    assert data["jobs"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_list_jobs_with_data(client: AsyncClient):
    for job_type in ["resize_image", "generate_report", "data_cleanup"]:
        await client.post("/api/jobs", json={"type": job_type, "payload": {}})

    response = await client.get("/api/jobs")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["jobs"]) == 3


@pytest.mark.asyncio
async def test_get_job_by_id(client: AsyncClient):
    create_resp = await client.post(
        "/api/jobs", json={"type": "data_cleanup", "payload": {"records": []}}
    )
    job_id = create_resp.json()["id"]

    response = await client.get(f"/api/jobs/{job_id}")
    assert response.status_code == 200
    assert response.json()["id"] == job_id


@pytest.mark.asyncio
async def test_get_job_not_found(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = await client.get(f"/api/jobs/{fake_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_cancel_job(client: AsyncClient):
    create_resp = await client.post(
        "/api/jobs", json={"type": "resize_image", "payload": {}}
    )
    job_id = create_resp.json()["id"]

    response = await client.delete(f"/api/jobs/{job_id}")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_cancel_nonexistent_job(client: AsyncClient):
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = await client.delete(f"/api/jobs/{fake_id}")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_filter_jobs_by_status(client: AsyncClient):
    await client.post("/api/jobs", json={"type": "resize_image", "payload": {}})
    await client.post("/api/jobs", json={"type": "data_cleanup", "payload": {}})

    response = await client.get("/api/jobs?status=queued")
    assert response.status_code == 200
    data = response.json()
    assert all(j["status"] == "queued" for j in data["jobs"])


@pytest.mark.asyncio
async def test_filter_jobs_by_type(client: AsyncClient):
    await client.post("/api/jobs", json={"type": "resize_image", "payload": {}})
    await client.post("/api/jobs", json={"type": "data_cleanup", "payload": {}})

    response = await client.get("/api/jobs?type=resize_image")
    assert response.status_code == 200
    data = response.json()
    assert all(j["type"] == "resize_image" for j in data["jobs"])


@pytest.mark.asyncio
async def test_stats_endpoint(client: AsyncClient):
    await client.post("/api/jobs", json={"type": "resize_image", "payload": {}})

    response = await client.get("/api/stats")
    assert response.status_code == 200
    data = response.json()
    assert data["total_jobs"] >= 1
    assert isinstance(data["by_status"], dict)
