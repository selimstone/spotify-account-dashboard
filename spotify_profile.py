"""Safe Spotify public-profile URL parsing helpers."""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse


class ProfileError(ValueError):
    """Raised when an input is not a Spotify user profile."""


@dataclass(frozen=True)
class SpotifyProfile:
    user_id: str
    url: str


def parse_profile(value: str) -> SpotifyProfile:
    raw = (value or "").strip()
    if not raw:
        raise ProfileError("Spotify profil bağlantısı gir.")

    if raw.startswith("spotify:user:"):
        user_id = raw.removeprefix("spotify:user:").split(":", 1)[0].strip()
    else:
        candidate = raw if "://" in raw else f"https://{raw}"
        parsed = urlparse(candidate)
        host = (parsed.hostname or "").lower()
        if host not in {"open.spotify.com", "www.spotify.com", "spotify.com"}:
            raise ProfileError("Yalnızca Spotify profil bağlantıları kabul edilir.")
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) < 2 or parts[0].lower() != "user":
            raise ProfileError("Bağlantı bir kullanıcı profili olmalı: /user/PROFILE_ID")
        user_id = parts[1].strip()

    if not user_id or len(user_id) > 128 or any(ch.isspace() for ch in user_id):
        raise ProfileError("Spotify kullanıcı kimliği geçersiz.")
    return SpotifyProfile(user_id=user_id, url=f"https://open.spotify.com/user/{user_id}")
