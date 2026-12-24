import pytest

from account_studio.vault import Vault, VaultError, VaultLockedError


def test_vault_roundtrip_and_lock(tmp_path):
    vault = Vault(tmp_path / "vault.sqlite3")
    vault.initialize("correct horse battery")
    entry_id = vault.add("person@example.com", "Strong!Password123", "Night Echo")
    assert vault.list_entries()[0]["email"] == "person@example.com"
    vault.lock()
    with pytest.raises(VaultLockedError):
        vault.list_entries()
    vault.unlock("correct horse battery")
    assert vault.delete(entry_id)
    assert vault.list_entries() == []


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
