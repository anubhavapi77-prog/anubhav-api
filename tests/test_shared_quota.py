from app.accounts import (
    create_account,
    create_project,
    create_api_key,
)

from app.plans import PLANS
from app.usage import (
    get_account_usage,
    get_account_quota,
    account_quota_available,
    record_usage,
)


def test_multiple_api_keys_consume_same_account_quota():
    create_account(
        "quota-account-001",
        "Shared Quota Company",
    )

    create_project(
        "quota-project-001",
        "quota-account-001",
        "Production",
    )

    create_project(
        "quota-project-002",
        "quota-account-001",
        "Development",
    )

    create_api_key(
        "quota-key-001",
        "quota-project-001",
        "quota-production-key",
    )

    create_api_key(
        "quota-key-002",
        "quota-project-002",
        "quota-development-key",
    )

    for _ in range(20):
        record_usage("quota-production-key")

    for _ in range(5):
        record_usage("quota-development-key")

    assert get_account_usage("quota-account-001") == 25

    assert get_account_quota("quota-account-001", "free") == 25

    assert account_quota_available("quota-account-001", "free") is False


def test_different_accounts_have_separate_quotas():
    create_account(
        "quota-account-002",
        "Company A",
    )

    create_account(
        "quota-account-003",
        "Company B",
    )

    create_project(
        "quota-project-003",
        "quota-account-002",
        "Production",
    )

    create_project(
        "quota-project-004",
        "quota-account-003",
        "Production",
    )

    create_api_key(
        "quota-key-003",
        "quota-project-003",
        "account-a-key",
    )

    create_api_key(
        "quota-key-004",
        "quota-project-004",
        "account-b-key",
    )

    for _ in range(25):
        record_usage("account-a-key")

    assert get_account_usage("quota-account-002") == 25
    assert get_account_usage("quota-account-003") == 0

    assert account_quota_available("quota-account-002", "free") is False
    assert account_quota_available("quota-account-003", "free") is True


def test_account_quota_matches_plan():
    create_account(
        "quota-account-004",
        "Plan Company",
    )

    assert get_account_quota("quota-account-004", "free") == PLANS["free"]["quota"]

def test_account_quota_becomes_unavailable_when_shared_usage_reaches_limit():
    from app.usage import (
        get_account_usage,
        account_quota_available,
        record_usage,
    )

    create_account(
        "quota-account-005",
        "Enforcement Company",
    )

    create_project(
        "quota-project-005",
        "quota-account-005",
        "Production",
    )

    create_project(
        "quota-project-006",
        "quota-account-005",
        "Development",
    )

    create_api_key(
        "quota-key-005",
        "quota-project-005",
        "enforcement-production-key",
    )

    create_api_key(
        "quota-key-006",
        "quota-project-006",
        "enforcement-development-key",
    )

    for _ in range(24):
        record_usage("enforcement-production-key")

    assert account_quota_available(
        "quota-account-005",
        "free",
    ) is True

    record_usage("enforcement-development-key")

    assert get_account_usage("quota-account-005") == 25

    assert account_quota_available(
        "quota-account-005",
        "free",
    ) is False