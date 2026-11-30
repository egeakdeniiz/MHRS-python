from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from .denetim import denetim_kaydet
from .models import DenetimKaydi


@receiver(user_logged_in)
def giris_kaydi(sender, request, user, **kwargs):
    denetim_kaydet(user, "GIRIS", request=request)


@receiver(user_logged_out)
def cikis_kaydi(sender, request, user, **kwargs):
    if user is not None:
        denetim_kaydet(user, "CIKIS", request=request)


@receiver(user_login_failed)
def basarisiz_giris_kaydi(sender, credentials, request=None, **kwargs):
    from .denetim import istemci_ip

    DenetimKaydi.objects.create(
        kullanici=None,
        kullanici_adi=(credentials or {}).get("username", "")[:150],
        islem="GIRIS_BASARISIZ",
        ip_adresi=istemci_ip(request),
    )
