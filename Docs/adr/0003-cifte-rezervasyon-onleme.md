# ADR-0003: Çifte rezervasyonun veritabanı kısıtı ve işlem (transaction) ile önlenmesi

- **Durum:** Kabul edildi

## Bağlam
Aynı slotu iki vatandaş aynı anda almaya çalışabilir. Uygulama içinde "önce kontrol et, sonra kaydet" yaklaşımı, iki istek arasında yarış durumuna (race condition) açıktır.

## Karar
Üç katmanlı koruma kullanılır:
1. `Randevu` modelinde **koşullu tekillik kısıtı** vardır: iptal edilmemiş randevular arasında `(hekim, tarih, baslangic_saati)` yalnızca bir kez bulunabilir.
2. `randevu_olustur` işlemi `transaction.atomic()` içinde çalışır ve hekim satırını `select_for_update()` ile kilitler (PostgreSQL'de eş zamanlı istekleri sıraya sokar).
3. Kayıt bir savepoint içinde yapılır. `IntegrityError` alınırsa kullanıcıya "Bu saat az önce başka bir kullanıcı tarafından alındı" mesajı döner.

## Sonuçlar
- ➕ Son karar veritabanındadır. Uygulama hatası olsa bile aynı slot iki kez verilemez.
- ➕ İptal edilen randevunun slotu kısıt dışında kaldığı için yeniden alınabilir.
- ➖ SQLite'ta satır kilidi yoktur, yazmalar zaten sırayla işlenir. Koruma tekillik kısıtıyla sağlanır.
