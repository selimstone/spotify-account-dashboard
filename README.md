# Spotify Account Generator

Modern, local-first desktop assistant for preparing personal signup details. It does **not** create Spotify accounts automatically, call private Spotify endpoints, or bypass Spotify's signup and anti-abuse protections. You complete registration yourself on Spotify's official website.

## Features

- Generate unique email aliases, display names, and strong passwords.
- Validate an email address or an email domain before preparing details.
- Store prepared records in a local encrypted vault protected by a master password.
- Reveal, copy, delete, and export your own saved records.
- Open Spotify's official signup page from the application.
- No account, cloud service, API key, or telemetry required.

## Requirements

- Python 3.11 or newer
- Windows, macOS, or Linux

## Install (Windows PowerShell)

```powershell
git clone https://github.com/selimstone/spotify-account-generator.git
cd spotify-account-generator
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Install (macOS / Linux)

```bash
git clone https://github.com/selimstone/spotify-account-generator.git
cd spotify-account-generator
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## How to use

1. Enter an email domain you control (for example, `example.com`) or a complete email address.
2. Generate a unique set of signup details.
3. Save it to the encrypted local vault if you want to keep it.
4. Open Spotify signup and complete the process yourself.
5. Unlock the vault with your master password to view or export saved entries.

The vault master password is never stored. If you forget it, encrypted entries cannot be recovered. Keep a secure backup of exported data and protect it appropriately.

## Data and privacy

All vault data is stored locally in the application's `data` directory. Email, display name, and password fields are encrypted with Fernet using a key derived from your master password with PBKDF2-HMAC-SHA256. The database stores a random salt and an encrypted verification token, not the master password. There is no network traffic except opening Spotify's official signup page when you choose to do so.

## Tests

```bash
python -m pytest
```

## Scope

This application is a personal signup-preparation and credential-organization utility. Automated or bulk account creation, private/undocumented Spotify endpoints, CAPTCHA or verification bypasses, and anti-abuse evasion are intentionally out of scope.

## License

MIT
