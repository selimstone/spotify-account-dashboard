from fastapi.testclient import TestClient
from main import app, _seal, _unseal

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_spotify_mounted_api_prefix():
    response = client.get("/spotify/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_auth_status_without_cookie():
    response = client.get("/api/auth/status")
    assert response.status_code == 200
    assert response.json() == {"connected": False, "profile": None}


def test_profile_validation_accepts_spotify_user_link():
    response = client.post("/api/profile/validate", json={"profile_url": "https://open.spotify.com/user/example123"})
    assert response.status_code == 200
    assert response.json()["url"] == "https://open.spotify.com/user/example123"


def test_profile_validation_rejects_other_hosts():
    response = client.post("/api/profile/validate", json={"profile_url": "https://example.com/user/abc"})
    assert response.status_code == 422


def test_encrypted_cookie_round_trip(monkeypatch):
    monkeypatch.setattr("main.COOKIE_SECRET", "test-secret-that-is-at-least-32-characters-long")
    payload = {"state": "random-state", "verifier": "pkce-verifier"}
    encoded = _seal(payload)
    assert payload["state"] not in encoded
    assert _unseal(encoded) == payload


def test_invalid_encrypted_cookie_is_rejected(monkeypatch):
    monkeypatch.setattr("main.COOKIE_SECRET", "test-secret-that-is-at-least-32-characters-long")
    assert _unseal("not-a-valid-token") is None
