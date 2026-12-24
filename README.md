# Spotify Account Dashboard

A full-stack dashboard for viewing your own Spotify profile and playlists. The app uses Next.js + Tailwind CSS and a Python FastAPI backend that calls the Spotify Web API with a user-authorized OAuth token.

## Features

- Spotify Authorization Code with PKCE (no Client Secret required).
- Encrypted, HttpOnly, Secure-in-production cookies for OAuth state and server-side token storage.
- Stateless session handling that works across serverless instances; no process-local token/session dictionary.
- Automatic access-token refresh and one retry after an expired-token response.
- Connected account profile, avatar, follower count and account type.
- Spotify playlist listing with artwork, owner and track count.
- Public Spotify profile URL validation and opening.
- Responsive dashboard, pagination, health/status endpoints and friendly API errors.

The app does not automate account creation, generate followers, rotate proxies, bypass anti-abuse controls, or perform automated follow actions.

## Requirements

- Python 3.11+
- Node.js 20+
- Spotify Developer app Client ID

## Spotify Developer configuration

In Spotify Developer Dashboard, register the exact callback URI used by the environment:

- Local: `http://127.0.0.1:3000/api/auth/callback`
- Production (portfolio host): `https://selimstone.vercel.app/api/auth/callback`

The app requests `user-read-private`, `user-read-email`, `playlist-read-private`, and `playlist-read-collaborative`. Use the Client ID only. Authorization Code with PKCE is designed for public clients and does not use a Client Secret.

## Run locally

Terminal 1 — Python API:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Copy .env.example to .env and configure the values below.
uvicorn main:app --reload --port 8000
```

Backend environment:

- `SPOTIFY_CLIENT_ID`
- `SPOTIFY_REDIRECT_URI`
- `FRONTEND_URL`
- `FRONTEND_PATH` (use `/spotify` when the dashboard is mounted there)
- `COOKIE_SECRET` (random, at least 32 characters)
- `COOKIE_SECURE` (`false` locally, `true` on HTTPS)

Terminal 2 — Next.js:

```bash
cd frontend
npm install
# Create .env.local with BACKEND_URL=http://127.0.0.1:8000
npm run dev
```

Open http://127.0.0.1:3000.

## Production architecture

The browser talks to the Next.js origin. Next.js rewrites `/api/*` to the FastAPI service using the server-only `BACKEND_URL` variable. Deploy the FastAPI service as a separately reachable HTTPS service and configure `BACKEND_URL` in the Next.js Vercel project. Set the backend variables above in the backend host's environment configuration. If the frontend and API are exposed on different origins without a same-origin rewrite, configure CORS and cookie domain/SameSite behavior explicitly.

The session and OAuth state are encrypted and stored in HttpOnly cookies, avoiding process-local state loss across serverless instances. Use a long random `COOKIE_SECRET`; rotate it to invalidate existing sessions. Set `COOKIE_SECURE=true` in production. Do not put Spotify tokens, Client Secret, or `COOKIE_SECRET` in frontend code or public-prefixed environment variables.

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
