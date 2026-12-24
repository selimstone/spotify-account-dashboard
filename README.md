# Spotify Account Generator

Python ile geliştirilmiş, yerel çalışan bir masaüstü demo uygulamasıdır. Rastgele test e-posta metni, güçlü parola ve görünen ad üretir; bilgileri şifreli yerel kasada saklar.

> **Önemli:** E-posta adresleri rastgele oluşturulan `.invalid` uzantısını kullanır. Bu uzantı özellikle gerçek e-posta teslimatı için geçersiz ayrılmıştır. Üretilen adresler gelen kutusu değildir; Spotify'a kayıt olmak, oturum açmak veya e-posta doğrulaması almak için kullanılamaz. Uygulama Spotify hesabı oluşturmaz ve Spotify'ın kayıt/oturum açma kontrollerini aşmaz.

## Özellikler

- Tek tıkla rastgele, açıkça test amaçlı e-posta metni üretimi.
- Büyük/küçük harf, rakam ve sembol içeren güçlü parola üretimi.
- Rastgele görünen ad üretimi.
- Ana parola korumalı, şifrelenmiş SQLite kasa.
- Panoya kopyalama ve parolayı göster/gizle.
- Kayıtları listeleme, silme ve CSV dışa aktarma.
- Spotify ana sayfasını açma.
- Hesap otomasyonu, özel Spotify API'si veya doğrulama atlatma içermez.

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

1. İlk açılışta en az 10 karakterli bir ana parola oluşturun.
2. **Generate details** düğmesiyle demo e-posta metni, parola ve görünen ad üretin.
3. İsterseniz **Save to encrypted vault** ile şifreli kasaya kaydedin.
4. E-posta ve parolayı kopyalayabilir, parolayı görüntüleyebilir, kayıtları silebilir veya CSV dışa aktarabilirsiniz.
5. **Open Spotify website** Spotify'ın genel web sitesini açar. Üretilen `.invalid` adres gerçek kayıt için uygun değildir.

## Veri ve güvenlik

- Kasa: `data/vault.sqlite3`
- Kasa kayıtları Fernet ile şifrelenir. Anahtar PBKDF2-HMAC-SHA256 (600.000 yineleme) ile türetilir.
- Ana parola saklanmaz; unutulursa kayıtlar kurtarılamaz.
- CSV dışa aktarımı şifrelenmemiştir ve parolaları içerir. Dosyayı güvenli tutun.
- Uygulama demo veri üretimi sırasında ağa bağlanmaz.

## Testler

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Lisans

MIT
