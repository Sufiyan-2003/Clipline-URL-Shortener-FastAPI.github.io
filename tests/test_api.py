import json
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from backend.config import settings

settings.data_file.write_text('[]')
from backend.main import app
client = TestClient(app)
def reset(): settings.data_file.write_text('[]')
def test_create_url():
    reset(); r=client.post('/api/urls',json={'original_url':'https://example.com','custom_alias':'example'}); assert r.status_code==201 and r.json()['short_code']=='example'
def test_duplicate_alias():
    reset(); client.post('/api/urls',json={'original_url':'https://example.com','custom_alias':'same'}); assert client.post('/api/urls',json={'original_url':'https://x.com','custom_alias':'same'}).status_code==409
def test_invalid_url(): reset(); assert client.post('/api/urls',json={'original_url':'javascript:alert(1)'}).status_code==422
def test_redirect_and_analytics():
    reset(); client.post('/api/urls',json={'original_url':'https://example.com','custom_alias':'go'}); r=client.get('/go',follow_redirects=False); assert r.status_code==307; assert client.get('/api/urls/go/analytics').json()['total_clicks']==1
def test_expired_url():
    reset(); future=(datetime.now(timezone.utc)+timedelta(seconds=1)).isoformat(); client.post('/api/urls',json={'original_url':'https://example.com','custom_alias':'old','expires_at':future}); import time; time.sleep(1.1); assert client.get('/old',follow_redirects=False).status_code==410
def test_deletion():
    reset(); client.post('/api/urls',json={'original_url':'https://example.com','custom_alias':'bye'}); assert client.delete('/api/urls/bye').status_code==204; assert client.get('/api/urls/bye').status_code==404
def test_rate_limit(monkeypatch):
    from backend.rate_limit import limiter
    reset(); limiter.hits.clear(); monkeypatch.setattr('backend.rate_limit.settings.rate_limit_per_minute', 1); assert client.post('/api/urls',json={'original_url':'https://example.com'}).status_code==201; assert client.post('/api/urls',json={'original_url':'https://example.org'}).status_code==429
