import pytest

from account_studio.core import (
    generate_password, generate_signup_details, normalize_domain,
)


def test_normalize_domain_and_email():
    assert normalize_domain(" Example.COM ") == "example.com"
    assert normalize_domain("person@example.com") == "example.com"


@pytest.mark.parametrize(
    "value",
    ["", "localhost", "bad domain.com", "@example.com", "x@y", "a@@example.com",
     "-bad.example", "bad-.example", "example..com"],
)
def test_reject_invalid_domain(value):
    with pytest.raises(ValueError):
        normalize_domain(value)


def test_password_policy_and_uniqueness():
    first = generate_password()
    second = generate_password()
    assert len(first) == 20
    assert any(c.islower() for c in first)
    assert any(c.isupper() for c in first)
    assert any(c.isdigit() for c in first)
    assert any(c in "!@#$%&*+-_" for c in first)
    assert first != second


@pytest.mark.parametrize("length", [13, 65, 0, -1])
def test_reject_unsupported_password_lengths(length):
    with pytest.raises(ValueError):
        generate_password(length)


@pytest.mark.parametrize("length", [14, 16, 32, 64])
def test_supported_password_lengths(length):
    assert len(generate_password(length)) == length


def test_generate_details():
    details = generate_signup_details("example.com")
    assert details.email.endswith("@example.com")
    assert details.password
    assert details.display_name
    assert " " not in details.email
