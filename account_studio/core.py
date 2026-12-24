"""Pure business logic for preparing local demo signup details."""
from __future__ import annotations

import secrets
import string
from dataclasses import dataclass

WORDS = (
    "amber", "birch", "cobalt", "dawn", "ember", "fern", "harbor", "indigo",
    "juniper", "kinetic", "lumen", "maple", "nova", "orbit", "pixel", "quiet",
    "river", "solar", "timber", "velvet", "willow", "zenith",
)
DISPLAY_NAMES = (
    "Midnight Echo", "Velvet Horizon", "Quiet Motion", "Silver Bloom",
    "Neon Meadow", "Northern Lights", "Soft Static", "Golden Hour",
    "Blue Current", "Paper Planets", "Afterglow", "Sunday Signals",
)


@dataclass(frozen=True, slots=True)
class SignupDetails:
    email: str
    password: str
    display_name: str


def generate_password(length: int = 20) -> str:
    if not 14 <= length <= 64:
        raise ValueError("Password length must be between 14 and 64.")
    alphabet = string.ascii_letters + string.digits + "!@#$%&*+-_"
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(length))
        if (
            any(c.islower() for c in password)
            and any(c.isupper() for c in password)
            and any(c.isdigit() for c in password)
            and any(c in "!@#$%&*+-_" for c in password)
        ):
            return password


def generate_signup_details() -> SignupDetails:
    """Generate fictional, non-deliverable details for local testing only.

    The reserved .invalid top-level domain cannot receive email and must never
    be presented as a real address or used for an actual Spotify registration.
    """
    local = (
        f"{secrets.choice(WORDS)}.{secrets.choice(WORDS)}"
        f"{secrets.randbelow(9000) + 1000}"
    )
    suffix = f"mail-{secrets.token_hex(3)}.invalid"
    return SignupDetails(
        email=f"{local}@{suffix}",
        password=generate_password(),
        display_name=secrets.choice(DISPLAY_NAMES),
    )
