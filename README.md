# Spotify Account Generator

Kullanıcının kendi belirlediği kullanıcı adı, şifre ve e-posta uzantısıyla e-posta adresi metni hazırlayan; bilgileri şifreli yerel kasada saklayan Python masaüstü uygulaması.

> **Önemli:** Uygulama yalnızca e-posta adresi metnini biçimlendirir; o uzantıda posta kutusu açmaz, e-posta teslimatı veya adres sahipliği doğrulaması yapmaz. Spotify üyeliğini ve mevcut hesap girişini uygulama içinde otomatikleştirmez. İlgili işlemler Spotify'ın resmî sayfalarında kullanıcı tarafından tamamlanır.

## Özellikler

- Kullanıcı tarafından belirlenen kullanıcı adı.
- Kullanıcı tarafından belirlenen şifre (en az 8 karakter).
- Kullanıcı tarafından girilen e-posta uzantısıyla adres metni hazırlama (ör. `gmail.com`, `outlook.com`).
- Bilgileri ana parola korumalı, Fernet ile şifrelenmiş SQLite kasasında saklama.
- Kayıtları listeleme, silme ve CSV dışa aktarma.
- Kullanıcı adı, e-posta ve şifreyi panoya kopyalama; şifreyi göster/gizle.
- Spotify resmî üyelik ve giriş sayfalarını ayrı düğmelerle açma.
- Spotify özel API'si, kayıt otomasyonu veya doğrulama atlatma içermez.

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
2. Kullanıcı adınızı, kendi şifrenizi ve e-posta uzantınızı girin.
3. **Prepare email** ile `kullanıcıadı@uzantı` biçimindeki adres metnini hazırlayın.
4. **Save to encrypted vault** ile bilgileri şifreli kasaya kaydedin.
5. İsterseniz kayıtları CSV olarak dışa aktarın. CSV şifrelenmez; dışa aktarılan dosyayı güvenli tutun.
6. **Spotify signup** veya **Spotify login** düğmesiyle resmî sayfayı açın ve işlemi Spotify üzerinde tamamlayın.

## Veri ve güvenlik

- Kasa: `data/vault.sqlite3`
- Kasa kayıtları Fernet ile şifrelenir. Anahtar PBKDF2-HMAC-SHA256 (600.000 yineleme) ile türetilir.
- Ana parola saklanmaz; unutulursa kayıtlar kurtarılamaz.
- CSV dışa aktarımı şifrelenmemiştir ve parolaları içerir.
- E-posta uzantısının gerçek ve size ait bir posta kutusu olduğundan emin olun. Uygulama e-posta hesabı oluşturmaz.

## Testler

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Lisans

MIT
