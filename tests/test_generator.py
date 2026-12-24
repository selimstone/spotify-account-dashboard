from account_studio.generator import generate_and_save


def test_generate_one_and_save_txt(tmp_path):
    results, output = generate_and_save(1, "example.com", tmp_path)
    assert len(results) == 1
    account = results[0]
    assert account.email.endswith("@example.com")
    assert len(account.username) == 9
    assert account.username[:7].islower()
    assert account.username[:7].isalpha()
    assert account.username[7:].isdigit()
    assert len(account.password) == 10
    assert account.password[0].isupper()
    assert account.password[1:8].islower()
    assert account.password[8:].isdigit()
    assert account.display_name
    assert output.exists()
    assert output.read_text(encoding="utf-8").strip() == f"{account.email}:{account.password}"


def test_generate_requested_count_and_unique_emails(tmp_path):
    results, output = generate_and_save(12, "@example.com", tmp_path, max_workers=4)
    assert len(results) == 12
    assert len({item.email for item in results}) == 12
    assert len(output.read_text(encoding="utf-8").splitlines()) == 12
