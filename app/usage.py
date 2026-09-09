from collections import defaultdict

from app.plans import PLANS
from app.clients import get_client_by_api_key


_usage = defaultdict(int)


def record_usage(api_key: str) -> int:
    _usage[api_key] += 1
    return _usage[api_key]


def get_usage(api_key: str) -> int:
    return _usage[api_key]


def get_quota(api_key: str, plan: str = "free") -> int:
    client = get_client_by_api_key(api_key)

    if client:
        plan = client["plan"]

        plan_config = PLANS.get(plan, PLANS["free"])

        quota = plan_config["quota"]

        if client["activation_bonus_granted"]:
            quota += plan_config["activation_bonus"]

        return quota

    return PLANS.get(plan, PLANS["free"])["quota"]


def quota_available(api_key: str, plan: str = "free") -> bool:
    return get_usage(api_key) < get_quota(api_key, plan)