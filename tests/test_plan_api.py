from app.clients import create_client, get_client
from app.plans import PLANS


def test_basic_plan_configuration():
    plan = PLANS["basic"]

    assert plan["price"] == 999
    assert plan["quota"] == 500
    assert plan["activation_bonus"] == 25


def test_pro_plan_configuration():
    plan = PLANS["pro"]

    assert plan["price"] == 3499
    assert plan["quota"] == 2500
    assert plan["activation_bonus"] == 200


def test_business_plan_configuration():
    plan = PLANS["business"]

    assert plan["price"] == 6999
    assert plan["quota"] == 5000
    assert plan["activation_bonus"] == 500


def test_free_plan_has_no_activation_bonus():
    plan = PLANS["free"]

    assert plan["price"] == 0
    assert plan["quota"] == 25
    assert plan["activation_bonus"] == 0

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_plan_endpoint_returns_basic_plan_details():
    create_client(
        "plan-api-basic",
        "plan-api-basic-key",
        "basic",
    )

    response = client.get(
        "/v1/plan",
        headers={"X-API-Key": "plan-api-basic-key"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["plan"] == "basic"
    assert data["price"] == 999
    assert data["quota"] == 500
    assert data["activation_bonus"] == 25
    assert data["activation_bonus_granted"] is False
    assert data["used"] == 0
    assert data["remaining"] == 500


def test_plan_endpoint_requires_api_key():
    response = client.get("/v1/plan")

    assert response.status_code == 401


def test_plan_endpoint_rejects_invalid_api_key():
    response = client.get(
        "/v1/plan",
        headers={"X-API-Key": "wrong-plan-key"},
    )

    assert response.status_code == 401