import pytest

from account_studio.core import prepare_email, validate_signup_details


def test_prepare_email_uses_user_domain_and_username():
    assert prepare_email("my.name", "gmail.com") == "my.name@gmail.com"


def test_prepare_email_accepts_domain_with_at_prefix():
    assert prepare_email("selim", "@outlook.com") == "selim@outlook.com"


@pytest.mark.parametrize("username,domain", [
    ("", "gmail.com"),
    ("bad name", "gmail.com"),
    ("name", ""),
    ("name", "not a domain"),
    ("name", "gmail"),
    ("name", "a..com"),
])
def test_prepare_email_rejects_invalid_input(username, domain):
    with pytest.raises(ValueError):
        prepare_email(username, domain)


def test_validate_uses_exact_user_password():
    details = validate_signup_details("selimstone", "MyChosenPassword123!", "gmail.com")
    assert details.username == "selimstone"
    assert details.email == "selimstone@gmail.com"
    assert details.password == "MyChosenPassword123!"


def test_validate_rejects_empty_or_short_password():
    with pytest.raises(ValueError):
        validate_signup_details("selim", "", "gmail.com")
    with pytest.raises(ValueError):
        validate_signup_details("selim", "short", "gmail.com")



def test_check_mail_domain_requires_mx_record(monkeypatch):
    from account_studio.core import check_mail_domain

    class FakeAnswer:
        exchange = "mx.example.net."

    class FakeResolver:
        @staticmethod
        def resolve(domain, record_type, lifetime):
            assert domain == "example.com"
            assert record_type == "MX"
            return [FakeAnswer()]

    import dns.resolver
    monkeypatch.setattr(dns.resolver, "resolve", FakeResolver.resolve)
    ok, message = check_mail_domain("example.com")
    assert ok is True
    assert "mx.example.net" in message


def test_check_mail_domain_rejects_invalid_domain():
    from account_studio.core import check_mail_domain

    with pytest.raises(ValueError):
        check_mail_domain("not a domain")
