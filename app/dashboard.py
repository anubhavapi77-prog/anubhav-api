def get_dashboard_summary(
    account_id: str,
    plan: str,
    price: int,
    quota: int,
    used: int,
) -> dict:
    remaining = max(quota - used, 0)

    if quota > 0:
        usage_percent = (used / quota) * 100
    else:
        usage_percent = 0

    return {
        "account_id": account_id,
        "plan": plan,
        "price": price,
        "quota": quota,
        "used": used,
        "remaining": remaining,
        "usage_percent": usage_percent,
    }