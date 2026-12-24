import pytest

from account_studio.core import generate_password, generate_signup_details, normalize_domain


def test_normalize_domain_and_email():
    assert normalize_domain(" Example.COM ") == "example.com"
    assert normalize_domain("person@example.com") == "example.com"


@pytest.mark.parametrize("value", ["", "localhost", "bad domain.com", "@example.com", "x@y"])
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
    assert first != second


def test_generate_details():
    details = generate_signup_details("example.com")
    assert details.email.endswith("@example.com")
    assert details.password
    assert details.display_name
