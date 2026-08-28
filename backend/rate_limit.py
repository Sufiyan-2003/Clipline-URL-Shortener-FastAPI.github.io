from collections import defaultdict, deque
from time import monotonic
from fastapi import HTTPException, Request
from .config import settings

class RateLimiter:
    def __init__(self): self.hits = defaultdict(deque)
    async def __call__(self, request: Request):
        key = request.client.host if request.client else "unknown"; now = monotonic(); window = self.hits[key]
        while window and window[0] <= now - 60: window.popleft()
        if len(window) >= settings.rate_limit_per_minute: raise HTTPException(429, "Rate limit exceeded. Try again shortly.")
        window.append(now)
limiter = RateLimiter()
