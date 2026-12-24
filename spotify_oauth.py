"""Spotify Authorization Code with PKCE for the desktop application."""
from __future__ import annotations
import base64, hashlib, json, secrets, urllib.parse, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

AUTHORIZE_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_ME_URL = "https://api.spotify.com/v1/me"
DEFAULT_REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPES = "user-read-private user-read-email"

def _post_form(url: str, values: dict[str, str]) -> dict:
    data = urllib.parse.urlencode(values).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers={"Content-Type":"application/x-www-form-urlencoded","Accept":"application/json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def _get_json(url: str, access_token: str) -> dict:
    request = urllib.request.Request(url, headers={"Authorization":f"Bearer {access_token}","Accept":"application/json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def authorize(client_id: str, redirect_uri: str = DEFAULT_REDIRECT_URI) -> tuple[dict, dict]:
    if not client_id or len(client_id.strip()) < 20:
        raise ValueError("Spotify Client ID yapılandırılmamış.")
    parsed = urllib.parse.urlparse(redirect_uri)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1":
        raise ValueError("OAuth yönlendirmesi 127.0.0.1 loopback adresi olmalı.")
    verifier = secrets.token_urlsafe(64)[:96]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    state = secrets.token_urlsafe(24)
    callback: dict[str,str] = {}
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            callback["state"] = params.get("state", [""])[0]
            callback["code"] = params.get("code", [""])[0]
            callback["error"] = params.get("error", [""])[0]
            body = b"<html><meta charset='utf-8'><body style='font-family:Segoe UI;background:#101411;color:#e8eee9;padding:48px'><h2>Spotify yaniti alindi.</h2><p>Bu pencereyi kapatip uygulamaya donebilirsin.</p></body></html>"
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, fmt, *args):
            return
    server = HTTPServer((parsed.hostname, parsed.port or 8888), Handler)
    server.timeout = 180
    query = urllib.parse.urlencode({
        "client_id":client_id.strip(),"response_type":"code","redirect_uri":redirect_uri,
        "state":state,"scope":SCOPES,"code_challenge_method":"S256","code_challenge":challenge
    })
    try:
        if not webbrowser.open(f"{AUTHORIZE_URL}?{query}"):
            raise RuntimeError("Tarayıcı açılamadı.")
        server.handle_request()
    finally:
        server.server_close()
    if callback.get("state") != state:
        raise RuntimeError("OAuth state doğrulaması başarısız.")
    if callback.get("error"):
        raise RuntimeError(f"Spotify yetkilendirmeyi tamamlamadı: {callback['error']}")
    if not callback.get("code"):
        raise TimeoutError("Spotify yönlendirmesi 180 saniye içinde alınamadı.")
    token = _post_form(TOKEN_URL, {
        "grant_type":"authorization_code","code":callback["code"],"redirect_uri":redirect_uri,
        "client_id":client_id.strip(),"code_verifier":verifier
    })
    profile = _get_json(API_ME_URL, token["access_token"])
    return token, profile
