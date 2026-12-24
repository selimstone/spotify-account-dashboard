# Spotify Profile Assistant

A lightweight desktop utility for working with **existing Spotify accounts** and opening public user profiles.

## What it does

- Accepts a Spotify user profile URL or `spotify:user:<id>` URI.
- Validates and normalizes the profile link.
- Opens the target profile in Spotify or copies its URL.
- Connects your own existing Spotify account through the official Authorization Code with PKCE flow.
- Displays the connected Spotify account's public profile name and ID.
- Opens Spotify's official signup page when you need to create an account manually.

## What it deliberately does not do

- Does not create Spotify accounts automatically.
- Does not generate fake accounts or followers.
- Does not rotate proxies, parallelize signup attempts, or evade rate limits/CAPTCHA.
- Does not download or execute remote code.
- Does not send automated follow requests. Open the target profile and complete the follow action yourself in Spotify.

The supplied legacy sample relied on an undocumented signup endpoint and automated account creation/following. Those behaviors are not part of this application. The app uses Spotify OAuth for an existing account and keeps the follow action under the user's direct control.

## Requirements

- Python 3.11+
- Windows 10/11, macOS, or Linux
- A Spotify Developer app Client ID for OAuth connection

## Setup

```bash
git clone https://github.com/selimstone/spotify-account-generator.git
cd spotify-account-generator
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

macOS / Linux:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

## Spotify OAuth setup

1. Create or select an app in the Spotify Developer Dashboard.
2. Add this exact Redirect URI to the app settings: `http://127.0.0.1:8888/callback`.
3. Copy the app's Client ID into the desktop app.
4. Click **Connect with Spotify** and approve access in the browser.

The app uses Authorization Code with PKCE and requests only `user-read-private` and `user-read-email`. No client secret is needed.

## Run tests

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Security notes

- The Client ID is not a password or client secret.
- OAuth access tokens are used in memory for the current connection and are not written to disk.
- Do not paste passwords, access tokens, or private credentials into the profile field.
