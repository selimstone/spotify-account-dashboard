# Spotify Account Generator

Kullanıcının kendi belirlediği kullanıcı adı, şifre ve özel e-posta alan adıyla adres hazırlayan ve alan adının MX kaydını kontrol eden; bilgileri şifreli yerel kasada saklayan Python masaüstü uygulaması.

> **Önemli:** Uygulama özel alan adı için MX kaydı kontrolü yapar; alan adı satın almaz, posta kutusu/catch-all oluşturmaz ve tekil adresin gerçekten teslim alacağını garanti etmez. `ornek@ornekalanadi.com` adresinin çalışması için alan adının size ait olması ve e-posta yönlendirmesi/hosting hizmetinin yapılandırılmış olması gerekir. Spotify üyeliğini ve mevcut hesap girişini uygulama içinde otomatikleştirmez. İlgili işlemler Spotify'ın resmî sayfalarında kullanıcı tarafından tamamlanır.

## Özellikler

- Kullanıcı tarafından belirlenen kullanıcı adı.
- Kullanıcı tarafından belirlenen şifre (en az 8 karakter).
- Kullanıcı tarafından girilen özel alan adıyla adres hazırlama (ör. `kullanici@ornekalanadi.com`).
- Alan adının DNS MX kaydını kontrol ederek e-posta sunucusu tanımlı olup olmadığını gösterme.
- Bilgileri ana parola korumalı, Fernet ile şifrelenmiş SQLite kasasında saklama.
- Kayıtları listeleme, silme ve CSV dışa aktarma.
- Kullanıcı adı, e-posta ve şifreyi panoya kopyalama; şifreyi göster/gizle.
- Spotify Authorization Code with PKCE akışıyla tarayıcıdan yetkilendirme ve /v1/me profil kontrolü.
- Spotify özel API'si, otomatik hesap oluşturma veya doğrulama atlatma içermez. Çoklu iş parçacığı yalnızca yerel kayıt bilgisi üretir; Spotify'a hesap oluşturma isteği göndermez. Spotify parolası uygulamaya girilmez; OAuth belirteçleri şifreli kasada saklanır.

## Gereksinimler

- Python 3.11+
- Windows 10/11, macOS veya Linux

## Windows kurulumu

PowerShell'de:

```powershell
git clone https://github.com/selimstone/spotify-account-generator.git
cd spotify-account-generator
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

PowerShell etkinleştirme izni vermezse:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Spotify OAuth yapılandırması

Spotify Developer Dashboard > App Settings bölümünde Redirect URI olarak `http://127.0.0.1:8888/callback` ekleyin. Client ID uygulamada yapılandırılmıştır. Masaüstü uygulaması Authorization Code with PKCE kullanır; Client Secret gerekmez. Spotify hesabı ve Developer Dashboard erişim kuralları Spotify tarafından yönetilir.

## macOS / Linux

```bash
git clone https://github.com/selimstone/spotify-account-generator.git
cd spotify-account-generator
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

## Kullanım

1. İlk açılışta en az 10 karakterli kasa ana parolası oluşturun.
2. Kendi alan adınızı (ör. `ornekalanadi.com`), kullanıcı adınızı ve şifrenizi girin.
3. **Alan adını kontrol et** ile MX kaydını kontrol edin. MX kaydı yoksa alan adınızın DNS/e-posta yönlendirmesini yapılandırın.
4. **Prepare email** ile `kullanıcıadı@ornekalanadi.com` adresini hazırlayın.
5. **Save to encrypted vault** ile bilgileri şifreli kasaya kaydedin.
6. İsterseniz kayıtları CSV olarak dışa aktarın. CSV şifrelenmez; dışa aktarılan dosyayı güvenli tutun.
7. **Spotify ile güvenli giriş** düğmesine basın. Spotify tarayıcı ekranında hesabınıza giriş yapıp erişimi onaylayın. Uygulama callback state değerini doğrular, PKCE kodunu belirtece çevirir ve /v1/me ile profili kontrol eder.

## TXT çıktısı ve veri güvenliği

- Üretilen kayıtlar proje klasöründeki `Accounts/` dizinine otomatik olarak TXT biçiminde yazılır; her satır `email:password` biçimindedir.
- TXT dosyası şifrelenmez. Dosyayı güvenli saklayın ve paylaşmayın.
- Kullanıcı adı, parola ve görünen ad yerel olarak üretilir. E-posta adresi yalnızca metin olarak hazırlanır; gerçek posta kutusu ve e-posta teslimatı alan adı sağlayıcınızın yapılandırmasına bağlıdır.
- Spotify üyeliği Spotify'ın resmî kayıt sayfasında kullanıcı tarafından tamamlanır. Uygulama özel kayıt uç noktalarını kullanmaz.

## Veri ve güvenlik

- Kasa: `data/vault.sqlite3`
- Kasa kayıtları Fernet ile şifrelenir. Anahtar PBKDF2-HMAC-SHA256 (600.000 yineleme) ile türetilir.
- Ana parola saklanmaz; unutulursa kayıtlar kurtarılamaz.
- CSV dışa aktarımı şifrelenmemiştir ve parolaları içerir.
- Özel alan adının size ait olması, MX kaydının doğru yapılandırılması ve kullandığınız posta hizmetinin seçtiğiniz adresi (veya catch-all) kabul etmesi gerekir. MX kaydı bulunması, Spotify doğrulama e-postasının kesin teslim edileceği anlamına gelmez. Uygulama alan adı veya posta kutusu satın almaz/oluşturmaz.

## Testler

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Lisans

MIT
