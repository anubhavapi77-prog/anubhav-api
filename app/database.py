
import os
import ssl
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pg8000
from dotenv import load_dotenv


load_dotenv()


def get_connection():
    environment = os.environ.get("ANUBHAV_ENV", "").strip().lower()

    if environment == "testing":
        database_url = os.environ.get("ANUBHAV_TEST_DATABASE_URL")
        is_test_database = True
    else:
        database_url = os.environ.get("DATABASE_URL")
        is_test_database = False

    if not database_url:
        raise RuntimeError("Database URL is not configured.")

    parsed = urlsplit(database_url)

    if parsed.scheme not in ("postgresql", "postgres"):
        raise ValueError("DATABASE_URL must use PostgreSQL.")

    if not parsed.hostname or not parsed.username or parsed.password is None:
        raise ValueError("Database URL is missing required connection details.")

    database = unquote(parsed.path.lstrip("/"))

    if not database:
        raise ValueError("Database name is missing.")

    try:
        connection_timeout = int(os.environ.get('DB_CONNECT_TIMEOUT', '10'))
    except ValueError:
        raise ValueError('DB_CONNECT_TIMEOUT must be a positive integer.') from None

    if connection_timeout < 1:
        raise ValueError('DB_CONNECT_TIMEOUT must be a positive integer.')

    if is_test_database:
        if parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise RuntimeError("Test database must be hosted on localhost.")

        if database != "anubhav_api_test":
            raise RuntimeError("Only anubhav_api_test is allowed for tests.")

    return pg8000.dbapi.connect(
        user=unquote(parsed.username),
        password=unquote(parsed.password),
        host=parsed.hostname,
        port=parsed.port or 5432,
        database=database,
        timeout=connection_timeout,
        **(
            {}
            if is_test_database
            else {
                "ssl_context": ssl.create_default_context(
                    cafile=str(
                        Path(__file__).resolve().parent.parent
                        / "prod-ca-2021.crt"
                    )
                )
            }
        ),
    )
