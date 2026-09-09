from app.accounts import (
    create_account,
    get_account,
    create_project,
    get_project,
    create_api_key,
    get_api_key,
)


def test_create_and_get_account():
    account = create_account(
        "account-001",
        "Test Company",
    )

    assert account["account_id"] == "account-001"
    assert account["name"] == "Test Company"

    stored_account = get_account("account-001")

    assert stored_account == account


def test_create_project_under_account():
    account = create_account(
        "account-002",
        "Project Company",
    )

    project = create_project(
        "project-001",
        "account-002",
        "Production",
    )

    assert project["project_id"] == "project-001"
    assert project["account_id"] == account["account_id"]
    assert project["name"] == "Production"

    stored_project = get_project("project-001")

    assert stored_project == project


def test_create_api_key_under_project():
    create_account(
        "account-003",
        "API Company",
    )

    create_project(
        "project-002",
        "account-003",
        "Production",
    )

    api_key = create_api_key(
        "key-001",
        "project-002",
        "test-api-key-001",
    )

    assert api_key["key_id"] == "key-001"
    assert api_key["project_id"] == "project-002"
    assert api_key["api_key"] == "test-api-key-001"

    stored_key = get_api_key("key-001")

    assert stored_key == api_key

def test_account_can_have_multiple_projects_and_api_keys():
    create_account(
        "account-004",
        "Multi Project Company",
    )

    project_1 = create_project(
        "project-003",
        "account-004",
        "Production",
    )

    project_2 = create_project(
        "project-004",
        "account-004",
        "Development",
    )

    key_1 = create_api_key(
        "key-002",
        "project-003",
        "production-key",
    )

    key_2 = create_api_key(
        "key-003",
        "project-003",
        "production-backup-key",
    )

    key_3 = create_api_key(
        "key-004",
        "project-004",
        "development-key",
    )

    assert project_1["account_id"] == "account-004"
    assert project_2["account_id"] == "account-004"

    assert key_1["project_id"] == "project-003"
    assert key_2["project_id"] == "project-003"
    assert key_3["project_id"] == "project-004"

def test_multiple_api_keys_share_same_account():
    from app.usage import get_usage, record_usage

    create_account(
        "account-005",
        "Shared Quota Company",
    )

    create_project(
        "project-005",
        "account-005",
        "Production",
    )

    create_project(
        "project-006",
        "account-005",
        "Development",
    )

    create_api_key(
        "key-005",
        "project-005",
        "shared-production-key",
    )

    create_api_key(
        "key-006",
        "project-006",
        "shared-development-key",
    )

    record_usage("shared-production-key")
    record_usage("shared-production-key")
    record_usage("shared-development-key")

    assert get_usage("shared-production-key") == 2
    assert get_usage("shared-development-key") == 1

def test_multiple_api_keys_consume_one_account_quota():
    from app.usage import get_quota, quota_available, record_usage

    create_account(
        "account-006",
        "Quota Company",
    )

    create_project(
        "project-007",
        "account-006",
        "Production",
    )

    create_project(
        "project-008",
        "account-006",
        "Development",
    )

    create_api_key(
        "key-007",
        "project-007",
        "production-key-006",
    )

    create_api_key(
        "key-008",
        "project-008",
        "development-key-006",
    )

    # Both keys belong to the same account.
    # Usage must ultimately be counted at account level.
    record_usage("production-key-006")
    record_usage("production-key-006")
    record_usage("development-key-006")

    assert get_quota("production-key-006") == get_quota(
        "development-key-006"
    )

    assert quota_available("production-key-006") is True
    assert quota_available("development-key-006") is True

def test_account_usage_is_shared_across_api_keys():
    from app.usage import get_account_usage

    create_account(
        "account-007",
        "Shared Account Usage",
    )

    create_project(
        "project-009",
        "account-007",
        "Production",
    )

    create_project(
        "project-010",
        "account-007",
        "Development",
    )

    create_api_key(
        "key-009",
        "project-009",
        "production-shared-key",
    )

    create_api_key(
        "key-010",
        "project-010",
        "development-shared-key",
    )

    from app.usage import record_usage

    record_usage("production-shared-key")
    record_usage("production-shared-key")
    record_usage("development-shared-key")

    assert get_account_usage("account-007") == 3