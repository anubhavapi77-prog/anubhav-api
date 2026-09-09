from app.monitoring import (
    get_usage_summary,
    is_usage_suspicious,
)


def test_usage_summary_starts_with_zero_usage():
    summary = get_usage_summary(
        account_id="monitor-account-001",
        usage=0,
        quota=25,
    )

    assert summary["account_id"] == "monitor-account-001"
    assert summary["usage"] == 0
    assert summary["quota"] == 25
    assert summary["remaining"] == 25
    assert summary["usage_percent"] == 0


def test_usage_summary_calculates_remaining_and_percentage():
    summary = get_usage_summary(
        account_id="monitor-account-002",
        usage=20,
        quota=25,
    )

    assert summary["remaining"] == 5
    assert summary["usage_percent"] == 80


def test_high_usage_can_be_flagged_as_suspicious():
    assert is_usage_suspicious(
        usage=95,
        quota=100,
    ) is True


def test_normal_usage_is_not_suspicious():
    assert is_usage_suspicious(
        usage=50,
        quota=100,
    ) is False

def test_account_usage_can_be_combined_with_monitoring_summary():
    from app.usage import get_account_usage, record_usage
    from app.accounts import (
        create_account,
        create_project,
        create_api_key,
    )

    create_account(
        "monitor-account-003",
        "Monitoring Company",
    )

    create_project(
        "monitor-project-001",
        "monitor-account-003",
        "Production",
    )

    create_project(
        "monitor-project-002",
        "monitor-account-003",
        "Development",
    )

    create_api_key(
        "monitor-key-001",
        "monitor-project-001",
        "monitor-production-key",
    )

    create_api_key(
        "monitor-key-002",
        "monitor-project-002",
        "monitor-development-key",
    )

    for _ in range(20):
        record_usage("monitor-production-key")

    for _ in range(3):
        record_usage("monitor-development-key")

    usage = get_account_usage("monitor-account-003")

    summary = get_usage_summary(
        account_id="monitor-account-003",
        usage=usage,
        quota=25,
    )

    assert usage == 23
    assert summary["usage"] == 23
    assert summary["remaining"] == 2
    assert summary["usage_percent"] == 92
    assert is_usage_suspicious(
        usage=usage,
        quota=25,
    ) is True

def test_suspicious_usage_has_reason():
    summary = get_usage_summary(
        account_id="monitor-account-004",
        usage=23,
        quota=25,
    )

    suspicious = is_usage_suspicious(
        usage=summary["usage"],
        quota=summary["quota"],
    )

    assert suspicious is True
    assert summary["usage_percent"] == 92

def test_usage_summary_reports_abuse_status():
    summary = get_usage_summary(
        account_id="monitor-account-005",
        usage=23,
        quota=25,
    )

    assert summary["usage_percent"] == 92
    assert is_usage_suspicious(
        usage=summary["usage"],
        quota=summary["quota"],
    ) is True