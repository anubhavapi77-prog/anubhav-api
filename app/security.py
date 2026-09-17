import os

from fastapi import Header, HTTPException

from app.accounts import get_api_key
from app.clients import get_client_by_api_key
from app.usage import (
    account_quota_available,
    quota_available,
    record_usage,
)


API_KEY = os.getenv("ANUBHAV_API_KEY")


def authenticate_api_key(x_api_key: str | None = Header(default=None)):
    if not x_api_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key."
        )

    # Existing client API key
    client = get_client_by_api_key(x_api_key)

    if client:
        return {
            "type": "client",
            "client": client,
        }

    # M8 project API key
    for key_id in list_api_key_ids():
        key_data = get_api_key(key_id)

        if key_data and key_data["api_key"] == x_api_key:
            return {
                "type": "account",
                "key_data": key_data,
            }

    # Development bootstrap key
    if API_KEY and x_api_key == API_KEY:
        return {
            "type": "environment",
        }

    raise HTTPException(
        status_code=401,
        detail="Invalid or missing API key."
    )


def list_api_key_ids():
    from app.database import get_connection

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT key_id FROM api_key")

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return [row[0] for row in rows]


def verify_api_key(x_api_key: str | None = Header(default=None)):
    auth = authenticate_api_key(x_api_key)

    # Existing client-based API key
    if auth["type"] == "client":
        client = auth["client"]

        if not quota_available(
            x_api_key,
            client["plan"],
        ):
            raise HTTPException(
                status_code=429,
                detail="API usage quota exceeded."
            )

        record_usage(x_api_key)

        return True

    # M8 account-level shared quota
    if auth["type"] == "account":
        account_id = auth["key_data"]["account_id"]

        if not account_quota_available(account_id):
            raise HTTPException(
                status_code=429,
                detail="API usage quota exceeded."
            )

        record_usage(x_api_key)

        return True

    # Environment development key
    if auth["type"] == "environment":
        if not quota_available(x_api_key):
            raise HTTPException(
                status_code=429,
                detail="API usage quota exceeded."
            )

        record_usage(x_api_key)

        return True

    raise HTTPException(
        status_code=401,
        detail="Invalid or missing API key."
    )