# Mimari, İlkeler ve Düzeltilen İhlaller

## Kullanılan mimari: katmanlı + modüler (Django uygulamaları)

| Katman | Sorumluluk | Nerede |
|---|---|---|
| İstemci | Web tarayıcı (mobil uyumlu), Expo mobil uygulaması | `templates/`, `static/`, `mobil_kaynak/` |
| Sunum | Web görünümleri, REST API, yetki kontrolü | `*/views.py`, `api/`, `accounts/yetki.py`, `api/permissions.py` |
| Servis (iş kuralları) | Randevu, slot, geçici tutma, bekleme listesi, takvim, bildirim, rapor | `randevu/services.py`, `randevu/slotlar.py`, `randevu/bildirim.py`, `panel/raporlar.py` |
| Veri | Modeller, kısıtlar, migration | `*/models.py`, `*/migrations/` |

Modüller (Django uygulamaları): `accounts` (kullanıcı, yetki, güvenlik, denetim), `merkez` (il/ilçe/hastane/klinik/hekim/takvim/kurallar), `randevu` (randevu, slot, bekleme, bildirim), `panel` (hekim, hastane, sistem panelleri, raporlar), `api` (REST).

Bağımlılık yönü tek yöndür: **sunum → servis → veri**. Görünümler ve API iş kuralı içermez, servis fonksiyonlarını çağırır.

## Neden bu mimari?

1. **İş kuralları tek yerde:** Web, REST API ve mobil uygulama aynı servis fonksiyonlarını kullanır. Bir kural (ör. aynı klinikte tek aktif randevu) bir kez yazılır, her istemcide aynı çalışır.
2. **Test edilebilirlik:** Kurallar arayüzden bağımsız olduğu için doğrudan servis fonksiyonları üzerinden test edilir (80 otomatik test).
3. **Değiştirilebilirlik:** Mobil uygulama, sunum katmanına yeni bir istemci olarak eklendi; servis ve veri katmanı değişmedi. Veritabanı ORM sayesinde ayarla değişebilir (SQLite → PostgreSQL / MSSQL).
4. **Proje ölçeğine uygunluk:** Mikroservis mimarisi bu ölçek için gereksiz karmaşıklık (ağ çağrıları, dağıtık işlem) getirirdi; tek katmanlı yapı ise kuralları görünümlere dağıtırdı. Katmanlı modüler monolit ikisinin ortasıdır.
5. **Django + DRF seçimi:** Web arayüzü, yetki, oturum, admin paneli ve ORM hazır gelir; REST API aynı projede (ADR-0001).

## Uyguladığımız ilkeler

- **Sorumlulukların ayrılması (SoC):** sunum, iş kuralı ve veri ayrı katmanlarda.
- **Tek sorumluluk (SRP):** her modül tek bir alanı yönetir (ör. `accounts/guvenlik.py` yalnızca giriş kilidi).
- **DRY / tek doğruluk kaynağı:** her iş kuralı tek fonksiyonda; yetki matrisi tek listede (`YETKI_MATRISI`).
- **Veritabanında son güvence:** çakışma önleme uygulama kontrolüne değil, veritabanı tekillik kısıtına dayanır.
- **En az yetki ve veri izolasyonu:** her sorgu rol ve hastane ile sınırlanır.
- **Kararların belgelenmesi:** önemli kararlar `docs/adr/` altında ADR olarak tutulur.

## Tespit edilen ihlaller ve düzeltmeler

| # | Sorun | İhlal edilen ilke | Düzeltme |
|---|---|---|---|
| 1 | Randevu kuralları (aktif randevu sınırı, gelmeme cezası) hem randevu oluşturmada hem saat tutmada ayrı ayrı yazılmıştı | DRY | Tek fonksiyona taşındı: `_kural_kontrolu`; değişiklik kontrolleri de `_degisiklik_kontrolu` |
| 2 | Hatalı giriş kilidi web formunda ve API'de ayrı uygulanıyordu; sonra ortak fonksiyon `accounts/mobil.py` içinde kaldı | DRY, SoC | Tek kural `accounts/guvenlik.py` modülüne taşındı; web ve API oradan kullanıyor |
| 3 | API'de oturum ve token kimlik doğrulaması karışıyordu; mobilde oturum çerezi varken POST istekleri "CSRF token missing" hatası veriyordu | SoC (web ve API kimlik doğrulamasının ayrılması) | Token kimlik doğrulaması öne alındı, token ve kayıt uçlarında oturum kapatıldı, mobil istemci çerez göndermiyor; testle doğrulandı |
| 4 | Onay ekranındayken seçilen saat başkası tarafından alınabiliyordu (kullanıcıya gösterilen ile veritabanı tutarsız) | Tutarlılık | 5 dakikalık geçici tutma (ADR-0009) |
| 5 | Örnek veri yükleyicide tek rastgele sayı üreticisi kullanılıyordu; hastane veya hekim eklenince tüm giriş bilgileri değişiyordu | Gevşek bağlılık | Vatandaşlar ve yeni hekim ayrı tohumlu üreticiden; giriş bilgileri artık sabit |
| 6 | Şablonda iş verisi doğrudan CSS'e yazılıyordu (`width: {{ oran }}%`); Türkçe ondalık virgül yüzünden çubuklar bozuluyordu | Sunumun veriden ayrılması | Değer `data-oran` özniteliğiyle verilip ayrı betikle uygulanıyor |
| 7 | Statik analizde (ruff) 5 dosyada kullanılmayan import bulundu | Ölü kod / temiz kod | Temizlendi; `ruff check` hatasız |

## Bilinen sınırlar ve sonraki adımlar

- `randevu/services.py` randevu, bekleme listesi, takvim ve hatırlatma kurallarını bir arada tutuyor (~500 satır). Büyürse alt modüllere ayrılmalı (SRP).
- SQLite satır kilidi desteklemez; eş zamanlılık koruması tekillik kısıtına dayanır. Üretimde PostgreSQL önerilir (ADR-0008).
