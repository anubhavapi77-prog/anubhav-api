import hashlib
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pg8000.dbapi
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "migrations"
TEST_DATABASE_NAME = "anubhav_api_test"
LOCK_ID = 84510231

REQUIRED_BASE_TABLES = (
    "client",
    "payment",
    "account",
    "api_key",
    "project",
)


def connect_test_database():
    load_dotenv(ROOT / ".env")

    database_url = os.environ.get("ANUBHAV_TEST_DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "ANUBHAV_TEST_DATABASE_URL is required. "
            "Production database execution is blocked."
        )

    parsed = urlsplit(database_url)

    if parsed.scheme not in ("postgresql", "postgres"):
        raise RuntimeError("Test database must use PostgreSQL.")

    if parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise RuntimeError("Migration runner only permits localhost.")

    database_name = unquote(parsed.path.lstrip("/"))
    if database_name != TEST_DATABASE_NAME:
        raise RuntimeError(
            f"Only {TEST_DATABASE_NAME} is permitted."
        )

    if not parsed.username or parsed.password is None:
        raise RuntimeError("Test database credentials are missing.")

    return pg8000.dbapi.connect(
        user=unquote(parsed.username),
        password=unquote(parsed.password),
        host=parsed.hostname,
        port=parsed.port or 5432,
        database=database_name,
    )


def get_migration_files():
    files = sorted(MIGRATIONS_DIR.glob("*.sql"))

    if not files:
        raise RuntimeError("No migration SQL files found.")

    for path in files:
        if not re.fullmatch(r"\d{3}_[a-z0-9_]+\.sql", path.name):
            raise RuntimeError(
                f"Invalid migration filename: {path.name}"
            )

    return files


def remove_transaction_wrappers(sql):
    cleaned_lines = []

    for line in sql.splitlines():
        if re.fullmatch(
            r"\s*(BEGIN|COMMIT)\s*;\s*(?:--.*)?",
            line,
            flags=re.IGNORECASE,
        ):
            continue

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()


def check_base_tables(cursor):
    missing = []

    for table in REQUIRED_BASE_TABLES:
        cursor.execute(
            "SELECT to_regclass(%s)",
            (f"public.{table}",),
        )

        if cursor.fetchone()[0] is None:
            missing.append(table)

    if missing:
        raise RuntimeError(
            "Required existing base tables are missing: "
            + ", ".join(missing)
        )


def run_migrations():
    files = get_migration_files()
    connection = connect_test_database()
    cursor = connection.cursor()
    lock_acquired = False

    try:
        check_base_tables(cursor)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS public.schema_migrations (
                version TEXT PRIMARY KEY,
                checksum TEXT NOT NULL,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        connection.commit()

        cursor.execute(
            "SELECT pg_advisory_lock(%s)",
            (LOCK_ID,),
        )
        connection.commit()
        lock_acquired = True

        print(f"Database: {TEST_DATABASE_NAME}")
        print("Migration execution started.")

        for path in files:
            sql = path.read_text(encoding="utf-8-sig")
            checksum = hashlib.sha256(
                sql.encode("utf-8")
            ).hexdigest()

            cursor.execute(
                """
                SELECT checksum
                FROM public.schema_migrations
                WHERE version = %s
                """,
                (path.name,),
            )

            existing = cursor.fetchone()

            if existing:
                connection.commit()

                if existing[0] != checksum:
                    raise RuntimeError(
                        f"Checksum mismatch: {path.name}. "
                        "An applied migration was modified."
                    )

                print(f"SKIPPED: {path.name}")
                continue

            cleaned_sql = remove_transaction_wrappers(sql)

            if not cleaned_sql:
                raise RuntimeError(
                    f"Migration file is empty: {path.name}"
                )

            try:
                cursor.execute(cleaned_sql)

                cursor.execute(
                    """
                    INSERT INTO public.schema_migrations
                        (version, checksum)
                    VALUES (%s, %s)
                    """,
                    (path.name, checksum),
                )

                connection.commit()
                print(f"APPLIED: {path.name}")

            except Exception:
                connection.rollback()
                raise

        print("Migration execution completed.")

    finally:
        if lock_acquired:
            try:
                connection.rollback()
                cursor.execute(
                    "SELECT pg_advisory_unlock(%s)",
                    (LOCK_ID,),
                )
                connection.commit()
            except Exception:
                connection.rollback()

        cursor.close()
        connection.close()


if __name__ == "__main__":
    run_migrations()
