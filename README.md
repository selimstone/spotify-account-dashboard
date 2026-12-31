# Spotify Account Dashboard

**Read this in: [English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md)**

Spotify Account Dashboard is a full-stack web application that provides a secure and intuitive way to connect and explore an existing Spotify account. It brings essential account information and playlist collections together in a responsive dashboard with a clean, modern dark interface.

The application uses a **Next.js and Tailwind CSS frontend** alongside a **Python FastAPI backend**. Spotify Authorization Code with PKCE provides secure authentication, while server-side token handling and HttpOnly session cookies help protect user sessions.

**Key features:**
- Secure Spotify authentication using OAuth 2.0 Authorization Code with PKCE.
- Connected profile information, including avatar, follower count and account type.
- Playlist browsing with artwork, owner information and track counts.
- Public Spotify profile URL validation.
- API health and status endpoints with input validation and user-friendly error handling.
- Responsive dashboard interface for desktop and mobile devices.

**Tech stack:** Next.js, React, TypeScript, Tailwind CSS, Python, FastAPI and Spotify Web API.

**Live Demo:** https://selimstone.vercel.app/spotify

This app does not automate account creation, generate followers, rotate proxies, bypass anti-abuse controls, or perform automated follow actions. Follow/unfollow remains a user action on Spotify.

<p align="center">
  <a href="https://github.com/sponsors/selimstone">
    <img src="https://img.shields.io/badge/Sponsor-Selim%20on%20GitHub-ea4aaa?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor on GitHub" />
  </a>
</p>

## Architecture and data flow

```mermaid
sequenceDiagram
    actor User
    participant Browser as Next.js frontend
    participant API as FastAPI backend
    participant Spotify as Spotify Web API
    User->>Browser: Open dashboard and connect Spotify
    Browser->>Spotify: Authorization request (PKCE)
    Spotify-->>Browser: Authorization code
    Browser->>API: Callback with code, state, and verifier
    API->>Spotify: Exchange code for tokens
    Spotify-->>API: Access and refresh tokens
    API-->>Browser: HttpOnly session cookie
    Browser->>API: Request profile and playlists
    API->>Spotify: Authorized account-data requests
    Spotify-->>API: Profile and playlist data
    API-->>Browser: Validated dashboard data
    Browser-->>User: Render account dashboard
```

The backend validates the OAuth state and PKCE verifier, keeps Spotify tokens in its server-side session store, and returns browser session state through an HttpOnly cookie. The current in-memory session store is intended for local or single-instance use; use shared persistent session storage before scaling across instances.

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