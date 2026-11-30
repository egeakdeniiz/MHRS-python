"""Vatandaş ekranları: randevu arama/alma/değiştirme/iptal, bekleme talepleri, bildirimler."""
from datetime import date, time

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.yetki import vatandas_gerekli
from merkez.models import Hastane, Hekim, Klinik, MerkeziKural

from . import services
from .forms import BeklemeTalebiFormu, RandevuAramaFormu
from .models import BeklemeTalebi, Bildirim, Randevu, yaklasan_q
from .services import RandevuHatasi
from .slotlar import bos_slotlari_bul, randevu_penceresi, simdi_yerel, slotlari_grupla


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


@vatandas_gerekli
def randevu_ara(request):
    degistir = None
    if request.GET.get("degistir"):
        degistir = get_object_or_404(Randevu.objects.filter(yaklasan_q(simdi_yerel())), pk=request.GET["degistir"],
                                     vatandas=request.user)
    talep = None
    if request.GET.get("talep"):
        talep = BeklemeTalebi.objects.filter(pk=_int(request.GET["talep"]), vatandas=request.user).first()

    initial = {}
    if degistir:
        initial = {"klinik": degistir.klinik_id, "hastane": degistir.hastane_id,
                   "ilce": degistir.hastane.ilce_id, "il": degistir.hastane.ilce.il_id}
    if "klinik" in request.GET:
        veri = request.GET
    elif degistir:
        # Değişiklik ekranı açılır açılmaz aynı klinikteki boş saatleri göster
        veri = {k: str(v) for k, v in initial.items()}
    else:
        veri = None
    form = RandevuAramaFormu(veri, initial=initial)

    slotlar, arandi = [], False
    if form.is_bound and form.is_valid():
        cd = form.cleaned_data
        if degistir and cd["klinik"].pk != degistir.klinik_id:
            messages.warning(request, "Randevu değişikliği yalnızca aynı klinik içinde yapılabilir.")
        else:
            slotlar = bos_slotlari_bul(il=cd["il"], ilce=cd["ilce"], hastane=cd["hastane"], klinik=cd["klinik"],
                                       hekim=cd["hekim"], baslangic=cd["baslangic"], bitis=cd["bitis"])
            arandi = True

    pencere_bas, pencere_bit = randevu_penceresi()
    return render(request, "vatandas/randevu_ara.html", {
        "form": form, "gruplar": slotlari_grupla(slotlar), "slot_sayisi": len(slotlar), "arandi": arandi,
        "degistir": degistir, "talep": talep, "pencere_bas": pencere_bas, "pencere_bit": pencere_bit,
        "sorgu": request.GET.urlencode(),
    })


def _geri_don(request, geri):
    if geri and url_has_allowed_host_and_scheme(geri, allowed_hosts={request.get_host()}):
        return redirect(geri)
    return redirect("randevu_ara")


@vatandas_gerekli
@require_POST
def randevu_al(request):
    """İki adımlı randevu alma.

    1. adım (saat seçimi): saat, merkezi kuraldaki süre kadar (varsayılan 5 dk) vatandaş adına
       geçici olarak tutulur ve geri sayımlı onay ekranı gösterilir. Bu sürede saat başkalarına dolu görünür.
    2. adım ('onay=1' ve 'tutma'): süre dolmadıysa randevu kesinleşir; dolduysa saat zaten serbest kalmıştır.
    """
    p = request.POST
    geri = p.get("geri", "")

    if p.get("onay") == "1":
        try:
            r = services.tutmayi_onayla(_int(p.get("tutma")), request.user, request=request)
        except RandevuHatasi as e:
            messages.error(request, str(e))
            return _geri_don(request, geri)
        if r.onceki_randevu_id:
            messages.success(request, f"Randevunuz değiştirildi: {services.randevu_metni(r)}")
        else:
            messages.success(request, f"Randevunuz oluşturuldu: {services.randevu_metni(r)}")
        return redirect("randevularim")

    try:
        hekim = get_object_or_404(Hekim.objects.select_related("kullanici"), pk=_int(p.get("hekim")))
        hastane = get_object_or_404(Hastane, pk=_int(p.get("hastane")))
        klinik = get_object_or_404(Klinik, pk=_int(p.get("klinik")))
        tarih = date.fromisoformat(p.get("tarih", ""))
        saat = time.fromisoformat(p.get("saat", ""))
    except ValueError:
        messages.error(request, "Geçersiz randevu bilgisi.")
        return redirect("randevu_ara")

    degistir = None
    if p.get("degistir"):
        degistir = get_object_or_404(Randevu, pk=_int(p["degistir"]), vatandas=request.user)
    talep = None
    if p.get("talep"):
        talep = BeklemeTalebi.objects.filter(pk=_int(p["talep"]), vatandas=request.user).first()

    try:
        tutma = services.slot_tut(request.user, hekim.pk, hastane.pk, klinik.pk, tarih, saat,
                                  degistirilen=degistir, bekleme_talebi=talep)
    except RandevuHatasi as e:
        messages.error(request, str(e))
        return _geri_don(request, geri)
    return render(request, "vatandas/randevu_onay.html", {
        "tutma": tutma, "hekim": tutma.hekim, "hastane": tutma.hastane, "klinik": tutma.klinik,
        "tarih": tutma.tarih, "saat": tutma.baslangic_saati, "degistir": degistir, "geri": geri,
        "kalan_saniye": tutma.kalan_saniye, "dakika": MerkeziKural.al().gecici_tutma_dakika,
    })


@vatandas_gerekli
@require_POST
def tutma_birak(request):
    """Onay ekranında 'Vazgeç': tutulan saat hemen serbest bırakılır."""
    services.tutma_birak(_int(request.POST.get("tutma")), request.user)
    messages.info(request, "Saat seçimi iptal edildi; saat yeniden herkese açık.")
    return _geri_don(request, request.POST.get("geri", ""))


@vatandas_gerekli
def randevularim(request):
    qs = Randevu.objects.filter(vatandas=request.user).select_related("hastane", "klinik", "hekim__kullanici")
    # Aktif: saati henüz gelmemiş randevular. Tarihi geçenler (sonucu girilmemiş olsa bile) geçmişte görünür.
    yaklasan = yaklasan_q(simdi_yerel())
    aktif = qs.filter(yaklasan).order_by("tarih", "baslangic_saati")
    gecmis = Paginator(qs.exclude(yaklasan).order_by("-tarih", "-baslangic_saati"), 10) \
        .get_page(request.GET.get("sayfa"))
    return render(request, "vatandas/randevularim.html", {"aktif": aktif, "gecmis": gecmis})


@vatandas_gerekli
@require_POST
def randevu_iptal(request, pk):
    r = get_object_or_404(Randevu, pk=pk, vatandas=request.user)
    try:
        services.randevu_iptal(r, request.user, neden=request.POST.get("neden", ""), request=request)
        messages.success(request, "Randevunuz iptal edildi. Kontenjan diğer vatandaşlara açıldı.")
    except RandevuHatasi as e:
        messages.error(request, str(e))
    return redirect("randevularim")


@vatandas_gerekli
def bekleme_talepleri(request):
    talepler = BeklemeTalebi.objects.filter(vatandas=request.user).select_related(
        "klinik", "hastane", "hekim__kullanici", "il", "ilce").order_by("-olusturma_zamani")
    return render(request, "vatandas/bekleme_talepleri.html", {"talepler": talepler})


@vatandas_gerekli
def bekleme_talebi_olustur(request):
    form = BeklemeTalebiFormu(request.POST or None, initial={
        k: request.GET.get(k) for k in ("il", "ilce", "hastane", "klinik", "hekim") if request.GET.get(k)
    } | ({"baslangic_tarihi": request.GET["baslangic"]} if request.GET.get("baslangic") else {})
      | ({"bitis_tarihi": request.GET["bitis"]} if request.GET.get("bitis") else {}))
    if request.method == "POST" and form.is_valid():
        cd = form.cleaned_data
        try:
            services.bekleme_talebi_olustur(
                request.user, cd["klinik"], cd["baslangic_tarihi"], cd["bitis_tarihi"],
                il=cd["il"], ilce=cd["ilce"], hastane=cd["hastane"], hekim=cd["hekim"], request=request)
            messages.success(request, "Talebiniz kaydedildi. Uygun saat açıldığında bildirim alacaksınız.")
            return redirect("bekleme_talepleri")
        except RandevuHatasi as e:
            messages.error(request, str(e))
    return render(request, "vatandas/bekleme_talebi_form.html", {"form": form})


@vatandas_gerekli
@require_POST
def bekleme_talebi_iptal(request, pk):
    t = get_object_or_404(BeklemeTalebi, pk=pk, vatandas=request.user)
    try:
        services.bekleme_talebi_iptal(t, request.user, request=request)
        messages.success(request, "Talebiniz iptal edildi.")
    except RandevuHatasi as e:
        messages.error(request, str(e))
    return redirect("bekleme_talepleri")


@login_required
def bildirimler(request):
    sayfa = Paginator(Bildirim.objects.filter(kullanici=request.user), 15).get_page(request.GET.get("sayfa"))
    return render(request, "vatandas/bildirimler.html", {"sayfa": sayfa})


@login_required
def bildirim_ac(request, pk):
    b = get_object_or_404(Bildirim, pk=pk, kullanici=request.user)
    if not b.okundu:
        b.okundu = True
        b.save(update_fields=["okundu"])
    if b.link and url_has_allowed_host_and_scheme(b.link, allowed_hosts={request.get_host()}):
        return redirect(b.link)
    return redirect("bildirimler")


@login_required
@require_POST
def bildirimleri_okundu_yap(request):
    Bildirim.objects.filter(kullanici=request.user, okundu=False).update(okundu=True)
    return redirect("bildirimler")
