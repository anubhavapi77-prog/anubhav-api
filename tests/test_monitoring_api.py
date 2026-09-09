from fastapi.testclient import TestClient

from main import app
from app.accounts import (
    create_account,
    create_project,
    create_api_key,
)
from app.usage import record_usage


client = TestClient(app)


def test_monitoring_endpoint_returns_account_usage():
    create_account(
        "monitor-api-account-001",
        "Monitoring API Company",
    )

    create_project(
        "monitor-api-project-001",
        "monitor-api-account-001",
        "Production",
    )

    create_api_key(
        "monitor-api-key-001",
        "monitor-api-project-001",
        "monitor-api-key",
    )

    for _ in range(10):
        record_usage("monitor-api-key")

    response = client.get(
        "/v1/monitoring",
        headers={"X-API-Key": "monitor-api-key"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["account_id"] == "monitor-api-account-001"
    assert data["usage"] == 10
    assert data["quota"] == 25
    assert data["remaining"] == 15
    assert data["usage_percent"] == 40
    assert data["suspicious"] is False


def test_monitoring_endpoint_flags_high_usage():
    create_account(
        "monitor-api-account-002",
        "High Usage Company",
    )

    create_project(
        "monitor-api-project-002",
        "monitor-api-account-002",
        "Production",
    )

    create_api_key(
        "monitor-api-key-002",
        "monitor-api-project-002",
        "high-usage-api-key",
    )

    for _ in range(23):
        record_usage("high-usage-api-key")

    response = client.get(
        "/v1/monitoring",
        headers={"X-API-Key": "high-usage-api-key"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["usage"] == 23
    assert data["remaining"] == 2
    assert data["usage_percent"] == 92
    assert data["suspicious"] is True
    assert data["suspicious_reason"] == (
        "Usage has reached 90% or more of the account quota."
    )


def test_monitoring_endpoint_requires_api_key():
    response = client.get("/v1/monitoring")

    assert response.status_code == 401