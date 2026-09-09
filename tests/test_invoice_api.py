import os

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)

API_KEY = os.getenv("ANUBHAV_API_KEY", "anubhav-dev-key-2026")


def test_invoice_extract_endpoint_rejects_missing_file():
    response = client.post(
        "/v1/invoice/extract",
        headers={"X-API-Key": API_KEY},
    )

    assert response.status_code == 422


def test_invoice_extract_endpoint_requires_api_key():
    response = client.post(
        "/v1/invoice/extract"
    )

    assert response.status_code == 401


def test_invoice_extract_endpoint_rejects_invalid_api_key():
    response = client.post(
        "/v1/invoice/extract",
        headers={"X-API-Key": "wrong-key"},
    )

    assert response.status_code == 401