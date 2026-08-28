import json, logging
from time import time
from .config import settings

log = logging.getLogger(__name__)
class URLCache:
    def __init__(self): self.client = None; self.memory = {}
    def _redis(self):
        if self.client is None:
            try:
                import redis
                client = redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=.2)
                client.ping(); self.client = client
            except Exception: self.client = False; log.info("Redis unavailable; using local cache")
        return self.client
    def get(self, code):
        client = self._redis()
        if client:
            value = client.get(f"url:{code}"); return json.loads(value) if value else None
        value = self.memory.get(code)
        return value[0] if value and value[1] > time() else None
    def set(self, code, record):
        client = self._redis()
        if client: client.setex(f"url:{code}", settings.cache_ttl_seconds, json.dumps(record))
        else: self.memory[code] = (record, time() + settings.cache_ttl_seconds)
    def invalidate(self, code):
        client = self._redis()
        if client: client.delete(f"url:{code}")
        self.memory.pop(code, None)
cache = URLCache()
