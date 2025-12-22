"""
Contract tests for health check endpoints.

These tests verify that the health endpoints conform to the API contract
and return the expected response structure.
"""

import pytest
from httpx import AsyncClient, ASGITransport

from src.presentation.api.main import app


@pytest.mark.asyncio
async def test_health_endpoint_returns_200():
    """
    Test that GET /health returns 200 OK.

    Contract requirement: Health endpoint must always return 200 if service is running.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200, "Health endpoint should return 200 OK"


@pytest.mark.asyncio
async def test_health_endpoint_response_structure():
    """
    Test that GET /health returns correct response structure.

    Contract requirement: Response must include status, timestamp, service, and version.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    data = response.json()

    # Verify required fields are present
    assert "status" in data, "Response must include 'status' field"
    assert "timestamp" in data, "Response must include 'timestamp' field"
    assert "service" in data, "Response must include 'service' field"
    assert "version" in data, "Response must include 'version' field"

    # Verify field values
    assert data["status"] == "healthy", "Status should be 'healthy'"
    assert isinstance(data["timestamp"], str), "Timestamp should be a string (ISO format)"
    assert isinstance(data["service"], str), "Service name should be a string"
    assert isinstance(data["version"], str), "Version should be a string"


@pytest.mark.asyncio
async def test_health_endpoint_timestamp_format():
    """
    Test that GET /health returns ISO 8601 formatted timestamp.

    Contract requirement: Timestamp must be in ISO 8601 format with UTC timezone.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    data = response.json()
    timestamp = data["timestamp"]

    # Verify ISO 8601 format (basic check - should contain 'T' and end with 'Z' or offset)
    assert "T" in timestamp, "Timestamp should be ISO 8601 format with date and time separated by 'T'"
    # Should be UTC (ends with Z or +00:00)
    assert timestamp.endswith("Z") or "+00:00" in timestamp, "Timestamp should be in UTC timezone"


@pytest.mark.asyncio
async def test_readiness_endpoint_returns_valid_status():
    """
    Test that GET /ready returns valid status code (200 or 503).

    Contract requirement: Readiness endpoint returns 200 if ready, 503 if not ready.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/ready")

    # Should return either 200 (ready) or 503 (not ready)
    assert response.status_code in [200, 503], "Readiness endpoint should return 200 or 503"


@pytest.mark.asyncio
async def test_readiness_endpoint_response_structure():
    """
    Test that GET /ready returns correct response structure.

    Contract requirement: Response must include status, timestamp, and checks.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/ready")

    data = response.json()

    # Verify required fields are present
    assert "status" in data, "Response must include 'status' field"
    assert "timestamp" in data, "Response must include 'timestamp' field"
    assert "checks" in data, "Response must include 'checks' field"

    # Verify status field value
    assert data["status"] in ["ready", "not_ready"], "Status should be 'ready' or 'not_ready'"

    # Verify checks structure
    checks = data["checks"]
    assert isinstance(checks, dict), "Checks should be a dictionary"
    assert "database" in checks, "Checks must include 'database' status"
    assert "kubernetes" in checks, "Checks must include 'kubernetes' status"


@pytest.mark.asyncio
async def test_readiness_endpoint_includes_error_when_not_ready():
    """
    Test that GET /ready includes error field when service is not ready (503).

    Contract requirement: If status is not_ready (503), response must include error message.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/ready")

    data = response.json()

    # If service is not ready, error field should be present
    if response.status_code == 503:
        assert "error" in data, "Response must include 'error' field when not ready (503)"
        assert isinstance(data["error"], str), "Error should be a string"
        assert len(data["error"]) > 0, "Error message should not be empty"


@pytest.mark.asyncio
async def test_health_endpoint_content_type():
    """
    Test that health endpoints return JSON content type.

    Contract requirement: All API endpoints must return application/json.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        health_response = await client.get("/health")
        ready_response = await client.get("/ready")

    assert "application/json" in health_response.headers["content-type"], \
        "Health endpoint must return JSON content type"
    assert "application/json" in ready_response.headers["content-type"], \
        "Readiness endpoint must return JSON content type"
