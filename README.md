# Spotify Account Dashboard

A full-stack web application for viewing and managing the presentation of your existing Spotify account. The desktop client has been replaced with a Next.js + Tailwind CSS frontend and a Python FastAPI REST backend.

## Features

- Spotify Authorization Code with PKCE.
- Server-side token handling and HttpOnly session cookie.
- Connected account profile, avatar, follower count and account type.
- Spotify playlist listing with playlist artwork, owner and track count.
- Public Spotify profile URL validation and opening.
- Responsive dark dashboard.
- API health/status endpoints, input validation and friendly Spotify API errors.

This app does not automate account creation, generate followers, rotate proxies, bypass anti-abuse controls, or perform automated follow actions. Follow/unfollow remains a user action on Spotify.

## Requirements

- Python 3.11+
- Node.js 20+
- Spotify Developer app Client ID

## Get the project

```bash
git clone https://github.com/selimstone/spotify-account-dashboard.git
cd spotify-account-dashboard
```

## Configure Spotify

In the Spotify Developer Dashboard, add this exact Redirect URI:

`http://127.0.0.1:3000/api/auth/callback`

The application uses these scopes: `user-read-private`, `user-read-email`, `playlist-read-private`, `playlist-read-collaborative`.

## Run locally

Terminal 1 — Python API:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Copy .env.example to .env and set SPOTIFY_CLIENT_ID and COOKIE_SECRET.
uvicorn main:app --reload --port 8000
```

Terminal 2 — Next.js:

```bash
cd frontend
npm install
# Optional: create .env.local with BACKEND_URL=http://127.0.0.1:8000
npm run dev
```

Open http://127.0.0.1:3000.

## Environment

Backend variables are documented in `backend/.env.example`. Export them in your shell or use your deployment platform's environment settings. Never commit real credentials.

For production, set `COOKIE_SECURE=true`, use a long random `COOKIE_SECRET`, configure HTTPS, and set `SPOTIFY_REDIRECT_URI` to the public HTTPS callback URL. The included in-memory session store is suitable for local/single-instance demos; use Redis or a database-backed session store before horizontal scaling or production multi-instance deployment.

## Tests

```bash
cd backend
pip install -r requirements.txt
pytest
```

```bash
cd frontend
npm install
npm run build
```
