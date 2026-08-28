# Clipline URL Shortener

A learning-oriented URL shortener built with FastAPI, vanilla HTML/CSS/JavaScript, JSON persistence, cache-backed redirects, click analytics, expiry dates, aliases, QR codes, and rate limiting.

## Setup

```powershell
cd C:\Users\sahea\Documents\Codex\2026-08-28\files-pasted-by-the-user-build\outputs\url-shortener
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000`; OpenAPI/Swagger documentation is at `http://127.0.0.1:8000/docs`.

### Redis

Run a local Redis server (for example `docker run --rm -p 6379:6379 redis:7-alpine`) and leave `REDIS_URL` set. On a redirect the backend checks `url:<short_code>` in Redis first, falls back to `data/urls.json` on a miss, then stores the record with a TTL. Redis avoids repeated file reads and reduces latency for popular links. If Redis is unavailable, the project deliberately falls back to process-local memory so it remains runnable; that fallback is not shared across processes and is not appropriate for deployment.

## Project structure

```
backend/       FastAPI routes, Pydantic schemas, rate limiting, cache and JSON store
frontend/      Framework-free dashboard
data/urls.json Source-of-truth records
tests/         API test suite
```

## API examples

```bash
curl -X POST http://127.0.0.1:8000/api/urls -H "Content-Type: application/json" -d '{"original_url":"https://example.com","custom_alias":"example"}'
curl http://127.0.0.1:8000/api/urls
curl -I http://127.0.0.1:8000/example
curl http://127.0.0.1:8000/api/urls/example/analytics
curl -o example.png http://127.0.0.1:8000/api/urls/example/qr
curl -X DELETE http://127.0.0.1:8000/api/urls/example
```

For Postman, create a collection with base variable `baseUrl = http://127.0.0.1:8000`; add `POST {{baseUrl}}/api/urls` with raw JSON body, then GET `{{baseUrl}}/api/urls/{{short_code}}/analytics`. The interactive OpenAPI docs can also generate requests directly.

## Learning guide

- **FastAPI routing:** decorators map HTTP methods and paths to focused functions. The redirect is deliberately separate from `/api` resources.
- **Pydantic models:** `CreateURL` validates shape, hostname and safe HTTP/HTTPS schemes before application code runs. `URLRecord` makes response contracts explicit.
- **Dependency injection:** `Depends(limiter)` adds the same rate-limit concern to mutating endpoints without duplicating it in handlers.
- **Middleware:** CORS middleware applies response policy across routes. Add trusted-origin configuration before deploying rather than using `*`.
- **Async vs sync:** routes are `async` because FastAPI can efficiently await I/O. JSON file writes are synchronous and lock-protected here; switch to a real database/background queue under concurrent production traffic.
- **Status codes:** `201` created, `204` deletion success, `307` preserves redirect method, `409` alias conflict, `410` expired, `422` invalid request, and `429` rate limited.
- **Caching/Redis:** cache first protects disk from high-read redirects. Cache invalidation occurs on delete and expiry. Redis should be used when multiple app workers/servers need one shared cache.
- **JSON persistence limits:** excellent for transparent learning and tiny data sets, but whole-file locking, no indexes, crash safety, and multi-server writes make it unsuitable for a serious production workload.

## Tests

```powershell
pytest
```

They cover creation, duplicate aliases, invalid URLs, redirects, expiry, deletion, analytics and rate limiting.

## Interview questions

1. Why is JSON a poor persistence choice under concurrent write load?
2. Why cache redirects but not rely on the cache as the database?
3. How would you make rate limiting distributed across multiple servers?
4. What is the difference between 301, 302, 307 and 308 redirects?
5. How would you protect this service from phishing and link abuse?
6. How would you improve click analytics while respecting privacy regulations?
7. How would you perform cache invalidation when a destination changes?
