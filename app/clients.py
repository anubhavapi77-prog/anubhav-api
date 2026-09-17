clients = {}


def create_client(client_id: str, api_key: str, plan: str = "free"):
    from app.database import get_connection

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO client (
            client_id,
            api_key,
            plan,
            activation_bonus_granted
        )
        VALUES (%s, %s, %s, %s)
        """,
        (
            client_id,
            api_key,
            plan,
            False,
        ),
    )

    conn.commit()
    cur.close()
    conn.close()

    clients[client_id] = {
        "api_key": api_key,
        "plan": plan,
        "activation_bonus_granted": False,
    }

    return clients[client_id]

def get_client(client_id: str):
    from app.database import get_connection

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT client_id, api_key, plan, activation_bonus_granted
        FROM client
        WHERE client_id = %s
        """,
        (client_id,),
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    if not row:
        return None

    return {
        "api_key": row[1],
        "plan": row[2],
        "activation_bonus_granted": row[3],
    }


def get_client_by_api_key(api_key: str):
    from app.database import get_connection

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT client_id, api_key, plan, activation_bonus_granted
        FROM client
        WHERE api_key = %s
        """,
        (api_key,),
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    if not row:
        return None

    return {
        "api_key": row[1],
        "plan": row[2],
        "activation_bonus_granted": row[3],
    }


def grant_activation_bonus(client_id: str) -> bool:
    client = get_client(client_id)

    if not client:
        return False

    if client["activation_bonus_granted"]:
        return False

    if client["plan"] == "free":
        return False

    from app.database import get_connection

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE client
        SET activation_bonus_granted = %s
        WHERE client_id = %s
        """,
        (True, client_id),
    )

    conn.commit()
    cur.close()
    conn.close()

    return True


