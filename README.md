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
- Production (portfolio host): `https://selimstone.vercel.app/spotify/api/auth/callback`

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

## Production architecture on Vercel

The root `vercel.toml` deploys the existing Next.js frontend and FastAPI backend as two Vercel Services in one project. Requests under `/spotify/api/*` and `/api/*` are routed to FastAPI; all other routes are served by Next.js. The dashboard is available at both `/` and `/spotify`. No separate API host or browser-side token handling is required.

Add these project environment variables in Vercel for Production and Preview:

- `SPOTIFY_CLIENT_ID`
- `SPOTIFY_REDIRECT_URI` — exact registered URI, e.g. `https://selimstone.vercel.app/spotify/api/auth/callback`
- `FRONTEND_URL` — public origin, e.g. `https://selimstone.vercel.app`
- `FRONTEND_PATH=/spotify`
- `NEXT_PUBLIC_API_BASE_PATH=/spotify/api` (frontend build variable)
- `COOKIE_SECRET` — random secret with at least 32 characters
- `COOKIE_SECURE=true`

For local development, keep `BACKEND_URL=http://127.0.0.1:8000` in `frontend/.env.local`; it is only used by the local Next.js rewrite. Never put Spotify tokens, Client Secret, or `COOKIE_SECRET` in frontend code or public-prefixed environment variables.

The session and OAuth state are encrypted and stored in HttpOnly cookies, avoiding process-local state loss across serverless instances. Rotating `COOKIE_SECRET` invalidates existing sessions. The browser only receives encrypted cookies marked HttpOnly and Secure in production.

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
