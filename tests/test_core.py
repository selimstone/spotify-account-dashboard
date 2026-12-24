import pytest

from account_studio.core import generate_password, generate_signup_details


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


def test_generated_details_use_reserved_non_deliverable_domain():
    details = generate_signup_details()
    assert details.email.endswith(".invalid")
    assert "@" in details.email
    assert details.password
    assert len(details.password) >= 14
    assert details.display_name
    assert " " not in details.email


def test_generated_addresses_are_randomized():
    first = generate_signup_details()
    second = generate_signup_details()
    assert first.email != second.email
