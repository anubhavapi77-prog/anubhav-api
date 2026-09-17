import pytest

from app.database import get_connection
from app.clients import create_client


@pytest.fixture(autouse=True)
def clean_test_database():
    yield

    conn = get_connection()
    cur = conn.cursor()

    for table in ["api_key", "project", "account", "client"]:
        cur.execute(f"DELETE FROM {table}")

    conn.commit()

    cur.close()
    conn.close()


@pytest.fixture(autouse=True)
def create_rate_limit_test_client():
    create_client(
        "rate-limit-test-client",
        "anubhav-dev-key-2026",
        "free",
    )
