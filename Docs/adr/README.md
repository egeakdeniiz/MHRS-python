# Mimari Karar Kayıtları (ADR)

Her kayıt **Bağlam → Karar → Sonuçlar** yapısındadır.

| No | Karar |
|---|---|
| [0001](0001-django-drf-secimi.md) | Web çatısı olarak FastAPI yerine Django + Django REST Framework |
| [0002](0002-dinamik-slot-hesaplama.md) | Randevu slotlarının (kontenjanın) veritabanında saklanmayıp dinamik hesaplanması |
| [0003](0003-cifte-rezervasyon-onleme.md) | Çifte rezervasyonun veritabanı kısıtı ve işlem (transaction) ile önlenmesi |
| [0004](0004-kimlik-dogrulama.md) | Web için oturum, mobil/REST için token tabanlı kimlik doğrulama |
| [0005](0005-sql-ile-veri-yukleme.md) | İl / ilçe / hastane / klinik verisinin SQL dosyasından yüklenmesi |
| [0006](0006-mobil-istemci-expo.md) | Mobil uygulamanın Expo (React Native) ile yazılması |
| [0007](0007-giris-kilidi-ve-denetim.md) | Hatalı giriş kilidi ve denetim (audit) kaydı |
| [0008](0008-veritabani.md) | Veritabanı seçimi — geliştirmede SQLite, ORM ile taşınabilirlik |
| [0009](0009-gecici-saat-tutma.md) | Seçilen saatin onay için kısa süreli tutulması (geçici tutma) |
