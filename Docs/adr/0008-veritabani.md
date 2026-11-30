# ADR-0008: Veritabanı seçimi — geliştirmede SQLite, ORM ile taşınabilirlik

- **Durum:** Kabul edildi

## Bağlam
Projeyi değerlendirecek kişinin ek kurulum yapmadan çalıştırabilmesi isteniyor. Üretim benzeri ortamda ise sunucu tabanlı bir veritabanı gerekir.

## Karar
- Varsayılan veritabanı **SQLite**'tır, kurulum gerektirmez.
- `POSTGRES_DB` ortam değişkeni verilirse PostgreSQL kullanılır.
- Tüm veri erişimi Django ORM üzerinden yapılır. Bu sayede MSSQL gibi başka bir veritabanına geçiş yalnızca ayar ve uygun sürücü (ör. `mssql-django`) değişikliğidir.

## Sonuçlar
- ➕ `baslat.bat` ile tek tıkta çalışır. Testler her ortamda aynı şekilde koşar.
- ➖ SQLite'ta satır kilidi yoktur. Eş zamanlılık koruması tekillik kısıtına dayanır (bkz. ADR-0003).
