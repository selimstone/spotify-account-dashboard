from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import time
from typing import Any
from urllib.parse import urlencode, urlparse

import httpx
from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, field_validator

load_dotenv()

SPOTIFY_AUTHORIZE = "https://accounts.spotify.com/authorize"
SPOTIFY_TOKEN = "https://accounts.spotify.com/api/token"
SPOTIFY_API = "https://api.spotify.com/v1"
SCOPES = "user-read-private user-read-email playlist-read-private playlist-read-collaborative"

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "").strip()
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:3000/api/auth/callback").strip()
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://127.0.0.1:3000").rstrip("/")
FRONTEND_PATH = os.getenv("FRONTEND_PATH", "/").strip() or "/"
COOKIE_SECRET = os.getenv("COOKIE_SECRET", "")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
COOKIE_NAME = "spotify_session"
OAUTH_COOKIE_NAME = "spotify_oauth"
SESSION_MAX_AGE = 60 * 60 * 24 * 30
OAUTH_MAX_AGE = 600

app = FastAPI(title="Spotify Account Dashboard API", version="2026.3.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def strip_spotify_route_prefix(request: Request, call_next):
    # The portfolio mounts this service under /spotify/api; standalone use stays /api.
    path = request.scope.get("path", "")
    if path.startswith("/spotify/api/"):
        request.scope["path"] = path.removeprefix("/spotify")
        raw_path = request.scope.get("raw_path")
        if raw_path:
            request.scope["raw_path"] = raw_path.removeprefix(b"/spotify")
    return await call_next(request)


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
            parsed = urlparse(value if "://" in value else f"https://{value}")
            if parsed.hostname not in {"open.spotify.com", "spotify.com", "www.spotify.com"}:
                raise ValueError("Only Spotify profile links are accepted.")
            parts = [part for part in parsed.path.split("/") if part]
            if len(parts) < 2 or parts[0].lower() != "user":
                raise ValueError("Use a Spotify user profile URL (/user/ID).")
            user_id = parts[1]
        if not user_id or len(user_id) > 128 or any(char.isspace() for char in user_id):
            raise ValueError("Invalid Spotify user ID.")
        return f"https://open.spotify.com/user/{user_id}"


def _fernet() -> Fernet:
    if not COOKIE_SECRET or len(COOKIE_SECRET) < 32:
        raise HTTPException(
            status_code=503,
            detail="COOKIE_SECRET must be configured with at least 32 characters.",
        )
    key = base64.urlsafe_b64encode(hashlib.sha256(COOKIE_SECRET.encode("utf-8")).digest())
    return Fernet(key)


def _seal(data: dict[str, Any]) -> str:
    return _fernet().encrypt(json.dumps(data, separators=(",", ":")).encode()).decode()


def _unseal(value: str | None, *, max_age: int | None = None) -> dict[str, Any] | None:
    if not value:
        return None
    try:
        raw = _fernet().decrypt(value.encode(), ttl=max_age)
        payload = json.loads(raw)
        return payload if isinstance(payload, dict) else None
    except (InvalidToken, ValueError, TypeError, json.JSONDecodeError):
        return None


def _set_session_cookie(response: Response, session: dict[str, Any]) -> None:
    value = _seal(session)
    if len(value) > 3800:
        raise HTTPException(status_code=500, detail="Spotify session data exceeded the secure cookie limit.")
    response.set_cookie(
        COOKIE_NAME,
        value,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=SESSION_MAX_AGE,
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", secure=COOKIE_SECURE, httponly=True, samesite="lax")


def _redirect_to_frontend(**query: str) -> RedirectResponse:
    destination = f"{FRONTEND_URL}{FRONTEND_PATH}"
    if query:
        destination += "?" + urlencode(query)
    return RedirectResponse(destination, status_code=303)


def _read_session(request: Request) -> dict[str, Any]:
    session = _unseal(request.cookies.get(COOKIE_NAME))
    if not session or not session.get("access_token"):
        raise HTTPException(status_code=401, detail="Connect your Spotify account first.")
    return session


async def _refresh_token(session: dict[str, Any], response: Response) -> None:
    refresh_token = session.get("refresh_token")
    if not CLIENT_ID or not refresh_token:
        raise HTTPException(status_code=401, detail="Spotify session expired. Please reconnect.")
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            result = await client.post(
                SPOTIFY_TOKEN,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": CLIENT_ID,
                },
            )
            result.raise_for_status()
            token = result.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(status_code=401, detail="Spotify session could not be refreshed. Please reconnect.")
    session["access_token"] = token["access_token"]
    session["expires_at"] = time.time() + int(token.get("expires_in", 3600))
    if token.get("refresh_token"):
        session["refresh_token"] = token["refresh_token"]
    _set_session_cookie(response, session)


async def _spotify_get(
    path: str,
    session: dict[str, Any],
    response: Response,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if float(session.get("expires_at", 0)) <= time.time() + 60:
        await _refresh_token(session, response)

    async with httpx.AsyncClient(timeout=20) as client:
        for attempt in range(2):
            try:
                result = await client.get(
                    f"{SPOTIFY_API}/{path.lstrip('/')}",
                    headers={"Authorization": f"Bearer {session['access_token']}"},
                    params=params,
                )
                if result.status_code == 401 and attempt == 0:
                    await _refresh_token(session, response)
                    continue
                result.raise_for_status()
                return result.json()
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                if status == 401:
                    raise HTTPException(status_code=401, detail="Spotify authorization expired. Reconnect your account.")
                if status == 403:
                    raise HTTPException(status_code=403, detail="Spotify did not grant the required permission.")
                if status == 429:
                    retry_after = exc.response.headers.get("Retry-After")
                    raise HTTPException(
                        status_code=429,
                        detail=f"Spotify rate limit reached. Try again shortly{f' (Retry-After: {retry_after}s)' if retry_after else ''}.",
                    )
                raise HTTPException(status_code=502, detail="Spotify API request failed.")
            except (httpx.HTTPError, ValueError):
                raise HTTPException(status_code=502, detail="Could not reach Spotify. Try again shortly.")
    raise HTTPException(status_code=502, detail="Spotify API request failed.")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "spotify-account-dashboard-api"}


@app.get("/api/auth/status")
async def auth_status(request: Request, response: Response) -> dict[str, Any]:
    session = _unseal(request.cookies.get(COOKIE_NAME))
    if not session or not session.get("access_token"):
        return {"connected": False, "profile": None}
    if float(session.get("expires_at", 0)) <= time.time() + 60 and session.get("refresh_token"):
        try:
            await _refresh_token(session, response)
        except HTTPException:
            _clear_session_cookie(response)
            return {"connected": False, "profile": None}
    return {"connected": True, "profile": session.get("profile")}


@app.get("/api/auth/login")
async def auth_login() -> RedirectResponse:
    if not CLIENT_ID:
        raise HTTPException(status_code=503, detail="SPOTIFY_CLIENT_ID is not configured on the backend.")
    # PKCE is the correct flow for a public client; Spotify does not require a Client Secret.
    verifier = secrets.token_urlsafe(64)[:96]
    state = secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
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
        OAUTH_COOKIE_NAME,
        _seal({"state": state, "verifier": verifier, "created": time.time()}),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=OAUTH_MAX_AGE,
        path="/",
    )
    return response


@app.get("/api/auth/callback")
async def auth_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    if error:
        result = _redirect_to_frontend(auth_error="denied")
        result.delete_cookie(OAUTH_COOKIE_NAME, path="/")
        return result

    oauth = _unseal(request.cookies.get(OAUTH_COOKIE_NAME), max_age=OAUTH_MAX_AGE)
    if not code or not state or not oauth or not secrets.compare_digest(str(oauth.get("state", "")), state):
        result = _redirect_to_frontend(auth_error="invalid_state")
        result.delete_cookie(OAUTH_COOKIE_NAME, path="/")
        return result

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            token_response = await client.post(
                SPOTIFY_TOKEN,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": REDIRECT_URI,
                    "client_id": CLIENT_ID,
                    "code_verifier": oauth["verifier"],
                },
            )
            token_response.raise_for_status()
            token = token_response.json()
            me = await client.get(
                f"{SPOTIFY_API}/me",
                headers={"Authorization": f"Bearer {token['access_token']}"},
            )
            me.raise_for_status()
            profile = me.json()
    except (httpx.HTTPError, ValueError, KeyError):
        result = _redirect_to_frontend(auth_error="spotify")
        result.delete_cookie(OAUTH_COOKIE_NAME, path="/")
        return result

    session = {
        "access_token": token["access_token"],
        "refresh_token": token.get("refresh_token"),
        "expires_at": time.time() + int(token.get("expires_in", 3600)),
        "profile": profile,
        "created_at": time.time(),
    }
    result = _redirect_to_frontend(connected="1")
    _set_session_cookie(result, session)
    result.delete_cookie(OAUTH_COOKIE_NAME, path="/")
    return result


@app.post("/api/auth/logout")
async def auth_logout(response: Response) -> Response:
    _clear_session_cookie(response)
    response.status_code = 204
    return response


@app.get("/api/me")
async def get_me(request: Request, response: Response) -> dict[str, Any]:
    session = _read_session(request)
    profile = await _spotify_get("me", session, response)
    session["profile"] = profile
    _set_session_cookie(response, session)
    return profile


@app.get("/api/playlists")
async def get_playlists(
    request: Request,
    response: Response,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    session = _read_session(request)
    if not 1 <= limit <= 50 or offset < 0 or offset > 10000:
        raise HTTPException(status_code=422, detail="Invalid playlist pagination.")
    data = await _spotify_get(
        "me/playlists",
        session,
        response,
        {"limit": limit, "offset": offset},
    )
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
