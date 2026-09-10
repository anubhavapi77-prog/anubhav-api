from fastapi.testclient import TestClient

from main import app
from app.clients import create_client, get_client


client = TestClient(app)


def test_payment_activation_endpoint_activates_paid_plan():
    create_client(
        "payment-api-basic-001",
        "payment-api-basic-key",
        "free",
    )

    response = client.post(
        "/v1/payment/activate",
        headers={"X-API-Key": "payment-api-basic-key"},
        json={
            "client_id": "payment-api-basic-001",
            "plan": "basic",
            "payment_status": "success",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["client_id"] == "payment-api-basic-001"
    assert data["plan"] == "basic"
    assert data["payment_status"] == "success"
    assert data["activated"] is True

    updated_client = get_client("payment-api-basic-001")

    assert updated_client["plan"] == "basic"
    assert updated_client["activation_bonus_granted"] is True

def test_payment_activation_endpoint_rejects_failed_payment():
    create_client(
        "payment-api-failed-001",
        "payment-api-failed-key",
        "free",
    )

    response = client.post(
        "/v1/payment/activate",
        headers={"X-API-Key": "payment-api-failed-key"},
        json={
            "client_id": "payment-api-failed-001",
            "plan": "basic",
            "payment_status": "failed",
        },
    )

    assert response.status_code == 400

    data = response.json()

    assert data["detail"] == "Payment activation failed."

    updated_client = get_client("payment-api-failed-001")

    assert updated_client["plan"] == "free"
    assert updated_client["activation_bonus_granted"] is False


def test_payment_activation_endpoint_rejects_pending_and_cancelled():
    create_client(
        "payment-api-pending-001",
        "payment-api-pending-key",
        "free",
    )

    pending_response = client.post(
        "/v1/payment/activate",
        headers={"X-API-Key": "payment-api-pending-key"},
        json={
            "client_id": "payment-api-pending-001",
            "plan": "pro",
            "payment_status": "pending",
        },
    )

    assert pending_response.status_code == 400
    assert pending_response.json()["detail"] == "Payment activation failed."

    pending_client = get_client("payment-api-pending-001")

    assert pending_client["plan"] == "free"
    assert pending_client["activation_bonus_granted"] is False

    create_client(
        "payment-api-cancelled-001",
        "payment-api-cancelled-key",
        "free",
    )

    cancelled_response = client.post(
        "/v1/payment/activate",
        headers={"X-API-Key": "payment-api-cancelled-key"},
        json={
            "client_id": "payment-api-cancelled-001",
            "plan": "business",
            "payment_status": "cancelled",
        },
    )

    assert cancelled_response.status_code == 400
    assert cancelled_response.json()["detail"] == "Payment activation failed."

    cancelled_client = get_client("payment-api-cancelled-001")

    assert cancelled_client["plan"] == "free"
    assert cancelled_client["activation_bonus_granted"] is False

def test_payment_activation_endpoint_requires_api_key():
    response = client.post(
        "/v1/payment/activate",
        json={
            "client_id": "unknown-client",
            "plan": "basic",
            "payment_status": "success",
        },
    )

    assert response.status_code == 401