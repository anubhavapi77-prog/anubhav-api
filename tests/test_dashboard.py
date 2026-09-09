from app.dashboard import get_dashboard_summary
from app.accounts import create_account, create_project, create_api_key
from app.clients import create_client, grant_activation_bonus
from app.usage import record_usage, get_account_usage, get_account_quota


def test_dashboard_summary_shows_account_and_plan():
    summary = get_dashboard_summary(
        account_id="dashboard-account-001",
        plan="basic",
        price=999,
        quota=525,
        used=100,
    )

    assert summary["account_id"] == "dashboard-account-001"
    assert summary["plan"] == "basic"
    assert summary["price"] == 999
    assert summary["quota"] == 525
    assert summary["used"] == 100
    assert summary["remaining"] == 425
    assert summary["usage_percent"] == 100 / 525 * 100


def test_dashboard_summary_handles_zero_usage():
    summary = get_dashboard_summary(
        account_id="dashboard-account-002",
        plan="free",
        price=0,
        quota=25,
        used=0,
    )

    assert summary["used"] == 0
    assert summary["remaining"] == 25
    assert summary["usage_percent"] == 0


def test_dashboard_summary_does_not_allow_negative_remaining():
    summary = get_dashboard_summary(
        account_id="dashboard-account-003",
        plan="basic",
        price=999,
        quota=525,
        used=600,
    )

    assert summary["remaining"] == 0

def test_dashboard_summary_integrates_account_plan_and_usage():
    account_id = "dashboard-integration-account-001"
    project_id = "dashboard-integration-project-001"
    key_id = "dashboard-integration-key-001"
    api_key = "dashboard-integration-api-key-001"
    client_id = "dashboard-integration-client-001"

    create_account(account_id, "Dashboard Integration Account")
    create_project(project_id, account_id, "Dashboard Integration Project")
    create_api_key(key_id, project_id, api_key)
    create_client(client_id, api_key, "basic")

    assert grant_activation_bonus(client_id) is True

    for _ in range(100):
        record_usage(api_key)

    used = get_account_usage(account_id)
    quota = get_account_quota(account_id)

    summary = get_dashboard_summary(
        account_id=account_id,
        plan="basic",
        price=999,
        quota=quota,
        used=used,
    )

    assert summary["account_id"] == account_id
    assert summary["plan"] == "basic"
    assert summary["price"] == 999
    assert summary["quota"] == 525
    assert summary["used"] == 100
    assert summary["remaining"] == 425
    assert summary["usage_percent"] == 100 / 525 * 100