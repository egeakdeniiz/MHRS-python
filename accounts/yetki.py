"""Rol bazlı yetkilendirme yardımcıları (web görünümleri için)."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import Rol


def rol_gerekli(*roller):
    """Görünümü yalnızca verilen rollere açar. Süper kullanıcı her zaman geçer."""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            u = request.user
            if u.is_superuser or u.rol in roller:
                if u.rol == Rol.HASTANE_YONETICISI and u.hastane_id is None and not u.is_superuser:
                    raise PermissionDenied("Hesabınız bir hastaneye bağlı değil.")
                if u.rol == Rol.HEKIM and not hasattr(u, "hekim") and not u.is_superuser:
                    raise PermissionDenied("Hekim profiliniz tanımlı değil.")
                return view_func(request, *args, **kwargs)
            raise PermissionDenied("Bu sayfaya erişim yetkiniz yok.")

        return _wrapped

    return decorator


vatandas_gerekli = rol_gerekli(Rol.VATANDAS)
hekim_gerekli = rol_gerekli(Rol.HEKIM)
hastane_yoneticisi_gerekli = rol_gerekli(Rol.HASTANE_YONETICISI)
sistem_yoneticisi_gerekli = rol_gerekli(Rol.SISTEM_YONETICISI)
yonetici_gerekli = rol_gerekli(Rol.HASTANE_YONETICISI, Rol.SISTEM_YONETICISI)


# Rol / yetki matrisi (dokümantasyon ve arayüzde gösterim için tek kaynak)
YETKI_MATRISI = [
    # (işlem, vatandaş, hekim, hastane yön., sistem yön.)
    ("Kayıt olma / giriş / profil ve şifre", True, True, True, True),
    ("Randevu arama ve boş slot görme", True, False, False, True),
    ("Randevu oluşturma / değiştirme / iptal (kendi)", True, False, False, False),
    ("Geçmiş randevuları görme (kendi)", True, False, False, False),
    ("Bekleme talebi açma / iptal", True, False, False, False),
    ("Kendi takvimini görme", False, True, False, False),
    ("Muayene durumunu işleme (tamamlandı / gelmedi)", False, True, False, False),
    ("Klinik, hekim ve atama yönetimi (kendi hastanesi)", False, False, True, True),
    ("Çalışma planı, izin, kapalı saat ve kontenjan", False, False, True, True),
    ("Hastane randevularını görme ve iptal", False, False, True, True),
    ("Hastane raporları ve dışa aktarım", False, False, True, True),
    ("İl / ilçe / hastane / yönetici hesabı yönetimi", False, False, False, True),
    ("Merkezi randevu kuralları", False, False, False, True),
    ("Denetim kayıtları ve sistem geneli istatistik", False, False, False, True),
]
