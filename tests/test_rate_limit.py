from app.rate_limit import (
    rate_limit_available,
    record_rate_limit_request,
)


def test_rate_limit_allows_requests_under_limit():
    key = "rate-test-key-001"

    for _ in range(5):
        assert rate_limit_available(key, limit=5) is True
        record_rate_limit_request(key)

    assert rate_limit_available(key, limit=5) is False


def test_different_api_keys_have_separate_rate_limits():
    key_a = "rate-test-key-002"
    key_b = "rate-test-key-003"

    for _ in range(5):
        assert rate_limit_available(key_a, limit=5) is True
        record_rate_limit_request(key_a)

    assert rate_limit_available(key_a, limit=5) is False

    assert rate_limit_available(key_b, limit=5) is True


def test_rate_limit_request_count_is_tracked():
    key = "rate-test-key-004"

    assert rate_limit_available(key, limit=3) is True

    record_rate_limit_request(key)
    record_rate_limit_request(key)

    assert rate_limit_available(key, limit=3) is True

    record_rate_limit_request(key)

    assert rate_limit_available(key, limit=3) is False