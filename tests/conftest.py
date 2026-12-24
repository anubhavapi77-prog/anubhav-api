
import os
from urllib.parse import unquote, urlsplit

import pytest
import pg8000

os.environ["ANUBHAV_ENV"] = "testing"

from app.clients import create_client


TEST_DATABASE_NAME = "anubhav_api_test"

# Child tables must be cleared before their parent tables.
TEST_TABLES = (
    "account_sessions",
    "password_reset_tokens",
    "account_credentials",
    "api_rate_limit_events",
    "payment_reconciliation_items",
    "razorpay_webhook_events",
    "payment_reconciliation_runs",
    "subscription_history",
    "account_usage_periods",
    "client_usage_periods",
    "environment_usage_periods",
    "account_subscriptions",
    "payment_orders",
    "payment",
    "api_key",
    "project",
    "account",
    "client",
)


def get_test_connection():
    database_url = os.environ.get("ANUBHAV_TEST_DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "ANUBHAV_TEST_DATABASE_URL is required. "
            "Tests are blocked to protect the production database."
        )

    parsed = urlsplit(database_url)

    if parsed.scheme not in ("postgresql", "postgres"):
        raise RuntimeError("Test database URL must use PostgreSQL.")

    if parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise RuntimeError("Tests may only connect to localhost.")

    if unquote(parsed.path.lstrip("/")) != TEST_DATABASE_NAME:
        raise RuntimeError(
            f"Tests may only use the {TEST_DATABASE_NAME} database."
        )

    if not parsed.username or parsed.password is None:
        raise RuntimeError("Test database credentials are missing.")

    return pg8000.dbapi.connect(
        user=unquote(parsed.username),
        password=unquote(parsed.password),
        host=parsed.hostname,
        port=parsed.port or 5432,
        database=TEST_DATABASE_NAME,
    )


def clear_test_database():
    conn = get_test_connection()
    cur = conn.cursor()

    try:
        for table in TEST_TABLES:
            cur.execute(f"DELETE FROM public.{table}")

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


@pytest.fixture(autouse=True)
def isolate_test_database():
    clear_test_database()

    create_client(
        "rate-limit-test-client",
        "anubhav-dev-key-2026",
        "free",
    )

    yield

    clear_test_database()
