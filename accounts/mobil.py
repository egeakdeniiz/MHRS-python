"""Mobil uygulama desteği.

- Giriş kilidi accounts/guvenlik.py'dedir (web ve mobil ortak kullanır).
- Web paneli kodu: mobil uygulama, yönetim panellerini WebView içinde oturum açık göstermek için
  tek kullanımlık ve kısa ömürlü (60 sn) imzalı bir kod alır; şifre WebView'e hiç verilmez.
"""
import secrets

from django.core import signing
from django.core.cache import cache

from .models import Kullanici

WEB_KODU_SALT = "mhrs.mobil.web-kodu"
WEB_KODU_SURE = 60  # saniye


def web_kodu_uret(kullanici):
    return signing.dumps({"u": kullanici.pk, "n": secrets.token_urlsafe(12)}, salt=WEB_KODU_SALT)


def web_kodu_coz(kod):
    """Geçerli, süresi dolmamış ve daha önce kullanılmamış koddan kullanıcıyı döndürür; aksi halde None."""
    try:
        veri = signing.loads(kod or "", salt=WEB_KODU_SALT, max_age=WEB_KODU_SURE)
    except signing.BadSignature:  # SignatureExpired da bunun alt sınıfıdır
        return None
    # Tek kullanımlık: aynı kod ikinci kez kabul edilmez
    if not cache.add(f"mhrs-web-kodu:{veri.get('n')}", 1, WEB_KODU_SURE * 2):
        return None
    return Kullanici.objects.filter(pk=veri.get("u"), is_active=True).first()
