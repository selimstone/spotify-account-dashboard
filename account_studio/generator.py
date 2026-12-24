"""Threaded generation of signup details for manual official registration.

This module prepares local credentials only. It does not create Spotify accounts
or call undocumented Spotify endpoints.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import secrets
import string

from faker import Faker

from .core import prepare_email


@dataclass(frozen=True, slots=True)
class GeneratedAccount:
    username: str
    email: str
    password: str
    display_name: str


_fake = Faker()


def _random_username() -> str:
    letters = "".join(secrets.choice(string.ascii_lowercase) for _ in range(7))
    digits = "".join(secrets.choice(string.digits) for _ in range(2))
    return letters + digits


def _random_password() -> str:
    first = secrets.choice(string.ascii_uppercase)
    letters = "".join(secrets.choice(string.ascii_lowercase) for _ in range(7))
    digits = "".join(secrets.choice(string.digits) for _ in range(2))
    return first + letters + digits


def generate_one(domain: str, reserved: set[str], lock) -> GeneratedAccount:
    """Generate one unique email candidate using the requested domain."""
    with lock:
        username = _random_username()
        while username in reserved:
            username = _random_username()
        reserved.add(username)

    return GeneratedAccount(
        username=username,
        email=prepare_email(username, domain),
        password=_random_password(),
        display_name=Faker().name(),
    )


def generate_and_save(
    count: int,
    domain: str,
    output_dir: str | Path = "Accounts",
    max_workers: int = 8,
) -> tuple[list[GeneratedAccount], Path]:
    """Generate candidates concurrently and save email:password lines to TXT."""
    if not 1 <= int(count) <= 100:
        raise ValueError("İşlem sayısı 1 ile 100 arasında olmalı.")

    # Validate domain once before starting worker threads.
    prepare_email("validation", domain)

    from threading import Lock

    reserved: set[str] = set()
    lock = Lock()
    workers = max(1, min(int(max_workers), int(count)))
    results: list[GeneratedAccount] = []

    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="account-generator") as pool:
        futures = [pool.submit(generate_one, domain, reserved, lock) for _ in range(int(count))]
        for future in as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda item: item.username)
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%m_%d_%Y %H_%M_%S_%f")
    output_path = folder / f"Spotify Accounts Generated At [{stamp}].txt"

    with output_path.open("w", encoding="utf-8", newline="\n") as file:
        for item in results:
            file.write(f"{item.email}:{item.password}\n")

    return results, output_path
