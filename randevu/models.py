from django.conf import settings
from django.db import models
from django.db.models import Q


class RandevuDurum(models.TextChoices):
    OLUSTURULDU = "OLUSTURULDU", "Oluşturuldu"
    ONAYLANDI = "ONAYLANDI", "Onaylandı"
    TAMAMLANDI = "TAMAMLANDI", "Tamamlandı"
    IPTAL = "IPTAL", "İptal edildi"
    GELMEDI = "GELMEDI", "Gelmedi"


AKTIF_DURUMLAR = (RandevuDurum.OLUSTURULDU, RandevuDurum.ONAYLANDI)


def yaklasan_q(simdi):
    """Vatandaş açısından aktif randevu: durumu aktif VE başlangıç saati henüz gelmemiş.

    Hekim muayene sonucunu girmediği için durumu "Onaylandı" kalan ama tarihi geçmiş randevular
    aktif sayılmaz: geçmiş listesinde görünür ve aktif randevu sınırlarına sayılmaz.
    simdi: yerel saat (randevu.slotlar.simdi_yerel()).
    """
    return Q(durum__in=AKTIF_DURUMLAR) & (
        Q(tarih__gt=simdi.date()) | Q(tarih=simdi.date(), baslangic_saati__gt=simdi.time())
    )


class Randevu(models.Model):
    vatandas = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="randevular")
    hekim = models.ForeignKey("merkez.Hekim", on_delete=models.PROTECT, related_name="randevular")
    hastane = models.ForeignKey("merkez.Hastane", on_delete=models.PROTECT, related_name="randevular")
    klinik = models.ForeignKey("merkez.Klinik", on_delete=models.PROTECT, related_name="randevular")
    tarih = models.DateField(db_index=True)
    baslangic_saati = models.TimeField()
    bitis_saati = models.TimeField()
    durum = models.CharField(max_length=12, choices=RandevuDurum.choices, default=RandevuDurum.OLUSTURULDU,
                             db_index=True)
    olusturma_zamani = models.DateTimeField(auto_now_add=True)
    guncelleme_zamani = models.DateTimeField(auto_now=True)
    onay_zamani = models.DateTimeField(null=True, blank=True)
    iptal_zamani = models.DateTimeField(null=True, blank=True)
    iptal_nedeni = models.CharField(max_length=255, blank=True)
    iptal_eden = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="iptal_ettigi_randevular")
    onceki_randevu = models.OneToOneField("self", null=True, blank=True, on_delete=models.SET_NULL,
                                          related_name="sonraki_randevu")
    bekleme_talebi = models.ForeignKey("BeklemeTalebi", null=True, blank=True, on_delete=models.SET_NULL,
                                       related_name="randevular")
    hatirlatma_gonderildi = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Randevu"
        verbose_name_plural = "Randevular"
        ordering = ["-tarih", "-baslangic_saati"]
        constraints = [
            # Atomik çakışma önleme: iptal edilmemiş randevular arasında
            # aynı hekim + tarih + saat yalnızca bir kez bulunabilir.
            models.UniqueConstraint(
                fields=["hekim", "tarih", "baslangic_saati"],
                condition=~Q(durum="IPTAL"),
                name="hekim_slot_tekil",
            ),
        ]
        indexes = [
            models.Index(fields=["hastane", "tarih"]),
            models.Index(fields=["vatandas", "durum"]),
        ]

    def __str__(self):
        return f"{self.tarih:%d.%m.%Y} {self.baslangic_saati:%H:%M} {self.hekim} - {self.vatandas.get_full_name()}"

    @property
    def aktif_mi(self):
        return self.durum in AKTIF_DURUMLAR


class BeklemeDurum(models.TextChoices):
    AKTIF = "AKTIF", "Aktif"
    BILDIRILDI = "BILDIRILDI", "Uygun slot bildirildi"
    KARSILANDI = "KARSILANDI", "Randevu alındı"
    IPTAL = "IPTAL", "İptal edildi"
    SURESI_DOLDU = "SURESI_DOLDU", "Süresi doldu"


ACIK_BEKLEME_DURUMLARI = (BeklemeDurum.AKTIF, BeklemeDurum.BILDIRILDI)


class BeklemeTalebi(models.Model):
    """Boş slot bulunamadığında vatandaşın açtığı randevu talebi (bekleme listesi)."""

    vatandas = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bekleme_talepleri")
    klinik = models.ForeignKey("merkez.Klinik", on_delete=models.PROTECT, related_name="bekleme_talepleri")
    il = models.ForeignKey("merkez.Il", null=True, blank=True, on_delete=models.PROTECT)
    ilce = models.ForeignKey("merkez.Ilce", null=True, blank=True, on_delete=models.PROTECT)
    hastane = models.ForeignKey("merkez.Hastane", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="bekleme_talepleri")
    hekim = models.ForeignKey("merkez.Hekim", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="bekleme_talepleri", verbose_name="Tercih edilen hekim")
    baslangic_tarihi = models.DateField()
    bitis_tarihi = models.DateField()
    durum = models.CharField(max_length=12, choices=BeklemeDurum.choices, default=BeklemeDurum.AKTIF, db_index=True)
    olusturma_zamani = models.DateTimeField(auto_now_add=True)
    son_bildirim_zamani = models.DateTimeField(null=True, blank=True)
    bildirim_sayisi = models.PositiveIntegerField(default=0)
    karsilanma_zamani = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Bekleme talebi"
        verbose_name_plural = "Bekleme talepleri"
        ordering = ["olusturma_zamani"]

    def __str__(self):
        return f"{self.vatandas.get_full_name()} - {self.klinik} ({self.baslangic_tarihi:%d.%m}-{self.bitis_tarihi:%d.%m})"

    @property
    def acik_mi(self):
        return self.durum in ACIK_BEKLEME_DURUMLARI


class BildirimTur(models.TextChoices):
    RANDEVU_OLUSTURULDU = "RANDEVU_OLUSTURULDU", "Randevu oluşturuldu"
    RANDEVU_ONAYLANDI = "RANDEVU_ONAYLANDI", "Randevu onaylandı"
    RANDEVU_DEGISTI = "RANDEVU_DEGISTI", "Randevu değiştirildi"
    RANDEVU_IPTAL = "RANDEVU_IPTAL", "Randevu iptal edildi"
    HATIRLATMA = "HATIRLATMA", "Randevu hatırlatma / katılım teyidi"
    BEKLEME_UYGUN = "BEKLEME_UYGUN", "Bekleme talebi için uygun slot"
    YENIDEN_PLANLAMA = "YENIDEN_PLANLAMA", "Yeniden planlama gerekli"
    MUAYENE_DURUMU = "MUAYENE_DURUMU", "Muayene durumu"
    GENEL = "GENEL", "Genel"


class Bildirim(models.Model):
    kullanici = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bildirimler")
    tur = models.CharField(max_length=24, choices=BildirimTur.choices, default=BildirimTur.GENEL)
    baslik = models.CharField(max_length=150)
    mesaj = models.TextField()
    link = models.CharField(max_length=300, blank=True)
    randevu = models.ForeignKey(Randevu, null=True, blank=True, on_delete=models.SET_NULL, related_name="bildirimler")
    bekleme_talebi = models.ForeignKey(BeklemeTalebi, null=True, blank=True, on_delete=models.SET_NULL,
                                       related_name="bildirimler")
    okundu = models.BooleanField(default=False, db_index=True)
    eposta_gonderildi = models.BooleanField(default=False)
    olusturma_zamani = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Bildirim"
        verbose_name_plural = "Bildirimler"
        ordering = ["-olusturma_zamani"]

    def __str__(self):
        return f"{self.kullanici} - {self.baslik}"


class GeciciTutma(models.Model):
    """Onay ekranındaki vatandaş için seçilen saatin kısa süreli ayrılması.

    Vatandaş bir saat seçtiğinde o saat merkezi kuraldaki süre kadar (varsayılan 5 dk)
    onun adına tutulur ve başkalarına dolu görünür. Süre içinde onaylanırsa gerçek
    randevu oluşur ve tutma silinir; onaylanmazsa süre dolduğu anda saat kendiliğinden
    boş sayılır (süresi geçmiş tutmalar slot hesabında dikkate alınmaz ve temizlenir).
    """

    vatandas = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gecici_tutmalar")
    hekim = models.ForeignKey("merkez.Hekim", on_delete=models.CASCADE, related_name="gecici_tutmalar")
    hastane = models.ForeignKey("merkez.Hastane", on_delete=models.CASCADE, related_name="gecici_tutmalar")
    klinik = models.ForeignKey("merkez.Klinik", on_delete=models.CASCADE, related_name="gecici_tutmalar")
    tarih = models.DateField()
    baslangic_saati = models.TimeField()
    bitis_saati = models.TimeField()
    degistirilen_randevu = models.ForeignKey(Randevu, null=True, blank=True, on_delete=models.CASCADE,
                                             related_name="gecici_tutmalar")
    bekleme_talebi = models.ForeignKey(BeklemeTalebi, null=True, blank=True, on_delete=models.SET_NULL,
                                       related_name="gecici_tutmalar")
    olusturma_zamani = models.DateTimeField(auto_now_add=True)
    son_gecerlilik = models.DateTimeField(db_index=True)

    class Meta:
        verbose_name = "Geçici saat tutma"
        verbose_name_plural = "Geçici saat tutmaları"
        ordering = ["-olusturma_zamani"]
        constraints = [
            # Aynı saat aynı anda yalnızca bir kişi adına tutulabilir
            models.UniqueConstraint(fields=["hekim", "tarih", "baslangic_saati"], name="gecici_tutma_tekil"),
        ]

    def __str__(self):
        return f"{self.tarih:%d.%m.%Y} {self.baslangic_saati:%H:%M} {self.hekim} - {self.vatandas} (geçici)"

    @property
    def kalan_saniye(self):
        from django.utils import timezone
        return max(0, int((self.son_gecerlilik - timezone.now()).total_seconds()))

    @property
    def gecerli_mi(self):
        return self.kalan_saniye > 0
