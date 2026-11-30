# MHRS Benzeri Merkezi Randevu Sistemi (Grup 3)

Vatandaşların il, ilçe, hastane, klinik ve hekim seçerek çevrim içi randevu alabildiği; hastane ve hekim
takvimlerinin merkezi olarak yönetildiği, mobil uyumlu web uygulaması ve REST API.
Sistem bağımsız test ortamında, **sentetik verilerle** çalışır; gerçek MHRS, e-Nabız veya e-Devlet
entegrasyonu yoktur.

> Örnek veride hastane adları gerçekçilik için gerçek kamu hastanelerinden alınmıştır. Hekim, vatandaş,
> T.C. Kimlik No ve randevu verilerinin tamamı sentetiktir; bu hastanelerle hiçbir bağlantısı yoktur.

## Teknolojiler

| Katman | Teknoloji |
|---|---|
| Backend | Python 3.10+, Django 5, Django REST Framework |
| Veritabanı | SQLite (geliştirme), PostgreSQL (opsiyonel, ortam değişkeniyle) |
| Arayüz | Django şablonları, Bootstrap 5 (mobil uyumlu), Chart.js |
| API dokümantasyonu | drf-spectacular (OpenAPI 3, Swagger UI, ReDoc) |
| Dışa aktarım | CSV, Excel (openpyxl) |

## En hızlı başlangıç (Windows)

1. Python 3.10+ kurulu olsun (kurulumda "Add python.exe to PATH" işaretli).
2. Proje klasöründe **`baslat.bat`** dosyasına çift tıklayın. İlk çalıştırmada sanal ortamı, paketleri,
   veritabanını ve örnek veriyi kendisi kurar (birkaç dakika), sonra siteyi açar: <http://127.0.0.1:8000>
   Siyah pencere açık kaldığı sürece bilgisayar uykuya geçmez (`uyku_engelle.ps1`); pencere kapanınca
   her şey normale döner, kalıcı bir ayar değişmez.
3. Giriş: `admin` / `Admin123!`, `yonetici1` / `Yonetici123!`, `hekim3` / `Hekim123!`, `25881399814` / `Vatandas123!`

Mac / Linux: `bash baslat.sh`. Mobil uygulama için aşağıdaki "Mobil uygulama" bölümüne bakın.

## Hızlı kurulum

```bash
# 1) Sanal ortam
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate

# 2) Bağımlılıklar
pip install -r requirements.txt

# 3) Veritabanı
python manage.py makemigrations accounts merkez randevu
python manage.py migrate

# 4) Örnek veri: il/ilçe/hastane/klinik veri/il_ilce_hastane.sql dosyasından (SQL ile) yüklenir,
#    ardından ~750 sentetik hekim, 80 sentetik vatandaş ve randevular üretilir
python manage.py ornek_veri_yukle

# 5) Çalıştır
python manage.py runserver
```

Tarayıcıda: <http://127.0.0.1:8000>  ·  API dokümantasyonu: <http://127.0.0.1:8000/api/docs/>

Windows için `kurulum.bat`, Linux/Mac için `kurulum.sh` yukarıdaki adımları tek seferde yapar.

### İl / ilçe / hastane verisi (SQL)

İl, ilçe, hastane ve klinik referans verisi `veri/il_ilce_hastane.sql` dosyasında, standart SQL `INSERT`
komutları olarak tutulur (SQLite ve PostgreSQL uyumlu). Gerçek MHRS'nin açık bir veritabanı veya API'si
olmadığı ve proje tanımında gerçek MHRS entegrasyonu kapsam dışı olduğu için hastane adları kamuya açık
kaynaklardan derlenip bu dosyaya yazılmıştır.

- `ornek_veri_yukle` bu dosyayı otomatik çalıştırır.
- Yalnızca referans veriyi yüklemek için: `python manage.py sql_veri_yukle` (boş veritabanında).
- Başka bir dosya için: `python manage.py sql_veri_yukle --dosya yol/dosya.sql`
- Yeni hastane eklemek için dosyaya aynı kalıpta bir `INSERT` satırı ekleyip `ornek_veri_yukle --sifirla` çalıştırın.

### Örnek hesaplar

`ornek_veri_yukle` komutu sonunda giriş bilgilerini ekrana yazar.

| Rol | Kullanıcı adı | Şifre |
|---|---|---|
| Sistem yöneticisi | `admin` | `Admin123!` |
| Hastane yöneticisi | `yonetici1` … `yonetici58` | `Yonetici123!` |
| Hekim (Dahiliye, Göztepe – izinli günü var) | `hekim1` | `Hekim123!` |
| Hekim (Dermatoloji, Göztepe – bekleme listesi senaryosu) | `hekim3` | `Hekim123!` |
| Hekim (Kardiyoloji, Haydarpaşa + cuma Sadi Konuk) | `hekim24` | `Hekim123!` |
| Hekim (Nöroloji, Hacettepe) | `hekim98` | `Hekim123!` |
| Hekim (Plastik, Rekonstrüktif ve Estetik Cerrahi, Bakırköy Dr. Sadi Konuk – hayali hekim Doç. Dr. Ertuğrul Kıraç) | `ertugrul.kirac` | `Hekim123!` |
| Vatandaş | `25881399814` (diğerleri: `19114170790`, `91518844774`, `86169871668`) | `Vatandas123!` |

## Mobil uygulama (Expo)

Aynı sistem hem web sitesi hem de telefon uygulaması olarak kullanılabilir. Uygulama `mobil_kaynak/`
klasöründedir (React Native + Expo) ve Django'daki REST API'yi kullanır; web sitesi değişmeden çalışır.

| Rol | Uygulamada (yerel ekran) | Uygulama içinde web paneli |
|---|---|---|
| Vatandaş | Randevu ara/al, randevularım (onay, değiştir, iptal), bekleme listesi, bildirimler, profil | Şifre değiştir |
| Hekim | Günlük takvim, "Geldi / Gelmedi" girişi, bildirimler | Haftalık takvim |
| Hastane yöneticisi | Özet göstergeler, hastane randevuları ve iptal | Klinik, hekim, plan, izin, tatil, raporlar |
| Sistem yöneticisi | Tüm sistem göstergeleri | Sistem paneli, kurallar, yönetici, denetim, veri yönetimi |

Yönetim sayfaları uygulama içinde, **oturum açık** olarak açılır: uygulama API'den 60 saniye geçerli, tek
kullanımlık bir kod alır (`POST /api/auth/web-kodu/`) ve `/mobil-giris/` ile web oturumu açılır; şifre web
görünümüne verilmez. Mobil giriş (`POST /api/auth/token/`) web girişiyle aynı hatalı deneme kilidine tabidir.

Kurulum (Windows, Node.js gerekir):

1. `mobil_kur.bat` – Expo projesini (`mobil/`) oluşturur, paketleri yükler, kodu kopyalar (bir kez).
2. `baslat.bat` – Django'yu `0.0.0.0:8000` üzerinde başlatır ve bilgisayarın IP adresini gösterir.
3. `mobil_baslat.bat` – Expo'yu başlatır; telefonda **Expo Go** ile QR kodu okutun.
4. Uygulamadaki "Sunucu adresi" alanına `http://<bilgisayar-IP>:8000` yazın (telefon ve bilgisayar aynı Wi-Fi'da).

## Testler

```bash
python manage.py test
```

Testler slot hesaplama, eş zamanlı rezervasyon çakışması, iptal ve kontenjan açılması, bekleme listesi
eşleştirmesi, hekim izni, takvim değişikliği uyarısı, muayene durumu, hatırlatma, rol bazlı yetki,
hastane veri izolasyonu, raporlama ve REST API akışlarını kapsar.

## Zamanlanmış görevler (cron)

```cron
0 * * * *     cd /proje && python manage.py hatirlatma_gonder      # yaklaşan randevu hatırlatması
*/15 * * * *  cd /proje && python manage.py bekleme_listesi_tara   # bekleme listesi eşleştirme, süre dolumu
```

Test için sistem yöneticisi panelindeki butonlarla elle de tetiklenebilir.

## Modüller ve karşılıkları

| Modül | Nerede |
|---|---|
| A. Kayıt, giriş, yetkilendirme | `accounts/` (rol alanlı kullanıcı modeli, giriş kilidi, denetim kaydı) |
| B. İl, ilçe, hastane | `merkez/models.py` (Il, Ilce, Hastane, HastaneKlinik), Django admin |
| C. Klinik ve hekim | `merkez/models.py` (Klinik, Hekim, HekimAtama), `panel/` |
| D. Çalışma takvimi ve kontenjan | `merkez/models.py` (CalismaPlani, Izin, KapaliZaman), `randevu/slotlar.py` |
| E. Randevu arama | `randevu/slotlar.py` → `bos_slotlari_bul`, `randevu/views.py` |
| F. Randevu oluşturma ve yönetimi | `randevu/services.py` (saat tutma + onay, oluştur, onayla, değiştir, iptal) |
| G. Bekleme listesi | `randevu/services.py` (`bekleme_talebi_olustur`, `bekleme_listesi_esle`, `bekleme_listesi_tara`) |
| H. Bildirim | `randevu/bildirim.py` (uygulama içi + e-posta), hatırlatma komutu |
| I. Hekim paneli | `panel/views.py` → `hekim_takvim`, `muayene_durumu` |
| J. Hastane yönetim paneli | `panel/views.py` (klinik, hekim, atama, plan, izin, kapalı saat, randevu, rapor) |
| K. Merkezi sistem yönetimi | `panel/views.py` (sistem paneli, kurallar, denetim) + Django admin |
| L. Raporlama ve analiz | `panel/raporlar.py` (grafikler, CSV/Excel) |

## Mimari özet

Katmanlı yapı: **Sunum** (Django şablonları + REST API) → **Servis** (`randevu/services.py`,
`randevu/slotlar.py`, `panel/raporlar.py`) → **Veri** (Django ORM modelleri) → **Veritabanı**.
Web görünümleri ve API aynı servis fonksiyonlarını çağırır; iş kuralları tek yerdedir.

Tasarım belgeleri:
- Diyagramlar: `docs/diyagramlar/` (use case, class, ER, bileşen/mimari, durum, sequence, slot algoritması)
- Mimari karar kayıtları: `docs/adr/` (ör. FastAPI yerine Django + DRF seçimi)
- Kontenjan algoritması: `docs/kontenjan_algoritmasi.md`
- Mimari, uygulanan ilkeler ve düzeltilen ihlaller: `docs/mimari_ilkeler.md`

### Çakışmasız rezervasyon

1. Slotlar veritabanında saklanmaz; çalışma planı, izin, tatil ve mevcut randevulardan dinamik hesaplanır.
   Vatandaş bir saat seçtiğinde saat, onay için kısa süre (varsayılan 5 dk, sistem yöneticisi panelinden
   ayarlanır) onun adına tutulur ve başkalarına dolu görünür; süre içinde onaylanmazsa otomatik serbest kalır
   (`GeciciTutma`, bkz. `docs/adr/0009-gecici-saat-tutma.md`).
2. Rezervasyon tek bir veritabanı işlemi (`transaction.atomic`) içinde yapılır; PostgreSQL'de hekim satırı
   `SELECT ... FOR UPDATE` ile kilitlenir.
3. Son güvence veritabanı kısıtıdır: `UNIQUE(hekim, tarih, baslangic_saati) WHERE durum <> 'IPTAL'`.
   Aynı slota eş zamanlı iki kayıt gelirse ikincisi `IntegrityError` alır ve kullanıcıya
   "Bu saat az önce başka bir kullanıcı tarafından alındı" mesajı gösterilir.
4. İptal edilen randevu kısıtın dışında kaldığı için slot anında yeniden açılır ve bekleme listesi
   değerlendirilir.

## Güvenlik

Rol bazlı erişim (web: dekoratörler, API: izin sınıfları), hastane yöneticisi sorgularının her zaman
`hastane=request.user.hastane` ile sınırlanması, CSRF koruması, 5 hatalı girişte 15 dakika kilit, şifre
doğrulayıcıları, oturum süresi sınırı, API hız sınırlaması, T.C. Kimlik No algoritma kontrolü, hekim ve yönetici
ekranlarında kimlik numarası maskeleme, açık yönlendirme (open redirect) kontrolü ve değiştirilemez denetim
kayıtları.

## Klasör yapısı

```
config/      Django ayarları ve ana URL'ler
accounts/    Kullanıcı, rol, giriş, denetim kaydı
merkez/      İl/ilçe/hastane/klinik/hekim, takvim, merkezi kurallar, örnek veri komutu
randevu/     Randevu, bekleme listesi, bildirim, slot algoritması, iş kuralları
panel/       Hekim, hastane yönetimi ve sistem yönetimi ekranları, raporlar
api/         REST API (serializer, view, izin sınıfları)
templates/   HTML şablonları    static/  CSS ve JS
```
