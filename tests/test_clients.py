from app.clients import create_client, get_client


def test_create_and_get_client():
    client = create_client(
        "client-001",
        "test-api-key",
        "free",
    )

    assert client["api_key"] == "test-api-key"
    assert client["plan"] == "free"

    stored_client = get_client("client-001")

    assert stored_client == client


def test_get_unknown_client_returns_none():
    assert get_client("unknown-client") is None