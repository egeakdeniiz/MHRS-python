"""Merkezi yapı: il - ilçe - hastane - klinik - hekim, çalışma takvimi ve kurallar."""
from datetime import date, datetime, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Il(models.Model):
    ad = models.CharField(max_length=50, unique=True)
    plaka_kodu = models.PositiveSmallIntegerField(unique=True)

    class Meta:
        verbose_name = "İl"
        verbose_name_plural = "İller"
        ordering = ["ad"]

    def __str__(self):
        return self.ad


class Ilce(models.Model):
    il = models.ForeignKey(Il, on_delete=models.PROTECT, related_name="ilceler")
    ad = models.CharField(max_length=60)

    class Meta:
        verbose_name = "İlçe"
        verbose_name_plural = "İlçeler"
        ordering = ["il__ad", "ad"]
        constraints = [models.UniqueConstraint(fields=["il", "ad"], name="il_ilce_tekil")]

    def __str__(self):
        return f"{self.ad} / {self.il.ad}"


class Klinik(models.Model):
    """Merkezi klinik / uzmanlık tanımı (ör. Dermatoloji)."""

    ad = models.CharField(max_length=100, unique=True)
    aciklama = models.CharField(max_length=255, blank=True)
    aktif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Klinik (uzmanlık)"
        verbose_name_plural = "Klinikler (uzmanlıklar)"
        ordering = ["ad"]

    def __str__(self):
        return self.ad


class Hastane(models.Model):
    class Tur(models.TextChoices):
        DEVLET = "DEVLET", "Devlet Hastanesi"
        EGITIM = "EGITIM", "Eğitim ve Araştırma Hastanesi"
        UNIVERSITE = "UNIVERSITE", "Üniversite Hastanesi"
        ADSM = "ADSM", "Ağız ve Diş Sağlığı Merkezi"

    ad = models.CharField(max_length=150)
    tur = models.CharField(max_length=12, choices=Tur.choices, default=Tur.DEVLET)
    ilce = models.ForeignKey(Ilce, on_delete=models.PROTECT, related_name="hastaneler")
    adres = models.CharField(max_length=255, blank=True)
    telefon = models.CharField(max_length=20, blank=True)
    eposta = models.EmailField(blank=True)
    enlem = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    boylam = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    aktif = models.BooleanField(default=True)
    klinikler = models.ManyToManyField(Klinik, through="HastaneKlinik", related_name="hastaneler")

    class Meta:
        verbose_name = "Hastane"
        verbose_name_plural = "Hastaneler"
        ordering = ["ilce__il__ad", "ad"]
        constraints = [models.UniqueConstraint(fields=["ilce", "ad"], name="ilce_hastane_tekil")]

    def __str__(self):
        return self.ad

    @property
    def il(self):
        return self.ilce.il


class HastaneKlinik(models.Model):
    """Hastanede hizmet veren klinikler."""

    hastane = models.ForeignKey(Hastane, on_delete=models.CASCADE, related_name="hastane_klinikleri")
    klinik = models.ForeignKey(Klinik, on_delete=models.PROTECT, related_name="hastane_klinikleri")
    aktif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Hastane kliniği"
        verbose_name_plural = "Hastane klinikleri"
        constraints = [models.UniqueConstraint(fields=["hastane", "klinik"], name="hastane_klinik_tekil")]

    def __str__(self):
        return f"{self.hastane} - {self.klinik}"


class Hekim(models.Model):
    class Unvan(models.TextChoices):
        DR = "Dr.", "Dr."
        UZM = "Uzm. Dr.", "Uzm. Dr."
        DR_OGR = "Dr. Öğr. Üyesi", "Dr. Öğr. Üyesi"
        DOC = "Doç. Dr.", "Doç. Dr."
        PROF = "Prof. Dr.", "Prof. Dr."

    kullanici = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="hekim")
    unvan = models.CharField(max_length=20, choices=Unvan.choices, default=Unvan.UZM)
    uzmanlik = models.ForeignKey(Klinik, on_delete=models.PROTECT, related_name="uzman_hekimler")
    aktif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Hekim"
        verbose_name_plural = "Hekimler"
        ordering = ["kullanici__first_name", "kullanici__last_name"]

    def __str__(self):
        return f"{self.unvan} {self.kullanici.get_full_name()}".strip()

    @property
    def ad_soyad(self):
        return str(self)


class HekimAtama(models.Model):
    """Hekimin bir hastanenin bir kliniğinde görevlendirilmesi.

    Bir hekim birden fazla hastane/klinikte atamaya sahip olabilir;
    hangi gün nerede çalıştığını CalismaPlani belirler.
    """

    hekim = models.ForeignKey(Hekim, on_delete=models.CASCADE, related_name="atamalar")
    hastane = models.ForeignKey(Hastane, on_delete=models.CASCADE, related_name="hekim_atamalari")
    klinik = models.ForeignKey(Klinik, on_delete=models.PROTECT, related_name="hekim_atamalari")
    baslangic_tarihi = models.DateField(default=date.today)
    bitis_tarihi = models.DateField(null=True, blank=True)
    aktif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Hekim ataması"
        verbose_name_plural = "Hekim atamaları"
        constraints = [
            models.UniqueConstraint(fields=["hekim", "hastane", "klinik"], name="hekim_atama_tekil"),
        ]

    def __str__(self):
        return f"{self.hekim} → {self.hastane} / {self.klinik}"

    def clean(self):
        if self.bitis_tarihi and self.bitis_tarihi < self.baslangic_tarihi:
            raise ValidationError("Bitiş tarihi başlangıçtan önce olamaz.")
        if self.hastane_id and self.klinik_id and not HastaneKlinik.objects.filter(
            hastane_id=self.hastane_id, klinik_id=self.klinik_id, aktif=True
        ).exists():
            raise ValidationError("Bu klinik seçilen hastanede tanımlı değil.")


class Gun(models.IntegerChoices):
    PAZARTESI = 0, "Pazartesi"
    SALI = 1, "Salı"
    CARSAMBA = 2, "Çarşamba"
    PERSEMBE = 3, "Perşembe"
    CUMA = 4, "Cuma"
    CUMARTESI = 5, "Cumartesi"
    PAZAR = 6, "Pazar"


def _zaman_cakisir(a_bas, a_bit, b_bas, b_bit):
    return a_bas < b_bit and b_bas < a_bit


class CalismaPlani(models.Model):
    """Hekimin haftalık tekrar eden çalışma programı.

    Her kayıt bir hafta günü için hangi hastane/klinikte hangi saatlerde
    çalışıldığını, molayı ve muayene süresini tanımlar. Randevu slotları
    bu kayıtlardan dinamik olarak hesaplanır (veritabanında saklanmaz).
    """

    hekim = models.ForeignKey(Hekim, on_delete=models.CASCADE, related_name="calisma_planlari")
    hastane = models.ForeignKey(Hastane, on_delete=models.CASCADE, related_name="calisma_planlari")
    klinik = models.ForeignKey(Klinik, on_delete=models.PROTECT, related_name="calisma_planlari")
    gun = models.PositiveSmallIntegerField(choices=Gun.choices)
    baslangic_saati = models.TimeField()
    bitis_saati = models.TimeField()
    mola_baslangic = models.TimeField(null=True, blank=True)
    mola_bitis = models.TimeField(null=True, blank=True)
    muayene_suresi = models.PositiveSmallIntegerField("Muayene süresi (dk)", default=15)
    gunluk_kapasite = models.PositiveSmallIntegerField(
        "Günlük kapasite (boşsa slot sayısı kadar)", null=True, blank=True,
    )
    gecerlilik_baslangic = models.DateField(default=date.today)
    gecerlilik_bitis = models.DateField(null=True, blank=True)
    aktif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Çalışma planı"
        verbose_name_plural = "Çalışma planları"
        ordering = ["hekim", "gun", "baslangic_saati"]
        indexes = [models.Index(fields=["hastane", "klinik", "gun"])]

    def __str__(self):
        return (f"{self.hekim} | {self.get_gun_display()} {self.baslangic_saati:%H:%M}-"
                f"{self.bitis_saati:%H:%M} | {self.hastane} / {self.klinik}")

    def gecerli_mi(self, tarih):
        if not self.aktif or tarih.weekday() != self.gun:
            return False
        if tarih < self.gecerlilik_baslangic:
            return False
        if self.gecerlilik_bitis and tarih > self.gecerlilik_bitis:
            return False
        return True

    def slot_zamanlari(self):
        """Plana göre (mola hariç) tüm slot başlangıç/bitiş saatlerini döndürür."""
        sonuc = []
        bugun = date(2000, 1, 3)
        t = datetime.combine(bugun, self.baslangic_saati)
        son = datetime.combine(bugun, self.bitis_saati)
        adim = timedelta(minutes=self.muayene_suresi)
        mola_bas = datetime.combine(bugun, self.mola_baslangic) if self.mola_baslangic else None
        mola_bit = datetime.combine(bugun, self.mola_bitis) if self.mola_bitis else None
        while t + adim <= son:
            if mola_bas and mola_bit and _zaman_cakisir(t, t + adim, mola_bas, mola_bit):
                t = mola_bit  # moladan sonra kaldığı yerden devam
                continue
            sonuc.append((t.time(), (t + adim).time()))
            t += adim
        if self.gunluk_kapasite:
            sonuc = sonuc[: self.gunluk_kapasite]
        return sonuc

    def clean(self):
        hatalar = {}
        if self.baslangic_saati and self.bitis_saati and self.bitis_saati <= self.baslangic_saati:
            hatalar["bitis_saati"] = "Bitiş saati başlangıçtan sonra olmalıdır."
        if bool(self.mola_baslangic) != bool(self.mola_bitis):
            hatalar["mola_bitis"] = "Mola başlangıç ve bitişi birlikte girilmelidir."
        elif self.mola_baslangic and self.mola_bitis:
            if self.mola_bitis <= self.mola_baslangic:
                hatalar["mola_bitis"] = "Mola bitişi başlangıçtan sonra olmalıdır."
            elif self.baslangic_saati and self.bitis_saati and not (
                self.baslangic_saati <= self.mola_baslangic and self.mola_bitis <= self.bitis_saati
            ):
                hatalar["mola_baslangic"] = "Mola çalışma saatleri içinde olmalıdır."
        if self.muayene_suresi is not None and not (5 <= self.muayene_suresi <= 120):
            hatalar["muayene_suresi"] = "Muayene süresi 5-120 dakika arasında olmalıdır."
        if self.gecerlilik_bitis and self.gecerlilik_baslangic and self.gecerlilik_bitis < self.gecerlilik_baslangic:
            hatalar["gecerlilik_bitis"] = "Geçerlilik bitişi başlangıçtan önce olamaz."
        if hatalar:
            raise ValidationError(hatalar)

        if self.hekim_id and self.hastane_id and self.klinik_id:
            if not HekimAtama.objects.filter(
                hekim_id=self.hekim_id, hastane_id=self.hastane_id, klinik_id=self.klinik_id, aktif=True
            ).exists():
                raise ValidationError("Hekimin bu hastane/klinikte aktif ataması bulunmuyor.")

        # Aynı hekimin aynı gün, geçerlilik aralığı kesişen ve saatleri çakışan başka planı olamaz
        if self.hekim_id and self.gun is not None and self.baslangic_saati and self.bitis_saati and self.aktif:
            digerleri = CalismaPlani.objects.filter(hekim_id=self.hekim_id, gun=self.gun, aktif=True).exclude(pk=self.pk)
            for p in digerleri:
                tarih_kesisir = (p.gecerlilik_bitis is None or p.gecerlilik_bitis >= self.gecerlilik_baslangic) and (
                    self.gecerlilik_bitis is None or self.gecerlilik_bitis >= p.gecerlilik_baslangic
                )
                if tarih_kesisir and _zaman_cakisir(self.baslangic_saati, self.bitis_saati, p.baslangic_saati, p.bitis_saati):
                    raise ValidationError(f"Hekimin bu gün ve saatlerde başka bir planı var: {p}")


class Izin(models.Model):
    class Tur(models.TextChoices):
        YILLIK = "YILLIK", "Yıllık izin"
        RAPOR = "RAPOR", "Sağlık raporu"
        IDARI = "IDARI", "İdari izin"
        KONGRE = "KONGRE", "Kongre / eğitim"
        NOBET = "NOBET", "Nöbet izni"
        DIGER = "DIGER", "Diğer"

    hekim = models.ForeignKey(Hekim, on_delete=models.CASCADE, related_name="izinler")
    tur = models.CharField(max_length=10, choices=Tur.choices, default=Tur.YILLIK)
    baslangic_tarihi = models.DateField()
    bitis_tarihi = models.DateField()
    baslangic_saati = models.TimeField(null=True, blank=True, help_text="Boşsa tam gün")
    bitis_saati = models.TimeField(null=True, blank=True, help_text="Boşsa tam gün")
    aciklama = models.CharField(max_length=255, blank=True)
    olusturan = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    olusturma_zamani = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "İzin"
        verbose_name_plural = "İzinler"
        ordering = ["-baslangic_tarihi"]

    def __str__(self):
        return f"{self.hekim} {self.baslangic_tarihi:%d.%m.%Y}-{self.bitis_tarihi:%d.%m.%Y} ({self.get_tur_display()})"

    @property
    def tam_gun(self):
        return not (self.baslangic_saati and self.bitis_saati)

    def kapsar(self, tarih, bas, bit):
        if not (self.baslangic_tarihi <= tarih <= self.bitis_tarihi):
            return False
        if self.tam_gun:
            return True
        return _zaman_cakisir(bas, bit, self.baslangic_saati, self.bitis_saati)

    def clean(self):
        if self.baslangic_tarihi and self.bitis_tarihi and self.bitis_tarihi < self.baslangic_tarihi:
            raise ValidationError("İzin bitiş tarihi başlangıçtan önce olamaz.")
        if bool(self.baslangic_saati) != bool(self.bitis_saati):
            raise ValidationError("Saatli izinde başlangıç ve bitiş saati birlikte girilmelidir.")
        if self.baslangic_saati and self.bitis_saati and self.bitis_saati <= self.baslangic_saati:
            raise ValidationError("İzin bitiş saati başlangıçtan sonra olmalıdır.")


class KapaliZaman(models.Model):
    """Resmi tatil veya hastane/klinik bazlı kapalı saatler.

    hastane boşsa tüm sistemde (resmi tatil), klinik boşsa hastanenin tüm
    kliniklerinde geçerlidir. Saat alanları boşsa tam gün kapalıdır.
    """

    ad = models.CharField(max_length=100)
    tarih = models.DateField(db_index=True)
    hastane = models.ForeignKey(Hastane, null=True, blank=True, on_delete=models.CASCADE, related_name="kapali_zamanlar")
    klinik = models.ForeignKey(Klinik, null=True, blank=True, on_delete=models.CASCADE, related_name="kapali_zamanlar")
    baslangic_saati = models.TimeField(null=True, blank=True)
    bitis_saati = models.TimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Tatil / kapalı saat"
        verbose_name_plural = "Tatiller / kapalı saatler"
        ordering = ["tarih"]

    def __str__(self):
        kapsam = self.hastane.ad if self.hastane else "Tüm sistem"
        return f"{self.tarih:%d.%m.%Y} {self.ad} ({kapsam})"

    def kapsar(self, hastane_id, klinik_id, tarih, bas, bit):
        if self.tarih != tarih:
            return False
        if self.hastane_id and self.hastane_id != hastane_id:
            return False
        if self.klinik_id and self.klinik_id != klinik_id:
            return False
        if not (self.baslangic_saati and self.bitis_saati):
            return True
        return _zaman_cakisir(bas, bit, self.baslangic_saati, self.bitis_saati)

    def clean(self):
        if bool(self.baslangic_saati) != bool(self.bitis_saati):
            raise ValidationError("Başlangıç ve bitiş saati birlikte girilmelidir.")
        if self.baslangic_saati and self.bitis_saati and self.bitis_saati <= self.baslangic_saati:
            raise ValidationError("Bitiş saati başlangıçtan sonra olmalıdır.")


class MerkeziKural(models.Model):
    """Sistem yöneticisinin belirlediği merkezi randevu kuralları (tekil kayıt)."""

    ileri_tarih_gun_limiti = models.PositiveSmallIntegerField(
        "Kaç gün sonrasına kadar randevu alınabilir", default=15)
    iptal_son_saat = models.PositiveSmallIntegerField(
        "Randevuya kaç saat kalana kadar iptal/değişiklik yapılabilir", default=2)
    ayni_klinik_aktif_randevu_limiti = models.PositiveSmallIntegerField(
        "Aynı klinikte aynı anda en fazla aktif randevu", default=1)
    toplam_aktif_randevu_limiti = models.PositiveSmallIntegerField(
        "Toplam aktif randevu sınırı", default=5)
    gelmeme_ceza_gun = models.PositiveSmallIntegerField(
        "Gelinmeyen randevu sonrası aynı klinikte kaç gün randevu engeli", default=15)
    bekleme_talebi_maks_gun = models.PositiveSmallIntegerField(
        "Bekleme talebi en fazla kaç günlük aralık kapsayabilir", default=30)
    bekleme_bildirim_kisi_sayisi = models.PositiveSmallIntegerField(
        "Açılan bir slot için bildirim gönderilecek en fazla talep", default=5)
    hatirlatma_saat_once = models.PositiveSmallIntegerField(
        "Randevudan kaç saat önce hatırlatma gönderilir", default=24)
    gecici_tutma_dakika = models.PositiveSmallIntegerField(
        "Seçilen saatin onay için ayrılma süresi (dakika)", default=5,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
        help_text="Vatandaş saati seçtikten sonra bu süre içinde onaylamazsa saat otomatik serbest kalır.")
    guncelleme_zamani = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Merkezi randevu kuralı"
        verbose_name_plural = "Merkezi randevu kuralları"

    def __str__(self):
        return "Merkezi randevu kuralları"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def al(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
