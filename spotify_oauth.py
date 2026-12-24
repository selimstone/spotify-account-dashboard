"""Spotify Authorization Code with PKCE for an existing user account."""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

AUTHORIZE_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_ME_URL = "https://api.spotify.com/v1/me"
DEFAULT_REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPES = "user-read-private user-read-email"


def _post_form(url: str, values: dict[str, str]) -> dict:
    data = urllib.parse.urlencode(values).encode("utf-8")
    request = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def _get_json(url: str, access_token: str) -> dict:
    request = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def authorize(client_id: str, redirect_uri: str = DEFAULT_REDIRECT_URI) -> tuple[dict, dict]:
    client_id = client_id.strip()
    if len(client_id) < 20:
        raise ValueError("Spotify Client ID geçersiz veya eksik.")
    parsed = urllib.parse.urlparse(redirect_uri)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or not parsed.port:
        raise ValueError("OAuth redirect URI 127.0.0.1 loopback adresi olmalı.")

    verifier = secrets.token_urlsafe(64)[:96]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    state = secrets.token_urlsafe(24)
    callback: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            callback["state"] = params.get("state", [""])[0]
            callback["code"] = params.get("code", [""])[0]
            callback["error"] = params.get("error", [""])[0]
            body = (
                "<!doctype html><html><meta charset='utf-8'><title>Spotify connected</title>"
                "<body style='font:16px Segoe UI;background:#101411;color:#e8eee9;padding:48px'>"
                "<h2>Spotify authorization received.</h2><p>You can close this tab and return to the app.</p>"
                "</body></html>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt, *args):
            return

    server = HTTPServer((parsed.hostname, parsed.port), Handler)
    server.timeout = 180
    query = urllib.parse.urlencode({
        "client_id": client_id, "response_type": "code", "redirect_uri": redirect_uri,
        "state": state, "scope": SCOPES, "code_challenge_method": "S256",
        "code_challenge": challenge,
    })
    try:
        if not webbrowser.open(f"{AUTHORIZE_URL}?{query}"):
            raise RuntimeError("Default browser could not be opened.")
        server.handle_request()
    finally:
        server.server_close()

    if callback.get("state") != state:
        raise RuntimeError("OAuth state validation failed.")
    if callback.get("error"):
        raise RuntimeError(f"Spotify authorization failed: {callback['error']}")
    if not callback.get("code"):
        raise TimeoutError("Spotify callback was not received within 180 seconds.")

    token = _post_form(TOKEN_URL, {
        "grant_type": "authorization_code", "code": callback["code"],
        "redirect_uri": redirect_uri, "client_id": client_id, "code_verifier": verifier,
    })
    profile = _get_json(API_ME_URL, token["access_token"])
    return token, profile
