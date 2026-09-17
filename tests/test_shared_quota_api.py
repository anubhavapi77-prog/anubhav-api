import os

from fastapi.testclient import TestClient

from main import app
from app.accounts import (
    create_account,
    create_project,
    create_api_key,
)
from app.usage import record_usage


client = TestClient(app)

DEV_API_KEY = os.getenv(
    "ANUBHAV_API_KEY",
    "anubhav-dev-key-2026",
)


def test_valid_existing_api_key_still_works():
    response = client.post(
        "/v1/gst/calculate",
        headers={"X-API-Key": DEV_API_KEY},
        json={
            "amount": 1000,
            "gst_rate": 18,
            "tax_type": "intra_state",
        },
    )

    assert response.status_code == 200


def test_invalid_api_key_is_rejected():
    response = client.post(
        "/v1/gst/calculate",
        headers={"X-API-Key": "invalid-key"},
        json={
            "amount": 1000,
            "gst_rate": 18,
            "tax_type": "intra_state",
        },
    )

    assert response.status_code == 401


def test_shared_account_quota_rejects_request_after_limit():
    create_account(
        "api-quota-account-001",
        "API Quota Company",
    )

    create_project(
        "api-quota-project-001",
        "api-quota-account-001",
        "Production",
    )

    create_project(
        "api-quota-project-002",
        "api-quota-account-001",
        "Development",
    )

    create_api_key(
        "api-quota-key-001",
        "api-quota-project-001",
        "api-production-key",
    )

    create_api_key(
        "api-quota-key-002",
        "api-quota-project-002",
        "api-development-key",
    )

    for _ in range(25):
        record_usage("api-production-key")

    response = client.post(
        "/v1/gst/calculate",
        headers={"X-API-Key": "api-development-key"},
        json={
            "amount": 1000,
            "gst_rate": 18,
            "tax_type": "intra_state",
        },
    )

    assert response.status_code == 429

def test_account_api_key_can_be_resolved():
    create_account(
        "api-quota-account-001",
        "API Quota Company",
    )

    create_project(
        "api-quota-project-002",
        "api-quota-account-001",
        "Development",
    )

    create_api_key(
        "api-quota-key-002",
        "api-quota-project-002",
        "api-development-key",
    )

    from app.accounts import get_api_key

    key_data = get_api_key("api-quota-key-002")

    assert key_data is not None
    assert key_data["api_key"] == "api-development-key"
    assert key_data["account_id"] == "api-quota-account-001"
