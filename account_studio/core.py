"""Pure business logic for preparing signup details."""
from __future__ import annotations

import re
import secrets
import string
from dataclasses import dataclass

LOCAL_PART_RE = re.compile(r"^[a-z0-9](?:[a-z0-9._+-]{0,62}[a-z0-9])?$")
DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\\.)+[a-zA-Z]{2,63}$"
)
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


def normalize_domain(value: str) -> str:
    """Accept example.com, @example.com, or a full email address."""
    value = value.strip().lower()
    if value.startswith("@"):
        value = value[1:]
    elif "@" in value:
        if value.count("@") != 1:
            raise ValueError("Enter a valid email suffix, domain, or email address.")
        local, domain = value.rsplit("@", 1)
        if not LOCAL_PART_RE.fullmatch(local):
            raise ValueError("The email address has an invalid local part.")
        value = domain
    if not DOMAIN_RE.fullmatch(value):
        raise ValueError("Enter a valid suffix, such as @example.com.")
    return value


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


def generate_signup_details(email_domain: str) -> SignupDetails:
    domain = normalize_domain(email_domain)
    local = (
        f"{secrets.choice(WORDS)}.{secrets.choice(WORDS)}"
        f"{secrets.randbelow(9000) + 1000}"
    )
    return SignupDetails(
        email=f"{local}@{domain}",
        password=generate_password(),
        display_name=secrets.choice(DISPLAY_NAMES),
    )
