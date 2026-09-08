from collections import defaultdict


_usage = defaultdict(int)


def record_usage(api_key: str) -> int:
    _usage[api_key] += 1
    return _usage[api_key]


def get_usage(api_key: str) -> int:
    return _usage[api_key]