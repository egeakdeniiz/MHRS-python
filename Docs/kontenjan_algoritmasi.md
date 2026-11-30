# Kontenjan (Slot) Algoritması

Kod: `randevu/slotlar.py` (`slot_uret`, `bos_slotlari_bul`, `slot_dogrula`) ve `merkez/models.py` (`CalismaPlani.slot_zamanlari`)
Akış diyagramı: `docs/diyagramlar/slot_algoritma.png`
Karar gerekçesi: `docs/adr/0002-dinamik-slot-hesaplama.md`

## 1. Amaç
Bir vatandaşın seçtiği kriterler için **boş randevu saatlerini** bulmak. Kriterler: il, ilçe, hastane, klinik, hekim ve tarih aralığı. Ayrıca randevu alınırken seçilen saatin gerçekten açık olduğunu doğrulamak.

Slotlar veritabanında **saklanmaz**. Her sorguda aşağıdaki kaynaklardan hesaplanır:

| Kaynak | Etkisi |
|---|---|
| `CalismaPlani` | Hangi gün, hangi hastane/klinikte, kaçta başlayıp bittiği, mola, muayene süresi, günlük kapasite, geçerlilik tarihleri |
| `Izin` | Hekimin tam gün ya da saatli izni, o saatleri kapatır |
| `KapaliZaman` | Resmi tatil (tüm sistem), hastane veya klinik bazlı kapalı saat |
| `Randevu` | İptal edilmemiş randevu slotu "dolu" yapar |
| `GeciciTutma` | Onay ekranındaki başka bir vatandaş adına süresi dolmamış tutma, slotu "dolu" yapar |
| `MerkeziKural` | Kaç gün ileriye randevu alınabileceği (varsayılan 15 gün) |

## 2. Girdi ve çıktı
- **Girdi:** kriterler + tarih aralığı `[başlangıç, bitiş]`
- **Çıktı:** `Slot` listesi. Her slotta hekim, hastane, klinik, tarih, başlangıç, bitiş ve dolu bilgisi bulunur. Liste tarih, saat ve hekim adına göre sıralıdır.

## 3. Adımlar
**Adım 0 – Pencereyi kırp.** Tarih aralığı `bugün … bugün + ileri_tarih_gun_limiti` ile kesiştirilir. Kesişim boşsa sonuç boştur.

**Adım 1 – Randevuya açık planları getir.** (`plan_sorgusu`) Yalnızca şu koşulların hepsini sağlayan planlar alınır:
- plan, hekim, hastane ve klinik aktif
- klinik o hastanede aktif tanımlı (`HastaneKlinik`)
- hekimin o hastane/klinikte aktif ataması var (`HekimAtama`)

Ardından kriter filtreleri (il, ilçe, hastane, klinik, hekim) uygulanır.

**Adım 2 – Kısıtları tek seferde yükle.** Döngüye girmeden önce üç sorgu çalışır:
- ilgili hekimlerin aralıktaki **izinleri** → `hekim_id → [izin]` sözlüğü
- aralıktaki **kapalı zamanlar** → `tarih → [kapalı zaman]` sözlüğü
- iptal edilmemiş **randevular** ve süresi dolmamış **geçici tutmalar** → `{(hekim_id, tarih, saat)}` kümesi

Böylece döngü içinde veritabanına gidilmez (N+1 sorgu problemi önlenir).

**Adım 3 – Planın günlük saatlerini üret.** (`slot_zamanlari`, plan başına bir kez)
```
t ← başlangıç_saati
while t + muayene_süresi ≤ bitiş_saati:
    if [t, t+süre) mola ile çakışıyorsa:  t ← mola_bitiş ; continue
    ekle (t, t+süre) ;  t ← t + süre
ilk günlük_kapasite kadarını al (kapasite tanımlıysa)
```

**Adım 4 – Gün × plan × saat taraması.**
```
for gün in aralık:
    for plan in planlar:
        if not plan.gecerli_mi(gün): continue        # hafta günü, geçerlilik tarihleri, aktiflik
        for (bas, bit) in saatler[plan]:
            if gün+bas ≤ şimdi:                          continue   # geçmiş
            if hekimin bir izni (gün, bas, bit) kapsıyor: continue
            if bir kapalı zaman (hastane, klinik, gün, bas, bit) kapsıyor: continue
            dolu ← (hekim, gün, bas) ∈ dolu_kümesi
            if dolu ve dolular istenmiyorsa:             continue
            sonuca Slot ekle
sonucu (tarih, saat, hekim adı) sırasına göre sırala
```
Aralık çakışması testi: `a_bas < b_bit  ve  b_bas < a_bit`.

## 4. Örnek
Plan: Pazartesi 09:00–12:00, mola 10:30–11:00, muayene 15 dk, günlük kapasite boş.
- Üretilen saatler: 09:00, 09:15, 09:30, 09:45, 10:00, 10:15 (mola atlanır), 11:00, 11:15, 11:30, 11:45 → **10 slot**
- Hekimin o gün 11:00–12:00 saatli izni varsa son 4 slot elenir → 6 slot
- 09:30'da iptal edilmemiş bir randevu varsa o slot dolu sayılır → vatandaşa **5 boş slot** gösterilir

## 5. Karmaşıklık
- `G` gün sayısı, `P` plan sayısı, `S` plan başına slot sayısı olsun.
- Zaman: **O(G × P × S × (i + k))**. Burada `i` o hekimin aralıktaki izin sayısı, `k` o günkü kapalı zaman sayısıdır. Pratikte ikisi de çok küçüktür. Dolu kontrolü küme sayesinde O(1)'dir.
- Sıralama O(n log n), n = sonuç sayısı.
- Veritabanı: kriterlerden bağımsız olarak **sabit sayıda sorgu** (planlar + izinler + kapalı zamanlar + randevular).
- Örnek ölçek: 15 gün × 50 plan × 30 slot ≈ 22.500 adım. Milisaniyeler düzeyindedir.

## 6. Randevu alırken doğrulama ve kurallar
**Saat seçimi (geçici tutma):** Vatandaş bir saat seçince `slot_tut` aynı doğrulamaları yapar. Sonra saati merkezi kuraldaki süre kadar (varsayılan 5 dk) onun adına ayırır. Bu sürede saat başkalarına dolu görünür. Onaylanmazsa süre dolduğu anda yeniden boş sayılır (bkz. ADR-0009).

**Onay:** `tutmayi_onayla` tutmayı siler ve aynı işlemde `randevu_olustur`'u çağırır. `randevu_olustur` şu adımları **tek işlem (transaction)** içinde yapar:
1. `slot_dogrula`: seçilen saat, aynı algoritmayla o gün için yeniden hesaplanır. Saat yoksa (geçmiş, izinli, kapalı veya plan dışı) ret; doluysa ret.
2. Merkezi kurallar kontrol edilir:
   - toplam aktif randevu sınırı (varsayılan 5)
   - aynı klinikte aktif randevu sınırı (varsayılan 1)
   - aynı saatte başka randevu olmaması
   - son 15 günde o klinikte "gelmedi" kaydı varsa engel
3. Kayıt yapılır. Aynı anda başkası aynı slotu aldıysa veritabanı tekillik kısıtı (`hekim_slot_tekil`) hata verir ve kullanıcıya uygun mesaj gösterilir (bkz. ADR-0003).
4. Vatandaşın o klinikteki açık bekleme talepleri "karşılandı" olarak işaretlenir.

İptalde slot boşalır. `bekleme_listesi_esle` ile o kriterlere uyan bekleme talebi sahiplerine (en fazla `bekleme_bildirim_kisi_sayisi` kişi) bildirim gönderilir.

## 7. Testler
`randevu/tests.py` içinde şunlar test edilir:
- mola ve kapasite hesabı
- izin ve tatil ile slot eleme
- ileri tarih limiti ve pasif atamanın slot üretmemesi
- çifte rezervasyonun ve eş zamanlı yarış durumunun engellenmesi
- merkezi kural sınırları
- iptal sonrası slotun yeniden açılması ve bekleme listesi bildirimi
