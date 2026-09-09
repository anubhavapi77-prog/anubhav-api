from collections import defaultdict
from time import time


_requests = defaultdict(list)


def _cleanup_old_requests(key: str, window_seconds: int) -> None:
    cutoff = time() - window_seconds

    _requests[key] = [
        timestamp
        for timestamp in _requests[key]
        if timestamp > cutoff
    ]


def rate_limit_available(
    key: str,
    limit: int,
    window_seconds: int = 60,
) -> bool:
    _cleanup_old_requests(key, window_seconds)

    return len(_requests[key]) < limit


def record_rate_limit_request(
    key: str,
    window_seconds: int = 60,
) -> int:
    _cleanup_old_requests(key, window_seconds)

    _requests[key].append(time())

    return len(_requests[key])