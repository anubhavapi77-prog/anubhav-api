from collections import defaultdict


_usage = defaultdict(int)

PLAN_QUOTAS = {
    "free": 25,
    "basic": 500,
    "pro": 2500,
    "business": 5000,
}


def record_usage(api_key: str) -> int:
    _usage[api_key] += 1
    return _usage[api_key]


def get_usage(api_key: str) -> int:
    return _usage[api_key]


def get_quota(api_key: str, plan: str = "free") -> int:
    return PLAN_QUOTAS.get(plan, PLAN_QUOTAS["free"])


def quota_available(api_key: str, plan: str = "free") -> bool:
    return get_usage(api_key) < get_quota(api_key, plan)