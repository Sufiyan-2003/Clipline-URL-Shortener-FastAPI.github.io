from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 3600
    rate_limit_per_minute: int = 30
    short_code_length: int = 7
    base_url: str = "http://127.0.0.1:8000"
    data_file: Path = ROOT / "data" / "urls.json"
settings = Settings()
settings.data_file.parent.mkdir(parents=True, exist_ok=True)
if not settings.data_file.exists(): settings.data_file.write_text("[]", encoding="utf-8")
