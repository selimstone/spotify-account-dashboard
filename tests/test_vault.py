import sqlite3

import pytest

from account_studio.vault import Vault, VaultError, VaultLockedError


def test_vault_roundtrip_and_lock(tmp_path):
    path = tmp_path / "vault.sqlite3"
    vault = Vault(path)
    vault.initialize("correct horse battery")
    entry_id = vault.add("person@example.com", "Strong!Password123", "Night Echo")
    assert vault.list_entries()[0]["email"] == "person@example.com"
    vault.lock()
    with pytest.raises(VaultLockedError):
        vault.list_entries()
    vault.unlock("correct horse battery")
    assert vault.delete(entry_id)
    assert vault.list_entries() == []


def test_vault_payload_is_encrypted_at_rest(tmp_path):
    path = tmp_path / "vault.sqlite3"
    vault = Vault(path)
    vault.initialize("correct horse battery")
    vault.add("private@example.com", "SecretPassword!123", "Private Name")

    with sqlite3.connect(path) as db:
        payload = db.execute("SELECT payload FROM entries").fetchone()[0]

    assert b"private@example.com" not in payload
    assert b"SecretPassword!123" not in payload
    assert b"Private Name" not in payload


def test_wrong_password(tmp_path):
    vault = Vault(tmp_path / "vault.sqlite3")
    vault.initialize("correct horse battery")
    vault.lock()
    with pytest.raises(VaultLockedError):
        vault.unlock("incorrect password")


def test_master_password_minimum(tmp_path):
    vault = Vault(tmp_path / "vault.sqlite3")
    with pytest.raises(ValueError):
        vault.initialize("short")


def test_vault_requires_unlock_before_writing(tmp_path):
    vault = Vault(tmp_path / "vault.sqlite3")
    with pytest.raises(VaultLockedError):
        vault.add("person@example.com", "Secret!12345678", "Test")



def test_oauth_session_is_encrypted_and_separate_from_account_exports(tmp_path):
    path = tmp_path / "vault.sqlite3"
    vault = Vault(path)
    vault.initialize("correct horse battery")
    token = {"access_token": "private-access-token", "refresh_token": "private-refresh-token"}
    profile = {"id": "spotify-user", "display_name": "Test User"}

    vault.save_oauth_session(token, profile)
    vault.add("user@example.com", "", "Test User", username="Spotify OAuth")

    assert vault.get_oauth_session() == {"token": token, "profile": profile}
    assert vault.list_entries()[0]["password"] == ""

    with sqlite3.connect(path) as db:
        payload = db.execute(
            "SELECT value FROM settings WHERE key='spotify_oauth_session'"
        ).fetchone()[0]

    assert b"private-access-token" not in payload
    assert b"private-refresh-token" not in payload

    vault.clear_oauth_session()
    assert vault.get_oauth_session() is None
