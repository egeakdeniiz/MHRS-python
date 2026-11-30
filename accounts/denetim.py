"""Denetim (audit) kaydı yardımcıları."""
from .models import DenetimKaydi


def istemci_ip(request):
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def denetim_kaydet(kullanici, islem, nesne=None, aciklama="", request=None, hastane=None):
    """Bir işlemi denetim kaydına yazar. Hata olursa ana işlemi bozmaz."""
    try:
        if kullanici is not None and not getattr(kullanici, "is_authenticated", False):
            kullanici = None
        if hastane is None and nesne is not None:
            hastane = getattr(nesne, "hastane", None)
        if hastane is None and kullanici is not None:
            hastane = getattr(kullanici, "hastane", None)
        DenetimKaydi.objects.create(
            kullanici=kullanici,
            kullanici_adi=getattr(kullanici, "username", "") or "",
            islem=islem,
            nesne_tipi=nesne.__class__.__name__ if nesne is not None else "",
            nesne_id=str(getattr(nesne, "pk", "") or ""),
            aciklama=aciklama[:2000],
            ip_adresi=istemci_ip(request),
            hastane=hastane if hasattr(hastane, "pk") else None,
        )
    except Exception:  # pragma: no cover - denetim hatası iş akışını durdurmamalı
        import logging

        logging.getLogger("randevu").exception("Denetim kaydı yazılamadı")
