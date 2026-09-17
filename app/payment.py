from app.clients import get_client, grant_activation_bonus
from app.plans import PLANS


VALID_PAYMENT_STATUSES = {
    "success",
    "pending",
    "failed",
    "cancelled",
}


def is_payment_successful(status: str) -> bool:
    return status.lower() == "success"


def is_valid_payment_status(status: str) -> bool:
    return status.lower() in VALID_PAYMENT_STATUSES


def activate_paid_plan(
    client_id: str,
    plan: str,
    payment_status: str,
) -> bool:
    if not is_valid_payment_status(payment_status):
        return False

    if not is_payment_successful(payment_status):
        return False

    if plan not in PLANS or plan == "free":
        return False

    client = get_client(client_id)

    if not client:
        return False

    from app.database import get_connection

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE client
        SET plan = %s
        WHERE client_id = %s
        """,
        (plan, client_id),
    )

    conn.commit()
    cur.close()
    conn.close()

    grant_activation_bonus(client_id)

    return True