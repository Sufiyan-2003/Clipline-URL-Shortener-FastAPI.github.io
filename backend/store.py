import json
from threading import Lock
from .config import settings

class URLStore:
    def __init__(self): self.lock = Lock()
    def all(self):
        with self.lock: return json.loads(settings.data_file.read_text(encoding="utf-8"))
    def get(self, code): return next((r for r in self.all() if r["short_code"] == code), None)
    def upsert(self, record):
        with self.lock:
            data = json.loads(settings.data_file.read_text(encoding="utf-8")); data = [x for x in data if x["short_code"] != record["short_code"]] + [record]
            settings.data_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    def delete(self, code):
        with self.lock:
            data = json.loads(settings.data_file.read_text(encoding="utf-8")); kept = [x for x in data if x["short_code"] != code]
            settings.data_file.write_text(json.dumps(kept, indent=2), encoding="utf-8"); return len(kept) != len(data)
store = URLStore()
