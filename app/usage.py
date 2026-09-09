from collections import defaultdict

from app.plans import PLANS
from app.clients import get_client_by_api_key
from app.accounts import api_keys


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


def get_account_usage(account_id: str) -> int:
    total_usage = 0

    for key_data in api_keys.values():
        if key_data["account_id"] == account_id:
            total_usage += _usage[key_data["api_key"]]

    return total_usage


def get_account_quota(account_id: str, plan: str = "free") -> int:
    account_plan = plan

    for key_data in api_keys.values():
        if key_data["account_id"] == account_id:
            client = get_client_by_api_key(key_data["api_key"])

            if client:
                account_plan = client["plan"]
                plan_config = PLANS.get(
                    account_plan,
                    PLANS["free"],
                )

                quota = plan_config["quota"]

                if client["activation_bonus_granted"]:
                    quota += plan_config["activation_bonus"]

                return quota

    return PLANS.get(account_plan, PLANS["free"])["quota"]


def account_quota_available(
    account_id: str,
    plan: str = "free",
) -> bool:
    return get_account_usage(account_id) < get_account_quota(
        account_id,
        plan,
    )