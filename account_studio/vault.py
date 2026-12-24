"""Encrypted SQLite vault. The master password is never persisted."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sqlite3
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

ITERATIONS = 600_000
VERIFIER = b"spotify-account-generator-vault-v1"


class VaultError(Exception):
    """Base vault exception."""


class VaultLockedError(VaultError):
    """Raised when the vault is locked or the password is incorrect."""


def _derive_key(password: str, salt: bytes) -> bytes:
    if len(password) < 10:
        raise ValueError("Master password must contain at least 10 characters.")
    raw = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return base64.urlsafe_b64encode(raw)


class Vault:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fernet: Fernet | None = None
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value BLOB NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                payload BLOB NOT NULL
            )""")

    @property
    def is_initialized(self) -> bool:
        with self._connect() as db:
            return db.execute("SELECT 1 FROM settings WHERE key='salt'").fetchone() is not None

    def initialize(self, password: str) -> None:
        if self.is_initialized:
            raise VaultError("Vault is already initialized.")
        salt = os.urandom(16)
        cipher = Fernet(_derive_key(password, salt))
        token = cipher.encrypt(VERIFIER)
        with self._connect() as db:
            db.executemany(
                "INSERT INTO settings(key, value) VALUES(?, ?)",
                [("salt", salt), ("verifier", token)],
            )
        self._fernet = cipher

    def unlock(self, password: str) -> None:
        with self._connect() as db:
            rows = {row["key"]: row["value"] for row in db.execute(
                "SELECT key, value FROM settings WHERE key IN ('salt','verifier')"
            )}
        if "salt" not in rows or "verifier" not in rows:
            raise VaultError("Vault has not been initialized.")
        cipher = Fernet(_derive_key(password, rows["salt"]))
        try:
            if cipher.decrypt(rows["verifier"]) != VERIFIER:
                raise VaultLockedError("Incorrect master password.")
        except InvalidToken as exc:
            raise VaultLockedError("Incorrect master password.") from exc
        self._fernet = cipher

    def lock(self) -> None:
        self._fernet = None

    def _cipher(self) -> Fernet:
        if self._fernet is None:
            raise VaultLockedError("Unlock the vault first.")
        return self._fernet

    def save_oauth_session(self, token: dict, profile: dict) -> None:
        """Store Spotify OAuth credentials separately from exportable account entries."""
        payload = self._cipher().encrypt(json.dumps({
            "token": token,
            "profile": profile,
        }, ensure_ascii=False).encode("utf-8"))
        with self._connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO settings(key, value) VALUES('spotify_oauth_session', ?)",
                (payload,),
            )

    def get_oauth_session(self) -> dict | None:
        """Return the decrypted Spotify OAuth session, if one has been saved."""
        with self._connect() as db:
            row = db.execute(
                "SELECT value FROM settings WHERE key='spotify_oauth_session'"
            ).fetchone()
        if row is None:
            return None
        return json.loads(self._cipher().decrypt(row["value"]).decode("utf-8"))

    def clear_oauth_session(self) -> None:
        with self._connect() as db:
            db.execute("DELETE FROM settings WHERE key='spotify_oauth_session'")

    def add(
        self, email: str, password: str, display_name: str, username: str | None = None
    ) -> int:
        payload = self._cipher().encrypt(json.dumps({
            "username": username or display_name,
            "email": email,
            "password": password,
            "display_name": display_name,
        }).encode("utf-8"))
        with self._connect() as db:
            cursor = db.execute("INSERT INTO entries(payload) VALUES(?)", (payload,))
            return int(cursor.lastrowid)

    def list_entries(self) -> list[dict[str, object]]:
        cipher = self._cipher()
        with self._connect() as db:
            rows = db.execute("SELECT id, created_at, payload FROM entries ORDER BY id DESC").fetchall()
        result = []
        for row in rows:
            data = json.loads(cipher.decrypt(row["payload"]).decode("utf-8"))
            data.setdefault("username", data.get("display_name", ""))
            result.append({"id": row["id"], "created_at": row["created_at"], **data})
        return result

    def delete(self, entry_id: int) -> bool:
        with self._connect() as db:
            cursor = db.execute("DELETE FROM entries WHERE id=?", (entry_id,))
            return cursor.rowcount > 0
