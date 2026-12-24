from __future__ import annotations

import base64
import hashlib
import os
import secrets
import time

from dotenv import load_dotenv
from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from itsdangerous import BadSignature, URLSafeSerializer
from pydantic import BaseModel, field_validator

load_dotenv()

SPOTIFY_AUTHORIZE = "https://accounts.spotify.com/authorize"
SPOTIFY_TOKEN = "https://accounts.spotify.com/api/token"
SPOTIFY_API = "https://api.spotify.com/v1"
SCOPES = "user-read-private user-read-email playlist-read-private playlist-read-collaborative"

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:3000/api/auth/callback")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://127.0.0.1:3000").rstrip("/")
COOKIE_SECRET = os.getenv("COOKIE_SECRET", "local-dev-change-this-secret-before-deploying")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
COOKIE_NAME = "spotify_session"
serializer = URLSafeSerializer(COOKIE_SECRET, salt="spotify-web-session")

app = FastAPI(title="Spotify Profile Assistant API", version="2026.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

# A small in-memory store keeps OAuth tokens server-side; use Redis for multi-instance production.
sessions: dict[str, dict[str, Any]] = {}
pending_auth: dict[str, dict[str, str | float]] = {}


class ProfileInput(BaseModel):
    profile_url: str

    @field_validator("profile_url")
    @classmethod
    def validate_spotify_profile(cls, value: str) -> str:
        value = value.strip()
        if not value or len(value) > 500:
            raise ValueError("Enter a valid Spotify profile URL.")
        if value.startswith("spotify:user:"):
            user_id = value.removeprefix("spotify:user:").split(":", 1)[0]
        else:
            from urllib.parse import urlparse
            parsed = urlparse(value if "://" in value else f"https://{value}")
            if parsed.hostname not in {"open.spotify.com", "spotify.com", "www.spotify.com"}:
                raise ValueError("Only Spotify profile links are accepted.")
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) < 2 or parts[0].lower() != "user":
                raise ValueError("Use a Spotify user profile URL (/user/ID).")
            user_id = parts[1]
        if not user_id or len(user_id) > 128 or any(ch.isspace() for ch in user_id):
            raise ValueError("Invalid Spotify user ID.")
        return f"https://open.spotify.com/user/{user_id}"


def _session_id(request: Request) -> str | None:
    raw = request.cookies.get(COOKIE_NAME)
    if not raw:
        return None
    try:
        return serializer.loads(raw)
    except BadSignature:
        return None


def _get_session(request: Request) -> tuple[str, dict[str, Any]]:
    sid = _session_id(request)
    data = sessions.get(sid or "")
    if not data:
        raise HTTPException(status_code=401, detail="Connect your Spotify account first.")
    if data.get("expires_at", 0) <= time.time() + 30 and data.get("refresh_token"):
        _refresh_token(data)
    return sid, data


def _refresh_token(data: dict[str, Any]) -> None:
    if not CLIENT_ID or not data.get("refresh_token"):
        raise HTTPException(status_code=401, detail="Spotify session expired. Please reconnect.")
    try:
        result = httpx.post(
            SPOTIFY_TOKEN,
            data={"grant_type": "refresh_token", "refresh_token": data["refresh_token"], "client_id": CLIENT_ID},
            timeout=15,
        )
        result.raise_for_status()
        token = result.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(status_code=502, detail="Spotify token refresh failed. Please reconnect.")
    data["access_token"] = token["access_token"]
    data["expires_at"] = time.time() + int(token.get("expires_in", 3600))
    if token.get("refresh_token"):
        data["refresh_token"] = token["refresh_token"]


async def _spotify_get(path: str, token: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                f"{SPOTIFY_API}/{path.lstrip('/')}",
                headers={"Authorization": f"Bearer {token}"},
                params=params,
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 401:
            raise HTTPException(status_code=401, detail="Spotify authorization expired. Reconnect your account.")
        if exc.response.status_code == 403:
            raise HTTPException(status_code=403, detail="Spotify did not grant the required permission.")
        if exc.response.status_code == 429:
            raise HTTPException(status_code=429, detail="Spotify rate limit reached. Try again shortly.")
        raise HTTPException(status_code=502, detail="Spotify API request failed.")
    except (httpx.HTTPError, ValueError):
        raise HTTPException(status_code=502, detail="Could not reach Spotify. Try again shortly.")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "spotify-profile-assistant-api"}


@app.get("/api/auth/status")
async def auth_status(request: Request) -> dict[str, Any]:
    sid = _session_id(request)
    session = sessions.get(sid or "")
    return {"connected": bool(session), "profile": session.get("profile") if session else None}


@app.get("/api/auth/login")
async def auth_login() -> RedirectResponse:
    if not CLIENT_ID:
        raise HTTPException(status_code=503, detail="SPOTIFY_CLIENT_ID is not configured on the backend.")
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)[:96]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    pending_auth[state] = {"verifier": verifier, "created": time.time()}
    for key, value in list(pending_auth.items()):
        if time.time() - float(value["created"]) > 600:
            pending_auth.pop(key, None)
    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
    }
    response = RedirectResponse(f"{SPOTIFY_AUTHORIZE}?{urlencode(params)}", status_code=302)
    response.set_cookie(
        "spotify_oauth_state", state, httponly=True, secure=COOKIE_SECURE,
        samesite="lax", max_age=600, path="/api/auth/callback",
    )
    return response


@app.get("/api/auth/callback")
async def auth_callback(request: Request, code: str | None = None, state: str | None = None, error: str | None = None) -> RedirectResponse:
    if error:
        result = RedirectResponse(f"{FRONTEND_URL}/?auth_error=denied", status_code=303)
        result.delete_cookie("spotify_oauth_state", path="/api/auth/callback")
        return result
    state_cookie = request.cookies.get("spotify_oauth_state")
    pending = pending_auth.pop(state or "", None)
    if not code or not state or state_cookie != state or not pending or time.time() - float(pending["created"]) > 600:
        result = RedirectResponse(f"{FRONTEND_URL}/?auth_error=invalid_state", status_code=303)
        result.delete_cookie("spotify_oauth_state", path="/api/auth/callback")
        return result
    try:
        response = httpx.post(
            SPOTIFY_TOKEN,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
                "client_id": CLIENT_ID,
                "code_verifier": pending["verifier"],
            },
            timeout=20,
        )
        response.raise_for_status()
        token = response.json()
        me = httpx.get(
            f"{SPOTIFY_API}/me",
            headers={"Authorization": f"Bearer {token['access_token']}"},
            timeout=20,
        )
        me.raise_for_status()
        profile = me.json()
    except (httpx.HTTPError, ValueError, KeyError):
        result = RedirectResponse(f"{FRONTEND_URL}/?auth_error=spotify", status_code=303)
        result.delete_cookie("spotify_oauth_state", path="/api/auth/callback")
        return result

    sid = secrets.token_urlsafe(32)
    sessions[sid] = {
        "access_token": token["access_token"],
        "refresh_token": token.get("refresh_token"),
        "expires_at": time.time() + int(token.get("expires_in", 3600)),
        "profile": profile,
    }
    result = RedirectResponse(f"{FRONTEND_URL}/?connected=1", status_code=303)
    result.set_cookie(
        COOKIE_NAME, serializer.dumps(sid), httponly=True, secure=COOKIE_SECURE,
        samesite="lax", max_age=60 * 60 * 24 * 14, path="/",
    )
    result.delete_cookie("spotify_oauth_state", path="/api/auth/callback")
    return result


@app.post("/api/auth/logout")
async def auth_logout(request: Request) -> Response:
    sid = _session_id(request)
    if sid:
        sessions.pop(sid, None)
    response = Response(status_code=204)
    response.delete_cookie(COOKIE_NAME, path="/")
    return response


@app.get("/api/me")
async def get_me(request: Request) -> dict[str, Any]:
    _, session = _get_session(request)
    profile = await _spotify_get("me", session["access_token"])
    session["profile"] = profile
    return profile


@app.get("/api/playlists")
async def get_playlists(request: Request, limit: int = 20, offset: int = 0) -> dict[str, Any]:
    _, session = _get_session(request)
    if not 1 <= limit <= 50 or offset < 0 or offset > 10000:
        raise HTTPException(status_code=422, detail="Invalid playlist pagination.")
    data = await _spotify_get("me/playlists", session["access_token"], {"limit": limit, "offset": offset})
    return {
        "items": data.get("items", []),
        "total": data.get("total", 0),
        "limit": data.get("limit", limit),
        "offset": data.get("offset", offset),
        "next": data.get("next"),
    }


@app.post("/api/profile/validate")
async def validate_profile(payload: ProfileInput) -> dict[str, str]:
    return {"url": payload.profile_url}
