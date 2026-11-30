def okunmamis_bildirim(request):
    if request.user.is_authenticated:
        from .models import Bildirim

        return {"okunmamis_bildirim_sayisi": Bildirim.objects.filter(kullanici=request.user, okundu=False).count()}
    return {}
