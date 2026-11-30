from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from .validators import tc_kimlik_dogrula


class Rol(models.TextChoices):
    VATANDAS = "VATANDAS", "Vatandaş"
    HEKIM = "HEKIM", "Hekim"
    HASTANE_YONETICISI = "HASTANE_YONETICISI", "Hastane Yöneticisi"
    SISTEM_YONETICISI = "SISTEM_YONETICISI", "Sistem Yöneticisi"


class Kullanici(AbstractUser):
    """Sistemin tek kullanıcı modeli. Rol alanı yetkileri belirler.

    Vatandaşlar T.C. Kimlik No'ları ile (username alanı) giriş yapar.
    Hastane yöneticileri tek bir hastaneye bağlıdır (veri izolasyonu).
    """

    class Cinsiyet(models.TextChoices):
        KADIN = "K", "Kadın"
        ERKEK = "E", "Erkek"
        BELIRTILMEMIS = "B", "Belirtilmemiş"

    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.VATANDAS, db_index=True)
    tc_kimlik_no = models.CharField(
        "T.C. Kimlik No", max_length=11, unique=True, null=True, blank=True,
        validators=[tc_kimlik_dogrula],
    )
    telefon = models.CharField(max_length=20, blank=True)
    dogum_tarihi = models.DateField("Doğum tarihi", null=True, blank=True)
    cinsiyet = models.CharField(max_length=1, choices=Cinsiyet.choices, default=Cinsiyet.BELIRTILMEMIS)
    hastane = models.ForeignKey(
        "merkez.Hastane", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="yoneticiler",
        help_text="Yalnızca hastane yöneticileri için zorunludur.",
    )
    eposta_bildirim = models.BooleanField("E-posta bildirimi al", default=True)

    class Meta:
        verbose_name = "Kullanıcı"
        verbose_name_plural = "Kullanıcılar"

    def __str__(self):
        ad = self.get_full_name() or self.username
        return f"{ad} ({self.get_rol_display()})"

    def save(self, *args, **kwargs):
        # Sistem yöneticileri Django yönetim paneline erişebilir
        if self.rol == Rol.SISTEM_YONETICISI:
            self.is_staff = True
        super().save(*args, **kwargs)

    @property
    def maskeli_tc(self):
        """Hekim ve yönetici ekranlarında kimlik numarasının maskelenmiş hâli."""
        tc = self.tc_kimlik_no or ""
        return f"{tc[:3]}******{tc[-2:]}" if len(tc) == 11 else "-"

    @property
    def vatandas_mi(self):
        return self.rol == Rol.VATANDAS

    @property
    def hekim_mi(self):
        return self.rol == Rol.HEKIM

    @property
    def hastane_yoneticisi_mi(self):
        return self.rol == Rol.HASTANE_YONETICISI

    @property
    def sistem_yoneticisi_mi(self):
        return self.rol == Rol.SISTEM_YONETICISI or self.is_superuser


class DenetimKaydi(models.Model):
    """Kullanıcı işlemlerinin denetim (audit) kaydı."""

    kullanici = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="denetim_kayitlari",
    )
    kullanici_adi = models.CharField(max_length=150, blank=True)
    islem = models.CharField(max_length=60, db_index=True)
    nesne_tipi = models.CharField(max_length=60, blank=True)
    nesne_id = models.CharField(max_length=40, blank=True)
    aciklama = models.TextField(blank=True)
    ip_adresi = models.GenericIPAddressField(null=True, blank=True)
    hastane = models.ForeignKey(
        "merkez.Hastane", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="denetim_kayitlari",
    )
    zaman = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Denetim kaydı"
        verbose_name_plural = "Denetim kayıtları"
        ordering = ["-zaman"]

    def __str__(self):
        return f"{self.zaman:%d.%m.%Y %H:%M} {self.kullanici_adi} {self.islem}"
