"""Validation helpers for preparing user-specified signup details."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SignupDetails:
    username: str
    email: str
    password: str
    display_name: str = ""


def prepare_email(username: str, domain: str) -> str:
    """Build an email address string from a username and a user-selected domain.

    This only formats text. It does not create a mailbox or verify ownership.
    """
    username = username.strip()
    domain = domain.strip().lower().lstrip("@").rstrip(".")
    if not username:
        raise ValueError("Kullanıcı adı boş olamaz.")
    if len(username) > 64 or not re.fullmatch(r"[A-Za-z0-9._+-]+", username):
        raise ValueError("Kullanıcı adı e-posta adresinde kullanılabilecek karakterlerden oluşmalı.")
    if not domain or len(domain) > 253 or "@" in domain or any(ch.isspace() for ch in domain):
        raise ValueError("Geçerli bir e-posta uzantısı girin (ör. gmail.com).")
    labels = domain.split(".")
    if len(labels) < 2 or any(
        not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
        for label in labels
    ):
        raise ValueError("E-posta uzantısı geçerli görünmüyor (ör. gmail.com).")
    return f"{username}@{domain}"


def validate_signup_details(username: str, password: str, domain: str) -> SignupDetails:
    username = username.strip()
    if not username:
        raise ValueError("Kullanıcı adı boş olamaz.")
    if not password:
        raise ValueError("Şifre boş olamaz.")
    if len(password) < 8:
        raise ValueError("Şifre en az 8 karakter olmalı.")
    return SignupDetails(
        username=username,
        email=prepare_email(username, domain),
        password=password,
        display_name=username,
    )



def check_mail_domain(domain: str, timeout: float = 5.0) -> tuple[bool, str]:
    """Check whether a domain publishes MX records for inbound email.

    An MX record is necessary for a normal custom-domain mailbox setup, but
    it does not prove that a particular mailbox or catch-all recipient exists.
    """
    import dns.resolver
    from dns.exception import DNSException

    normalized = domain.strip().lower().lstrip("@").rstrip(".")
    # Reuse the same syntax validation as address preparation.
    prepare_email("domain-check", normalized)
    try:
        answers = dns.resolver.resolve(normalized, "MX", lifetime=timeout)
        hosts = sorted({str(answer.exchange).rstrip(".") for answer in answers})
        if not hosts or hosts == [""]:
            return False, "Bu alan adı e-posta kabul etmediğini belirten MX kaydı yayımlıyor."
        return True, "MX kaydı bulundu: " + ", ".join(hosts) + ". Tekil adresin veya gelen kutusunun varlığı ayrıca doğrulanmalıdır."
    except dns.resolver.NXDOMAIN:
        return False, "Bu alan adı DNS üzerinde bulunamadı."
    except dns.resolver.NoAnswer:
        return False, "Bu alan adı için MX kaydı bulunamadı. E-posta alabilmesi için alan adının posta yönlendirmesi yapılandırılmalı."
    except dns.resolver.NoNameservers:
        return False, "Alan adının DNS sunucularından yanıt alınamadı."
    except (dns.resolver.LifetimeTimeout, DNSException) as exc:
        return False, f"DNS kontrolü tamamlanamadı: {exc}"
