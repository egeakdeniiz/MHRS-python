# ADR-0002: Randevu slotlarının (kontenjanın) veritabanında saklanmayıp dinamik hesaplanması

- **Durum:** Kabul edildi

## Bağlam
Hekimin kontenjanı birçok kaynaktan etkilenir:
- haftalık çalışma planı
- mola
- muayene süresi
- günlük kapasite
- izinler
- resmi tatiller ve hastane/klinik kapalı saatleri
- mevcut randevular

Slotları önceden üretip tabloya yazmak mümkün. Ancak bu durumda her plan, izin veya tatil değişikliğinde tablonun yeniden üretilmesi gerekir. Aksi halde gerçekte olmayan "hayalet slotlar" kalır.

## Karar
Slotlar **saklanmaz**. Her sorguda `CalismaPlani`, `Izin`, `KapaliZaman` ve `Randevu` kayıtlarından `randevu/slotlar.py` içinde hesaplanır (bkz. `docs/kontenjan_algoritmasi.md`). Veritabanında yalnızca **alınmış randevular** tutulur.

## Sonuçlar
- ➕ Takvim değişiklikleri anında yansır. Tutarsız slot kalmaz.
- ➕ Depolama küçük kalır. Gün sayısı × hekim × slot kadar satır üretilmez.
- ➖ Her sorguda hesaplama yapılır. İzinler, kapalı saatler ve dolu slotlar **tek sorguda** önceden çekilip küme/sözlüğe konarak maliyet düşürülür.
- ➖ Arama aralığı merkezi kuraldaki ileri tarih limitiyle (varsayılan 15 gün) sınırlanır.
