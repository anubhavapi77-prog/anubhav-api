from app.usage import get_quota, quota_available, record_usage


def test_default_quota():
    api_key = "quota-test-key"

    assert get_quota(api_key) == 100
    assert quota_available(api_key) is True


def test_quota_becomes_unavailable_after_limit():
    api_key = "limit-test-key"

    for _ in range(100):
        record_usage(api_key)

    assert get_quota(api_key) == 100
    assert quota_available(api_key) is False