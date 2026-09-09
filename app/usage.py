from collections import defaultdict


_usage = defaultdict(int)

DEFAULT_QUOTA = 100


def record_usage(api_key: str) -> int:
    _usage[api_key] += 1
    return _usage[api_key]


def get_usage(api_key: str) -> int:
    return _usage[api_key]


def get_quota(api_key: str) -> int:
    return DEFAULT_QUOTA


def quota_available(api_key: str) -> bool:
    return get_usage(api_key) < get_quota(api_key)