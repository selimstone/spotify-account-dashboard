# Spotify Account Dashboard

Mevcut Spotify hesabına güvenli şekilde bağlanıp hesap bilgilerini ve çalma listelerini görüntülemek için geliştirilmiş tam yığın web uygulaması.

[English](README.md) · [Deutsch](README.de.md) · **Türkçe**

Arayüz Next.js ve Tailwind CSS; API ise Python FastAPI kullanır. Kimlik doğrulama Spotify OAuth 2.0 Authorization Code with PKCE ile yapılır. Token'lar sunucu tarafında tutulur ve tarayıcı oturumu HttpOnly cookie ile korunur.

## Özellikler

- PKCE ile Spotify kimlik doğrulaması
- Profil fotoğrafı, takipçi sayısı ve hesap türü
- Kapak görseli, sahibi ve parça sayısıyla çalma listeleri
- Spotify profil URL'si doğrulaması
- API sağlık/durum uç noktaları, girdi doğrulaması ve kullanıcı dostu hatalar
- Masaüstü ve mobil uyumlu arayüz

## Teknoloji yığını

Next.js, React, TypeScript, Tailwind CSS, Python, FastAPI ve Spotify Web API.

## Mimari ve veri akışı

```mermaid
sequenceDiagram
    actor User as Kullanıcı
    participant Browser as Next.js tarayıcı arayüzü
    participant API as FastAPI backend
    participant Spotify as Spotify Web API
    User->>Browser: Panoyu açar ve Spotify bağlantısını başlatır
    Browser->>Spotify: PKCE yetkilendirme isteği
    Spotify-->>Browser: Yetkilendirme kodu
    Browser->>API: Kod, state ve verifier ile callback
    API->>Spotify: Kodu token ile değiştirir
    Spotify-->>API: Access ve refresh token'ları
    API-->>Browser: HttpOnly session cookie
    Browser->>API: Profil ve çalma listesi isteği
    API->>Spotify: Yetkili hesap verisi istekleri
    Spotify-->>API: Profil ve çalma listesi verileri
    API-->>Browser: Doğrulanmış pano verileri
    Browser-->>User: Hesap panosunu gösterir
```

Backend OAuth state ve PKCE verifier değerlerini doğrular, Spotify token'larını sunucu tarafındaki session store'da tutar ve tarayıcıya HttpOnly cookie verir. Bellek içi session store yalnızca yerel veya tek sunuculu kullanım içindir; yatay ölçekleme ya da çok instance'lı prodüksiyon için Redis veya veritabanı tabanlı store kullanın.

## Gereksinimler

- Python 3.11+
- Node.js 20+
- Spotify Developer uygulaması Client ID'si

## Projeyi alma

```bash
git clone https://github.com/selimstone/spotify-account-dashboard.git
cd spotify-account-dashboard
```

## Spotify yapılandırması

Spotify Developer Dashboard'a şu Redirect URI'yi aynen ekleyin:

`http://127.0.0.1:3000/api/auth/callback`

Kapsamlar: `user-read-private`, `user-read-email`, `playlist-read-private`, `playlist-read-collaborative`.

## Yerelde çalıştırma

Terminal 1 — Python API:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# .env.example dosyasını .env olarak kopyalayın; SPOTIFY_CLIENT_ID ve COOKIE_SECRET ayarlayın.
uvicorn main:app --reload --port 8000
```

Terminal 2 — Next.js:

```bash
cd frontend
npm install
# İsteğe bağlı: .env.local içinde BACKEND_URL=http://127.0.0.1:8000
npm run dev
```

http://127.0.0.1:3000 adresini açın.

## Ortam ve güvenlik

Backend değişkenleri `backend/.env.example` dosyasında belgelenmiştir. Gerçek kimlik bilgilerini Git'e eklemeyin. Prodüksiyonda `COOKIE_SECURE=true`, uzun ve rastgele `COOKIE_SECRET`, HTTPS ve herkese açık HTTPS callback URL'si için `SPOTIFY_REDIRECT_URI` ayarlayın.

## Testler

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
