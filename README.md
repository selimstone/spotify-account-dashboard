# Spotify Account Generator

Spotify kayıt işlemi için kişisel bilgileri hazırlayan, çevrimdışı çalışan bir masaüstü yardımcı uygulamasıdır. **Spotify hesabı otomatik oluşturmaz.** Spotify'ın özel API'lerini kullanmaz, CAPTCHA veya e-posta doğrulamasını atlatmaz. Kayıt işlemini Spotify'ın resmî web sitesinde kendiniz tamamlarsınız.

## Özellikler

- `@ornek.com` veya `ornek.com` biçiminde girdiğin uzantıyla rastgele kullanıcı adı/e-posta adresi hazırlar.
- Büyük/küçük harf, rakam ve sembol içeren güçlü parola üretir.
- Görünen ad (display name) önerir.
- Bilgileri ana parola ile korunan, yerel ve şifreli kasada saklar.
- Parolayı arayüzde gösterip gizleyebilir; e-posta ve parolayı panoya kopyalayabilir.
- Kasa kilitlenebilir; uygulama kapanırken kasa otomatik kilitlenir.
- Kayıtları silebilir ve isteğe bağlı olarak CSV dışa aktarabilirsiniz.
- Spotify'ın resmî kayıt sayfasını açar.
- Hesap, bulut servisi, API anahtarı veya telemetri gerektirmez.

## Gereksinimler

- Python 3.11 veya üzeri
- Windows 10/11, macOS veya Linux
- Paket kurulumu için internet bağlantısı

## Windows kurulumu

PowerShell'i açın ve komutları sırayla çalıştırın:

```powershell
git clone https://github.com/selimstone/spotify-account-generator.git
cd spotify-account-generator
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

PowerShell sanal ortamı etkinleştirmeyi engellerse yalnızca o terminal oturumu için şu komutu çalıştırıp etkinleştirmeyi yeniden deneyin:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Python Launcher kurulu değilse Python 3.11+ kurup `py` yerine `python` komutunu kullanabilirsiniz.

## macOS / Linux kurulumu

```bash
git clone https://github.com/selimstone/spotify-account-generator.git
cd spotify-account-generator
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Ubuntu/Debian üzerinde sanal ortam modülü eksikse önce `sudo apt install python3-venv` komutunu çalıştırın.

## Kullanım

1. İlk açılışta en az 10 karakterli bir ana parola belirleyin ve doğrulayın.
2. E-posta uzantısını `@ornek.com` veya `ornek.com` biçiminde girin. Uygulama bu uzantıya rastgele bir kullanıcı adı ekleyerek adres metni üretir. **Bu işlem gerçek bir e-posta hesabı/posta kutusu açmaz ve adresin kullanılabilir olduğunu kontrol etmez.** Uzantının sana ait olması ve oluşturulan adresin gelen kutuna yönlenmesi gerekir (ör. alan adında catch-all veya alias yönlendirmesi). Gmail/Outlook gibi servislerde rastgele bir `@gmail.com` veya `@outlook.com` adresi üretmek, o adresi oluşturmaz.
3. **Generate details** düğmesiyle e-posta, güçlü parola ve görünen ad üretin.
4. İsterseniz **Save to encrypted vault** ile bilgileri şifreli kasaya kaydedin.
5. **Open official Spotify signup** düğmesine basın, üretilen adresin gerçekten e-posta alabildiğinden emin olun ve Spotify kayıt formunu kendiniz tamamlayın.
6. Daha sonra uygulamayı açtığınızda ana parolanızla kasanın kilidini açın. **Lock vault** düğmesi kasayı yeniden kilitler.

## Güvenlik ve gizlilik

- Kasa dosyası proje klasöründeki `data/vault.sqlite3` konumunda tutulur.
- E-posta, parola ve görünen ad alanları Fernet ile şifrelenir. Şifreleme anahtarı ana paroladan PBKDF2-HMAC-SHA256 (600.000 yineleme) kullanılarak türetilir.
- Ana parola veritabanına kaydedilmez. Ana parolanızı unutursanız kasadaki kayıtlar kurtarılamaz.
- Panoya kopyalanan metin pano geçmişinde kalabilir; kullandıktan sonra panoyu temizleyin.
- CSV dışa aktarımı **şifrelenmemiş düz metindir** ve parolaları içerir. Yalnızca güvenli bir konuma kaydedin; işiniz bitince dosyayı güvenli şekilde silin.
- Uygulama, siz resmî kayıt sayfasını açmayı seçmedikçe ağa bağlanmaz.

## Testler

Geliştirme bağımlılıklarını kurup testleri çalıştırın:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Kapsam

Bu proje kişisel kayıt bilgisi hazırlama ve düzenleme aracıdır. Otomatik/toplu hesap oluşturma, özel veya belgelenmemiş Spotify uç noktaları, CAPTCHA/doğrulama atlatma ve kötüye kullanım önlemlerini aşma özellikleri bilerek sunulmaz.

## Lisans

MIT
