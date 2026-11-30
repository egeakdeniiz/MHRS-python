"""Uygulama içi bildirim + e-posta gönderimi."""
import logging

from django.conf import settings
from django.core.mail import send_mail

from .models import Bildirim, BildirimTur

logger = logging.getLogger("randevu")


def bildirim_gonder(kullanici, tur, baslik, mesaj, randevu=None, bekleme_talebi=None, link=""):
    b = Bildirim.objects.create(
        kullanici=kullanici, tur=tur, baslik=baslik, mesaj=mesaj,
        randevu=randevu, bekleme_talebi=bekleme_talebi, link=link,
    )
    if kullanici.eposta_bildirim and kullanici.email:
        try:
            send_mail(f"[MHRS Test] {baslik}", mesaj, settings.DEFAULT_FROM_EMAIL, [kullanici.email])
            b.eposta_gonderildi = True
            b.save(update_fields=["eposta_gonderildi"])
        except Exception:
            logger.exception("E-posta gönderilemedi: %s", kullanici.email)
    return b


__all__ = ["bildirim_gonder", "BildirimTur"]
