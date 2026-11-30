# ADR-0001: Web çatısı olarak FastAPI yerine Django + Django REST Framework

- **Durum:** Kabul edildi
- **Tarih:** 2026-11
- **Karar veren:** Grup 3

## Bağlam
Proje planında REST servisleri için FastAPI düşünülmüştü. Ancak sistem yalnızca bir API değil:
- Dört rol için (vatandaş, hekim, hastane yöneticisi, sistem yöneticisi) **sunucu tarafında üretilen web arayüzü** gerekiyor.
- **Rol bazlı yetkilendirme** ve oturum yönetimi gerekiyor.
- Hastane yöneticisi kendi hastanesinin verisini görmeli (**veri izolasyonu**).
- Kayıtları yönetmek için bir **yönetim paneli** gerekiyor.
- **İlişkisel modeller ve migration** gerekiyor: il → ilçe → hastane → klinik → hekim → çalışma planı → randevu.
- **Denetim kaydı** gerekiyor.
- Proje kısa sürede, küçük bir ekiple teslim edilecek.

## Değerlendirilen seçenekler
| Ölçüt | FastAPI | Django + DRF |
|---|---|---|
| REST API | Çok iyi, otomatik OpenAPI | Çok iyi; OpenAPI drf-spectacular ile |
| Web arayüzü (şablonlar, formlar) | Ayrıca kurulmalı (Jinja2, form doğrulama) | Hazır (şablon motoru, Form/ModelForm) |
| ORM ve migration | Ayrı seçilmeli (SQLAlchemy + Alembic) | Hazır (Django ORM + migrations) |
| Kimlik doğrulama, oturum, CSRF | Elle kurulmalı | Hazır |
| Yönetim paneli | Yok | Hazır (`/admin`) |
| Asenkron performans | Güçlü | Bu ölçek için yeterli |
| Öğrenme ve geliştirme süresi | API için kısa; tam sistem için uzun | Tam sistem için kısa |

## Karar
**Django 5 + Django REST Framework** kullanılır.
- Web arayüzü ve REST API **tek projede** aynı modelleri, servis katmanını (`randevu/services.py`) ve yetki kurallarını paylaşır.
- API belgeleri drf-spectacular ile `/api/docs/` adresinde (Swagger) otomatik üretilir. Bu, FastAPI'nin otomatik dokümantasyon avantajını karşılar.

## Sonuçlar
- ➕ İş kuralları tek yerde (servis katmanı) tutulur. Web ve mobil/REST istemcileri aynı kuralı kullanır, kural tekrarı olmaz.
- ➕ Admin paneli, oturum ve CSRF koruması, form doğrulama ve migration hazır gelir. Geliştirme süresi kısalır.
- ➕ ORM sayesinde veritabanı değişikliği yalnızca ayardır (bkz. ADR-0008).
- ➖ FastAPI'ye göre asenkron istek performansı daha düşüktür. Bu proje ölçeğinde darboğaz değildir.
- ➖ DRF serializer katmanı FastAPI/Pydantic modellerine göre biraz daha fazla kod ister.
- Gerekirse ileride yüksek trafikli salt-okunur uçlar (ör. boş slot sorgusu) ayrı bir servise taşınabilir. Servis katmanı buna uygun ayrılmıştır.
