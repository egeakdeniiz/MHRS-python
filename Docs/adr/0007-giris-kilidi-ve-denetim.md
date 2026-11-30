# ADR-0007: Hatalı giriş kilidi ve denetim (audit) kaydı

- **Durum:** Kabul edildi

## Bağlam
T.C. kimlik numarasıyla giriş yapılan bir sistemde kaba kuvvet (brute force) denemelerinin engellenmesi ve kritik işlemlerin kimin tarafından yapıldığının izlenmesi gerekir.

## Karar
- Kritik işlemler `DenetimKaydi` tablosuna yazılır: giriş, başarısız giriş, randevu oluşturma, iptal, değişiklik, izin, plan ve kural değişiklikleri. Kayıt kullanıcı, işlem, nesne, IP ve zaman bilgisini içerir.
- Son 15 dakikada 5 başarısız giriş yapan kullanıcı adı 15 dakika kilitlenir (`GIRIS_MAKS_DENEME`, `GIRIS_KILIT_DAKIKA`). Kilit ayrı bir tablo yerine denetim kayıtlarından hesaplanır. Web ve mobil girişi aynı kuralı kullanır.
- API'de ek olarak hız sınırı vardır (anonim 60/dk, kullanıcı 300/dk).
- Hekim ve yönetici ekranlarında T.C. kimlik numarası maskelenir.

## Sonuçlar
- ➕ Tek bir kayıt hem güvenlik hem izlenebilirlik için kullanılır.
- ➖ Denetim tablosu zamanla büyür. Arşivleme ileride planlanmalıdır.
