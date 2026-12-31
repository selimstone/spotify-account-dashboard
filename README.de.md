# Spotify Account Dashboard

Eine Full-Stack-Webanwendung, mit der sich ein bestehendes Spotify-Konto sicher verbinden und mit Profil- und Playlistdaten erkunden lässt.

[English](README.md) · [Türkçe](README.tr.md) · **Deutsch**

Das Frontend verwendet Next.js und Tailwind CSS, die API Python FastAPI. Die Anmeldung erfolgt über Spotify OAuth 2.0 Authorization Code mit PKCE. Tokens bleiben serverseitig; die Browsersitzung wird durch ein HttpOnly-Cookie geschützt.

## Funktionen

- Spotify-Authentifizierung mit PKCE
- Profilbild, Followerzahl und Kontotyp
- Playlists mit Cover, Eigentümer und Titelanzahl
- Validierung öffentlicher Spotify-Profil-URLs
- API-Health- und Statusendpunkte, Eingabevalidierung und verständliche Fehlerbehandlung
- Responsives Dashboard für Desktop und Mobilgeräte

## Technologie-Stack

Next.js, React, TypeScript, Tailwind CSS, Python, FastAPI und Spotify Web API.

## Architektur und Datenfluss

```mermaid
sequenceDiagram
    actor User as Nutzer
    participant Browser as Next.js-Frontend
    participant API as FastAPI-Backend
    participant Spotify as Spotify Web API
    User->>Browser: Dashboard öffnen und Spotify verbinden
    Browser->>Spotify: PKCE-Autorisierungsanfrage
    Spotify-->>Browser: Autorisierungscode
    Browser->>API: Callback mit Code, State und Verifier
    API->>Spotify: Code gegen Tokens tauschen
    Spotify-->>API: Access- und Refresh-Tokens
    API-->>Browser: HttpOnly-Session-Cookie
    Browser->>API: Profil- und Playlistdaten anfordern
    API->>Spotify: Autorisierte Kontoanfragen
    Spotify-->>API: Profil- und Playlistdaten
    API-->>Browser: Validierte Dashboarddaten
    Browser-->>User: Kontodashboard anzeigen
```

Das Backend prüft OAuth-State und PKCE-Verifier, speichert Spotify-Tokens im serverseitigen Session-Store und setzt ein HttpOnly-Cookie. Der In-Memory-Session-Store ist nur für lokale Nutzung oder eine einzelne Instanz vorgesehen. Für horizontale Skalierung oder mehrere Produktionsinstanzen Redis oder einen datenbankgestützten Session-Store verwenden.

## Voraussetzungen

- Python 3.11+
- Node.js 20+
- Client-ID einer Spotify-Developer-App

## Projekt beziehen

```bash
git clone https://github.com/selimstone/spotify-account-dashboard.git
cd spotify-account-dashboard
```

## Spotify konfigurieren

Füge im Spotify Developer Dashboard exakt diese Redirect-URI hinzu:

`http://127.0.0.1:3000/api/auth/callback`

Verwendete Scopes: `user-read-private`, `user-read-email`, `playlist-read-private`, `playlist-read-collaborative`.

## Lokal starten

Terminal 1 — Python-API:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# .env.example nach .env kopieren und SPOTIFY_CLIENT_ID sowie COOKIE_SECRET setzen.
uvicorn main:app --reload --port 8000
```

Terminal 2 — Next.js:

```bash
cd frontend
npm install
# Optional: in .env.local BACKEND_URL=http://127.0.0.1:8000 setzen
npm run dev
```

Öffne http://127.0.0.1:3000.

## Umgebungsvariablen und Sicherheit

Backend-Variablen sind in `backend/.env.example` dokumentiert. Echte Zugangsdaten niemals committen. Für Produktion `COOKIE_SECURE=true`, ein langes zufälliges `COOKIE_SECRET`, HTTPS und `SPOTIFY_REDIRECT_URI` mit der öffentlichen HTTPS-Callback-URL setzen.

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
