from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_invoice_extract_endpoint_rejects_missing_file():
    response = client.post("/v1/invoice/extract")

    assert response.status_code == 422