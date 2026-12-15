# devsecops-lab

Bilerek açık bırakılmış küçük bir Flask uygulaması ve onu adım adım koruyan bir GitHub Actions güvenlik hattı.

Bu projede amaç teoriyi okumak değil, her güvenlik kavramının gerçek bir projede nereye denk geldiğini görmek. Her adımda üç şeyi yapacaksınız: aracı çalıştırıp açığı buldurmak, açığı düzeltmek ve hattın yeşile döndüğünü görmek.

> **Uyarı:** `app.py` içinde kasıtlı güvenlik açıkları var. Uygulamayı yalnızca kendi bilgisayarınızda veya GitHub Actions içinde çalıştırın. İnternete açık bir sunucuya koymayın.

## Proje haritası

| Adım | Konu | Araç | Durum |
|---|---|---|---|
| 0 | Depoyu kurmak | git, GitHub | Hazır |
| 1 | Sır taraması | gitleaks | Hazır |
| 2 | Kod analizi (SAST) | Semgrep | Sırada |
| 3 | Bağımlılık taraması (SCA) | Trivy | Sırada |
| 4 | Container ve yapılandırma | Trivy config | Sırada |
| 5 | Dinamik test (DAST) | ZAP | Sırada |
| 6 | Hattın kendisini sağlamlaştırmak | SHA sabitleme, izinler | Sırada |

---

## Adım 0: Depoyu kurun

**Gerekenler:** Bir GitHub hesabı ve bilgisayarınızda git. Güvenlik araçlarının hepsi GitHub'ın sunucularında çalışacak, bilgisayarınıza başka bir şey kurmanız gerekmiyor.

1. GitHub'da `devsecops-lab` adında **boş** bir depo oluşturun. "Add a README" veya ".gitignore" seçeneklerini işaretlemeyin.
   - **Public** öneriyorum: Actions dakikaları public depolarda ücretsiz. İleriki adımlarda kullanacağımız "Security" sekmesindeki kod tarama özelliği de public depolarda ücretsiz. Koddaki anahtar sahte olduğu için public yapmak sorun değil.
2. Bu klasörün içinde gizli dosyaların da olduğunu kontrol edin (`ls -a` ile `.github` ve `.gitignore` görünmeli).
3. Klasörün içinde şu komutları çalıştırın (`KULLANICI_ADINIZ` kısmını değiştirin):

```bash
git init -b main
git add .
git commit -m "İlk commit"
git remote add origin https://github.com/KULLANICI_ADINIZ/devsecops-lab.git
git push -u origin main
```

**İsteğe bağlı: Uygulamayı yerelde çalıştırmak** (Python 3.9 ve 3.13 ile denendi):

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Ardından tarayıcıda `http://localhost:5000` adresini açın.

---

## Adım 1: Sır taraması (gitleaks)

### Teoride

Parola, API anahtarı ve token gibi sırlar koda yazılmaz. Koda yazılan sır, kodu görebilen herkesin eline geçer: ekip arkadaşları, depoyu klonlayan herkes, depo public ise bütün internet. Sırlar ortam değişkenlerinde veya bir sır yöneticisinde (HashiCorp Vault, AWS Secrets Manager, GitHub Secrets) tutulur.

### 1.1 Hattı çalıştırın

`git push` yaptığınız anda hat kendiliğinden çalışır.

1. GitHub'da deponuzun **Actions** sekmesine gidin.
2. "Güvenlik hattı" çalışmasının yanında kırmızı bir çarpı göreceksiniz. **Bu beklenen sonuç.**
3. Çalışmaya, ardından "Adım 1: Sır taraması (gitleaks)" işine tıklayın ve "Tüm git geçmişini tara" adımını açın.

Şuna benzer bir çıktı görmelisiniz:

```
Finding:     SECRET_KEY = "REDACTED"
Secret:      REDACTED
RuleID:      generic-api-key
Entropy:     5.000000
File:        app.py
Line:        15
Commit:      79affe45d65c791c41eafe112792798aa9f5ed1f
Fingerprint: 79affe45d65c791c41eafe112792798aa9f5ed1f:app.py:generic-api-key:15

WRN leaks found: 1
```

### 1.2 Bulguyu okuyun

| Alan | Anlamı |
|---|---|
| `RuleID` | Hangi kural yakaladı. `generic-api-key`: adında "key", "secret" veya "token" geçen bir değişkene rastgele görünen bir değer atanmış. |
| `Entropy` | Değerin ne kadar rastgele olduğu. Yüksek değer, "bu bir parola veya anahtar olabilir" demek. `"merhaba"` gibi sıradan bir kelimenin entropisi düşüktür. |
| `File` / `Line` | Sırrın bulunduğu dosya ve satır. |
| `Commit` | Sırrın hangi commit'le depoya girdiği. |
| `Fingerprint` | Bu bulgunun benzersiz kimliği. Adım 1.5'te kullanacağız. |
| `REDACTED` | Sırrın kendisi loglarda gizlendi (`--redact`). CI logları da bir sızıntı kaynağıdır. |

### 1.3 Düzeltin

`app.py` dosyasında sırrı koddan çıkarıp ortam değişkeninden okuyun.

Dosyanın başındaki import'lara şunları ekleyin:

```python
import os
import secrets
```

Şu satırı:

```python
SECRET_KEY = "sK7v..."   # (satırın devamı dosyada)
```

şununla değiştirin:

```python
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
```

Ortam değişkeni tanımlıysa onu kullanır, tanımlı değilse her açılışta rastgele bir anahtar üretir. Gerçek bir üretim ortamında anahtar yoksa uygulamanın hiç açılmaması daha güvenlidir, ama laboratuvar için bu yeterli.

```bash
git commit -am "Gizli anahtarı ortam değişkenine taşı"
git push
```

### 1.4 Hat hâlâ kırmızı. Neden?

Bu adımın asıl dersi burada.

Sırrı koddan sildiniz, ama ilk commit hâlâ depoda duruyor. `git log -p` komutunu çalıştırırsanız eski satırı görürsünüz. Depoyu klonlayan herkes de görür. Hat, tüm geçmişi taradığı için (`fetch-depth: 0`) eski commit'teki sırrı bulmaya devam ediyor.

Gerçek hayattaki kural: **Public bir depoya giden sır, ele geçmiş sayılır.** Koddan silmek sızıntıyı geri almaz.

### 1.5 Gerçek hayattaki doğru sıra

1. **Sırrı iptal edin ve yenisini üretin.** Önce bu yapılır. Gerçek bir AWS anahtarı olsaydı AWS konsolundan iptal ederdiniz. Bizim anahtarımız sahte, o yüzden bu adımı yapılmış sayıyoruz.
2. **Geçmişle ne yapacağınıza karar verin.** İki seçenek var:
   - **Geçmişi yeniden yazmak** (`git filter-repo` ve `git push --force`): Sırrı commit'lerden siler. Ancak diğer herkesin klonunu bozar. Forklarda ve önbelleklerde eski kopyalar kalabilir. Bu yüzden 1. adımın yerini tutmaz.
   - **İptal edilen sırrı istisna olarak kaydetmek:** Sır artık geçersiz olduğu için tehlike kalmamıştır. Aracı bu bulgu için susturup gerekçesini yazarsınız.

Laboratuvarda ikinci yolu kullanacağız. Proje kök dizininde `.gitleaksignore` adında bir dosya oluşturun. İçine bir gerekçe satırı ve Adım 1.2'de gördüğünüz `Fingerprint` değerini yazın. Kendi değerinizi kullanın, commit kimliği sizde farklı olacak:

```
# Anahtar iptal edildi ve yenisi ortam değişkenine taşındı (GG.AA.YYYY).
79affe45d65c791c41eafe112792798aa9f5ed1f:app.py:generic-api-key:15
```

```bash
git add .gitleaksignore
git commit -m "İptal edilen anahtarı gitleaks istisnasına ekle"
git push
```

Actions sekmesinde hat artık **yeşil** olmalı.

### 1.6 Bonus deneyler

Bunlar aracın sınırlarını görmeniz için. Her deneyden sonra değişikliği geri alın.

1. **Yeni bir sır sızdırın.** Yeni bir dosyaya `API_TOKEN = "..."` şeklinde rastgele görünen bir değer yazıp push edin. Hat yeniden kırmızıya döner. Bu sefer istisna eklemeyin, düzeltin.
2. **Aracı kandırın.** `app.py` içinde sırrı `app.config["SECRET_KEY"] = "rastgeleBirDeger123..."` şeklinde, doğrudan yazın. gitleaks bunu **yakalamaz**, çünkü kuralı bu yazım biçimini tanımıyor. Ders: araçlar yalnızca tanıdıkları kalıpları yakalar. Yeşil bir hat "sır yok" demek değildir. Kod incelemesi hâlâ gereklidir.
3. **Yanlış yapılandırmanın etkisini görün.** İş akışında `fetch-depth: 0` değerini `1` yapın ve `.gitleaksignore` dosyasını geçici olarak silin. Hat yeşile döner, çünkü yalnızca son commit indirilir ve eski sır hiç görülmez. Ders: yanlış yapılandırılmış bir güvenlik aracı, hiç olmamasından daha tehlikeli olabilir, çünkü sahte bir güven duygusu yaratır.

### 1.7 Bu adımda öğrendikleriniz

- [ ] Bir CI hattının push ile nasıl tetiklendiği
- [ ] Bir güvenlik bulgusunun alanlarını okumak (kural, dosya, satır, commit, parmak izi)
- [ ] Sırrı koddan ortam değişkenine taşımak
- [ ] Git geçmişinin kalıcı olduğu ve sızan sırrın önce iptal edilmesi gerektiği
- [ ] İstisna kaydı ile geçmişi yeniden yazmak arasındaki fark
- [ ] İndirilen bir aracı SHA-256 özetiyle doğrulamak (iş akışındaki `sha256sum -c` satırı)
- [ ] Araçların yanlış negatif verebildiği ve yapılandırmanın sonucu değiştirdiği

**Sıradaki adım:** Semgrep ile kod analizi. Uygulamada sırdan daha tehlikeli iki açık daha var. Semgrep onları satır satır gösterecek.
