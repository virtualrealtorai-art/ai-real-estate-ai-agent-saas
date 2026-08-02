import re
import threading
import time
from collections import defaultdict, deque
from functools import wraps

from fastapi import HTTPException, Request, status


class LocalRateLimiter:
    def __init__(self) -> None:
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    @staticmethod
    def _parse(rule: str) -> tuple[int, int]:
        match = re.fullmatch(r"\s*(\d+)\s*/\s*(second|minute|hour)s?\s*", rule, re.IGNORECASE)
        if not match:
            raise ValueError(f"Unsupported rate-limit rule: {rule}")
        limit = int(match.group(1))
        window = {"second": 1, "minute": 60, "hour": 3600}[match.group(2).lower()]
        return limit, window

    def limit(self, rule: str):
        maximum, window = self._parse(rule)

        def decorator(function):
            @wraps(function)
            async def wrapped(*args, **kwargs):
                request = kwargs.get("request")
                if request is None:
                    request = next((item for item in args if isinstance(item, Request)), None)
                if request is not None:
                    client = request.client.host if request.client else "unknown"
                    key = f"{client}:{request.url.path}:{function.__name__}"
                    now = time.monotonic()
                    with self._lock:
                        bucket = self._requests[key]
                        while bucket and bucket[0] <= now - window:
                            bucket.popleft()
                        if len(bucket) >= maximum:
                            raise HTTPException(
                                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                                detail="Too many requests. Please try again shortly.",
                            )
                        bucket.append(now)
                return await function(*args, **kwargs)

            return wrapped

        return decorator


limiter = LocalRateLimiter()
