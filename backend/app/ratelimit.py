"""Tiny in-memory rate limiter (per client IP). Enough for a demo; use Redis for real production."""
import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request

_hits: dict[str, deque] = defaultdict(deque)


def limiter(name: str, max_calls: int, per_seconds: int = 60):
    """Use as a FastAPI dependency: Depends(limiter('ask', 20))."""
    def check(request: Request):
        key = f"{name}:{request.client.host if request.client else 'unknown'}"
        now, q = time.time(), _hits[key]
        while q and now - q[0] > per_seconds: q.popleft()
        if len(q) >= max_calls:
            raise HTTPException(429, "Too many requests. Please wait a minute and try again.")
        q.append(now)
    return check


def reset(): _hits.clear()
