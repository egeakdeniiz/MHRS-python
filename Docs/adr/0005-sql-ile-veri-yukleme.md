# ADR-0005: İl / ilçe / hastane / klinik verisinin SQL dosyasından yüklenmesi

- **Durum:** Kabul edildi

## Bağlam
MHRS'teki il, ilçe ve hastane yapısının sisteme aktarılması isteniyor. Bu veri bir kez hazırlanır, nadiren değişir ve **veritabanından bağımsız, okunabilir** bir kaynakta tutulması istenir.

## Karar
- Veri `veri/il_ilce_hastane.sql` dosyasında standart `INSERT` komutlarıyla tutulur. Yabancı anahtarlar alt sorgularla bulunur, böylece kimlik numaralarına bağımlı değildir.
- Dosya `python manage.py sql_veri_yukle` komutuyla (ve örnek veri komutu içinde) **tek bir işlem (transaction)** içinde çalıştırılır. Bir hata olursa hiçbir kayıt yazılmaz.
- Kapsam: 10 il, 33 ilçe, 58 gerçek hastane, 14 klinik. Her ilçede en az bir hastane vardır.

## Sonuçlar
- ➕ Veri ekip tarafından düz metin olarak incelenebilir ve düzenlenebilir. Başka veritabanlarına da büyük ölçüde aynen uygulanabilir.
- ➕ Yükleme tekrarlanabilir. Testler sayıları ve geri alma davranışını doğrular.
- ➖ Gerçek MHRS'e canlı bağlantı yoktur. Veri, hazırlandığı tarihteki bir anlık görüntüdür.
