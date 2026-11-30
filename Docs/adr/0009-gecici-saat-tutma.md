# ADR-0009: Seçilen saatin onay için kısa süreli tutulması (geçici tutma)

- **Durum:** Kabul edildi

## Bağlam
Vatandaş boş bir saat seçip onay ekranına geçtiğinde, ekrandaki bilgileri okurken aynı saati başka biri alabiliyordu. Bu durumda vatandaş "Onayla"ya bastığında "saat dolu" hatası alır. Bu kötü bir kullanıcı deneyimidir.

Saat süresiz ayrılırsa da başka bir sorun çıkar: onaylamadan sayfayı kapatan kullanıcı o saati başkalarına boşuna kapatır.

## Karar
- Saat seçildiğinde bir `GeciciTutma` kaydı oluşturulur. Saat, merkezi kuraldaki süre kadar (`MerkeziKural.gecici_tutma_dakika`, varsayılan **5 dakika**, 1–30 arası) o vatandaş adına ayrılır. Süreyi sistem yöneticisi panelden değiştirebilir.
- Süresi dolmamış tutmalar, slot hesabında (`slot_uret`) **dolu** sayılır. Başkaları o saati göremez ve seçemez.
- Aynı saat aynı anda yalnızca bir kişi adına tutulabilir. Bunu `(hekim, tarih, baslangic_saati)` tekillik kısıtı garanti eder. Bir vatandaşın aynı anda tek tutması olur; yeni saat seçerse eskisi bırakılır.
- Randevu kuralları (aktif randevu sınırları, gelmeme cezası vb.) saat seçilirken de kontrol edilir. Böylece vatandaş olası engeli onay ekranına geçmeden öğrenir.
- **Onay:** Süre dolmadıysa tutma silinir ve randevu (ya da randevu değişikliği) **aynı işlemde (transaction)** oluşturulur. Randevu oluşturulamazsa işlem geri alınır ve tutma kalan süresiyle korunur.
- **Süre dolunca:** Zamanlayıcıya gerek yoktur. Süresi geçen tutma slot hesabında artık dikkate alınmaz, yani saat **o anda** boş görünür. Kayıt, sonraki saat seçimlerinde temizlenir.
- **Vazgeç:** Tutma hemen silinir. Mobil uygulamada onay ekranından çıkılınca da silinir.
- Raporlardaki doluluk oranında geçici tutmalar sayılmaz (`tutmalar_dahil=False`).
- Web onay ekranında ve mobil uygulamada geri sayım gösterilir. API uçları:
  - `POST /api/gecici-tutmalar/`
  - `POST /api/gecici-tutmalar/{id}/onayla/`
  - `DELETE /api/gecici-tutmalar/{id}/`

- **Ayrı katılım teyidi yoktur:** Vatandaşın onayı bu ekranda alındığı için randevu doğrudan **"Onaylandı"** durumunda oluşur. Önceki sürümdeki "Katılımı teyit et" adımı (Oluşturuldu → Onaylandı) kaldırıldı. Hatırlatma bildirimi yalnızca yaklaşan randevuyu hatırlatır. "Oluşturuldu" durumu yalnızca eski kayıtlarla uyumluluk için modelde duruyor.

## Sonuçlar
- ➕ Onay ekranındaki vatandaşın saati elinden alınmaz. Onaylamayan kullanıcı saati en fazla birkaç dakika kapatır.
- ➕ Çifte rezervasyon koruması (ADR-0003) aynen geçerlidir. Tutma bunun önüne ek bir katman olarak eklenir.
- ➖ Kötü niyetli bir kullanıcı sürekli saat tutup bırakabilir. Kişi başı tek tutma sınırı ve API hız sınırı bu etkiyi azaltır.
- ➖ Eski tek adımlı uç (`POST /api/randevular/`) geriye uyumluluk için korunur ve tutulan saatleri dolu sayar. Mobil uygulama ve web arayüzü iki adımlı akışı kullanır.
