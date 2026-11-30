"""Giriş güvenliği: hatalı giriş kilidi.

Web giriş formu ve REST API (mobil uygulama) aynı kuralı kullanır:
son GIRIS_KILIT_DAKIKA dakikada GIRIS_MAKS_DENEME başarısız deneme varsa kullanıcı adı kilitlenir.
Kilit ayrı bir tablo yerine denetim kayıtlarından (GIRIS_BASARISIZ) hesaplanır.
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import DenetimKaydi


def giris_kilitli_mi(kullanici_adi):
    if not kullanici_adi:
        return False
    sinir = timezone.now() - timedelta(minutes=settings.GIRIS_KILIT_DAKIKA)
    basarisiz = DenetimKaydi.objects.filter(islem="GIRIS_BASARISIZ", kullanici_adi=kullanici_adi,
                                            zaman__gte=sinir).count()
    return basarisiz >= settings.GIRIS_MAKS_DENEME


def kilit_mesaji():
    return f"Çok fazla hatalı deneme. Lütfen {settings.GIRIS_KILIT_DAKIKA} dakika sonra tekrar deneyin."
