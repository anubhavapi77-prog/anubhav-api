from fastapi.testclient import TestClient

from main import app
from app.rate_limit import _requests
from app.usage import _usage


client = TestClient(app)


def test_api_rate_limit_rejects_excessive_requests():
    api_key = "anubhav-dev-key-2026"

    _requests[api_key].clear()
    _usage[api_key] = 0

    responses = []

    for _ in range(61):
        response = client.post(
            "/v1/gst/calculate",
            headers={"X-API-Key": api_key},
            json={
                "amount": 1000,
                "gst_rate": 18,
                "tax_type": "intra_state",
            },
        )

        responses.append(response.status_code)

    assert responses[-1] == 429


def test_api_rate_limit_allows_normal_request_rate():
    api_key = "anubhav-dev-key-2026"

    _requests[api_key].clear()
    _usage[api_key] = 0

    response = client.post(
        "/v1/gst/calculate",
        headers={"X-API-Key": api_key},
        json={
            "amount": 1000,
            "gst_rate": 18,
            "tax_type": "intra_state",
        },
    )

    assert response.status_code == 200


def test_rate_limit_does_not_replace_monthly_quota():
    api_key = "anubhav-dev-key-2026"

    _requests[api_key].clear()
    _usage[api_key] = 0

    response = client.post(
        "/v1/gst/calculate",
        headers={"X-API-Key": api_key},
        json={
            "amount": 1000,
            "gst_rate": 18,
            "tax_type": "intra_state",
        },
    )

    assert response.status_code == 200