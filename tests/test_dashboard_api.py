from fastapi.testclient import TestClient

from main import app
from app.accounts import (
    create_account,
    create_project,
    create_api_key,
)
from app.clients import create_client, grant_activation_bonus
from app.usage import record_usage


client = TestClient(app)


def test_dashboard_endpoint_returns_account_plan_and_usage():
    create_account(
        "dashboard-api-account-001",
        "Dashboard API Company",
    )

    create_project(
        "dashboard-api-project-001",
        "dashboard-api-account-001",
        "Production",
    )

    create_api_key(
        "dashboard-api-key-001",
        "dashboard-api-project-001",
        "dashboard-api-key",
    )

    create_client(
        "dashboard-api-client-001",
        "dashboard-api-key",
        "basic",
    )

    assert grant_activation_bonus("dashboard-api-client-001") is True

    for _ in range(100):
        record_usage("dashboard-api-key")

    response = client.get(
        "/v1/dashboard",
        headers={"X-API-Key": "dashboard-api-key"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["account_id"] == "dashboard-api-account-001"
    assert data["plan"] == "basic"
    assert data["price"] == 999
    assert data["quota"] == 525
    assert data["used"] == 100
    assert data["remaining"] == 425
    assert data["usage_percent"] == 100 / 525 * 100
