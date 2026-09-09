import os

from fastapi import Header, HTTPException

from app.usage import quota_available, record_usage


API_KEY = os.getenv("ANUBHAV_API_KEY")


def verify_api_key(x_api_key: str | None = Header(default=None)):
    if not API_KEY:
        raise HTTPException(
            status_code=500,
            detail="API key is not configured."
        )

    if x_api_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key."
        )

    if not quota_available(x_api_key):
        raise HTTPException(
            status_code=429,
            detail="API usage quota exceeded."
        )

    record_usage(x_api_key)

    return True