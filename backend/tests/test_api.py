from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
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
