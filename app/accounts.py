from app.database import get_connection
accounts = {}
projects = {}
api_keys = {}


def create_account(account_id: str, name: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO account (account_id, name) VALUES (%s, %s)",
        (account_id, name),
    )

    conn.commit()
    cur.close()
    conn.close()
    accounts[account_id] = {
    "account_id": account_id,
    "name": name,
}

    return {
        "account_id": account_id,
        "name": name,
    }


def get_account(account_id: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT account_id, name FROM account WHERE account_id = %s",
        (account_id,),
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    if not row:
        return None

    return {
        "account_id": row[0],
        "name": row[1],
    }


def create_project(project_id: str, account_id: str, name: str):
    if not get_account(account_id):
        return None

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO project (project_id, account_id, name) VALUES (%s, %s, %s)",
        (project_id, account_id, name),
    )

    conn.commit()
    cur.close()
    conn.close()

    projects[project_id] = {
        "project_id": project_id,
        "account_id": account_id,
        "name": name,
    }

    return projects[project_id]


def get_project(project_id: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT project_id, account_id, name FROM project WHERE project_id = %s",
        (project_id,),
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    if not row:
        return None

    return {
        "project_id": row[0],
        "account_id": row[1],
        "name": row[2],
    }


def create_api_key(key_id: str, project_id: str, api_key: str):
    project = get_project(project_id)
    if not project:
        return None

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO api_key (key_id, project_id, account_id, api_key)
        VALUES (%s, %s, %s, %s)
        """,
        (
            key_id,
            project_id,
            project["account_id"],
            api_key,
        ),
    )

    conn.commit()
    cur.close()
    conn.close()

    api_keys[key_id] = {
        "key_id": key_id,
        "project_id": project_id,
        "account_id": project["account_id"],
        "api_key": api_key,
    }

    return api_keys[key_id]


def get_api_key(key_id: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT key_id, project_id, account_id, api_key FROM api_key WHERE key_id = %s",
        (key_id,),
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    if not row:
        return None

    return {
        "key_id": row[0],
        "project_id": row[1],
        "account_id": row[2],
        "api_key": row[3],
    }