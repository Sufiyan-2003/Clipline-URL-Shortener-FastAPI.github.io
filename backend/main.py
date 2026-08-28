import io, secrets, string, uuid
from datetime import datetime, timezone
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from .cache import cache
from .config import ROOT, settings
from .models import CreateURL, URLRecord
from .rate_limit import limiter
from .store import store

app = FastAPI(title="URL Shortener API", version="1.0.0", description="JSON-persisted URL shortening with cache-backed redirects.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
ALPHABET = string.ascii_letters + string.digits
def now(): return datetime.now(timezone.utc)
def code(): return ''.join(secrets.choice(ALPHABET) for _ in range(settings.short_code_length))
def public(record): return URLRecord(**record).model_dump(mode="json", exclude={"clicks"})
def require(code):
    record = store.get(code)
    if not record: raise HTTPException(404, "Short URL not found")
    return record
def expired(record):
    return bool(record.get("expires_at") and datetime.fromisoformat(record["expires_at"]) <= now())

@app.post("/api/urls", response_model=URLRecord, status_code=201, dependencies=[Depends(limiter)])
async def create_url(body: CreateURL):
    short_code = body.custom_alias or code()
    while not body.custom_alias and store.get(short_code): short_code = code()
    if store.get(short_code): raise HTTPException(409, "That custom alias is already in use")
    record = URLRecord(id=str(uuid.uuid4()), short_code=short_code, original_url=str(body.original_url), created_at=now(), expires_at=body.expires_at, custom_alias=body.custom_alias).model_dump(mode="json")
    record["clicks"] = []; store.upsert(record); cache.set(short_code, record)
    return public(record)
@app.get("/api/urls", response_model=list[URLRecord])
async def list_urls(): return [public(x) for x in store.all()]
@app.get("/api/urls/{short_code}", response_model=URLRecord)
async def get_url(short_code: str): return public(require(short_code))
@app.delete("/api/urls/{short_code}", status_code=204, dependencies=[Depends(limiter)])
async def delete_url(short_code: str):
    if not store.delete(short_code): raise HTTPException(404, "Short URL not found")
    cache.invalidate(short_code); return Response(status_code=204)
@app.get("/api/urls/{short_code}/analytics")
async def analytics(short_code: str):
    record = require(short_code)
    return {"short_code": short_code, "total_clicks": record["click_count"], "last_clicked_at": record.get("last_clicked_at"), "recent_clicks": record.get("clicks", [])[-20:]}
@app.get("/api/urls/{short_code}/qr")
async def qr(short_code: str):
    require(short_code)
    import qrcode
    image = qrcode.make(f"{settings.base_url.rstrip('/')}/{short_code}"); stream = io.BytesIO(); image.save(stream, "PNG"); stream.seek(0)
    return StreamingResponse(stream, media_type="image/png", headers={"Cache-Control":"public, max-age=3600"})
@app.get("/health")
async def health(): return {"status":"ok", "cache":"redis" if cache._redis() else "memory"}
@app.get("/{short_code}")
async def redirect(short_code: str, request: Request):
    # Cache is read first. JSON remains the source of truth for click tracking and expiry checks.
    record = cache.get(short_code) or store.get(short_code)
    if not record: raise HTTPException(404, "Short URL not found")
    if expired(record): cache.invalidate(short_code); raise HTTPException(410, "This short URL has expired")
    cache.set(short_code, record)
    timestamp = now().isoformat(); record["click_count"] += 1; record["last_clicked_at"] = timestamp
    record.setdefault("clicks", []).append({"timestamp": timestamp, "referrer": request.headers.get("referer"), "user_agent": request.headers.get("user-agent"), "client_ip": request.client.host if request.client else None})
    record["clicks"] = record["clicks"][-100:]; store.upsert(record); cache.set(short_code, record)
    return RedirectResponse(record["original_url"], status_code=307)
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
