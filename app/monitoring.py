def get_usage_summary(
    account_id: str,
    usage: int,
    quota: int,
) -> dict:
    remaining = max(quota - usage, 0)

    if quota > 0:
        usage_percent = (usage / quota) * 100
    else:
        usage_percent = 0

    return {
        "account_id": account_id,
        "usage": usage,
        "quota": quota,
        "remaining": remaining,
        "usage_percent": usage_percent,
    }


def is_usage_suspicious(
    usage: int,
    quota: int,
) -> bool:
    if quota <= 0:
        return False

    usage_percent = (usage / quota) * 100

    return usage_percent >= 90