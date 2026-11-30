"""Hekim paneli, hastane yönetim paneli ve merkezi sistem yönetimi ekranları."""
from datetime import date, timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.denetim import denetim_kaydet
from accounts.models import DenetimKaydi, Kullanici, Rol
from accounts.yetki import YETKI_MATRISI, hastane_yoneticisi_gerekli, hekim_gerekli, sistem_yoneticisi_gerekli
from merkez.models import (CalismaPlani, Hastane, HastaneKlinik, Hekim, HekimAtama, Il, Izin, KapaliZaman,
                           MerkeziKural)
from randevu import services
from randevu.models import (ACIK_BEKLEME_DURUMLARI, AKTIF_DURUMLAR, BeklemeTalebi, Randevu, RandevuDurum)
from randevu.services import RandevuHatasi
from randevu.slotlar import simdi_yerel

from . import raporlar
from .forms import (CalismaPlaniFormu, HastaneKlinikFormu, HastaneYoneticisiFormu, HekimAtamaFormu, IzinFormu,
                    KapaliZamanFormu, MerkeziKuralFormu, RandevuFiltreFormu, RaporFiltreFormu, YeniHekimFormu,
                    hastane_hekimleri)


def _tarih(deger, varsayilan):
    try:
        return date.fromisoformat(deger)
    except (TypeError, ValueError):
        return varsayilan


def _post_islem(url, etiket, sinif="btn-outline-secondary", onay=None):
    return {"url": url, "etiket": etiket, "sinif": sinif, "post": True, "onay": onay}


def _link(url, etiket, sinif="btn-outline-primary"):
    return {"url": url, "etiket": etiket, "sinif": sinif, "post": False}


def _guvenli_geri(request, varsayilan):
    from django.utils.http import url_has_allowed_host_and_scheme

    geri = request.POST.get("geri") or request.GET.get("geri")
    if geri and url_has_allowed_host_and_scheme(geri, allowed_hosts={request.get_host()}):
        return geri
    return varsayilan


# ==========================================================================
# HEKİM PANELİ
# ==========================================================================
@hekim_gerekli
def hekim_takvim(request):
    hekim = request.user.hekim
    bugun = simdi_yerel().date()
    gorunum = request.GET.get("gorunum", "gun")
    tarih = _tarih(request.GET.get("tarih"), bugun)
    if gorunum == "hafta":
        bas = tarih - timedelta(days=tarih.weekday())
        bit = bas + timedelta(days=6)
        adim = 7
    else:
        gorunum, bas, bit, adim = "gun", tarih, tarih, 1

    randevular = list(
        Randevu.objects.filter(hekim=hekim, tarih__range=(bas, bit)).exclude(durum=RandevuDurum.IPTAL)
        .select_related("vatandas", "hastane", "klinik").order_by("tarih", "baslangic_saati"))
    planlar = list(hekim.calisma_planlari.filter(aktif=True).select_related("hastane", "klinik"))
    izinler = list(hekim.izinler.filter(baslangic_tarihi__lte=bit, bitis_tarihi__gte=bas))

    gunler = []
    d = bas
    while d <= bit:
        gunler.append({
            "tarih": d,
            "randevular": [r for r in randevular if r.tarih == d],
            "planlar": [p for p in planlar if p.gecerli_mi(d)],
            "izinler": [i for i in izinler if i.baslangic_tarihi <= d <= i.bitis_tarihi],
        })
        d += timedelta(days=1)

    ozet = {
        "toplam": len(randevular),
        "bekleyen": sum(1 for r in randevular if r.durum in AKTIF_DURUMLAR),
        "tamamlandi": sum(1 for r in randevular if r.durum == RandevuDurum.TAMAMLANDI),
        "gelmedi": sum(1 for r in randevular if r.durum == RandevuDurum.GELMEDI),
    }
    return render(request, "hekim/takvim.html", {
        "hekim": hekim, "gorunum": gorunum, "tarih": tarih, "bas": bas, "bit": bit, "gunler": gunler,
        "onceki": tarih - timedelta(days=adim), "sonraki": tarih + timedelta(days=adim), "bugun": bugun,
        "ozet": ozet, "planlar": planlar,
    })


@hekim_gerekli
@require_POST
def muayene_durumu(request, pk):
    r = get_object_or_404(Randevu, pk=pk, hekim=request.user.hekim)
    try:
        services.muayene_durumu_isle(r, request.user, request.POST.get("durum"), request=request)
        messages.success(request, f"{r.vatandas.get_full_name()} için durum: {r.get_durum_display()}")
    except RandevuHatasi as e:
        messages.error(request, str(e))
    return redirect(_guvenli_geri(request, reverse("hekim_takvim")))


# ==========================================================================
# HASTANE YÖNETİM PANELİ (tüm sorgular request.user.hastane ile sınırlıdır)
# ==========================================================================
def _h(request):
    return request.user.hastane


@hastane_yoneticisi_gerekli
def hastane_panel(request):
    h = _h(request)
    bugun = simdi_yerel().date()
    bugunku = Randevu.objects.filter(hastane=h, tarih=bugun)
    hafta = raporlar.doluluk(bugun, bugun + timedelta(days=6), hastane=h)
    acik_talep = raporlar.bekleme_sorgusu(bugun - timedelta(days=365), bugun, hastane=h) \
        .filter(durum__in=ACIK_BEKLEME_DURUMLARI).count()
    yaklasan_izin = Izin.objects.filter(hekim__atamalar__hastane=h, bitis_tarihi__gte=bugun) \
        .select_related("hekim__kullanici").distinct().order_by("baslangic_tarihi")[:5]
    return render(request, "panel/hastane_panel.html", {
        "hastane": h,
        "bugun_ozet": raporlar.ozet(bugunku),
        "hafta": hafta,
        "acik_talep": acik_talep,
        "klinik_sayisi": HastaneKlinik.objects.filter(hastane=h, aktif=True).count(),
        "hekim_sayisi": hastane_hekimleri(h).count(),
        "yaklasan_izin": yaklasan_izin,
        "seri": raporlar.zaman_serisi(Randevu.objects.filter(hastane=h, tarih__range=(bugun - timedelta(days=13),
                                                                                         bugun + timedelta(days=7)))),
    })


@hastane_yoneticisi_gerekli
def klinikler(request):
    h = _h(request)
    form = HastaneKlinikFormu(request.POST or None, hastane=h)
    if request.method == "POST" and form.is_valid():
        hk = HastaneKlinik.objects.create(hastane=h, klinik=form.cleaned_data["klinik"])
        denetim_kaydet(request.user, "HASTANE_KLINIK_EKLENDI", hk, str(hk), request=request)
        messages.success(request, f"{hk.klinik} kliniği eklendi.")
        return redirect("panel_klinikler")
    satirlar = []
    for hk in HastaneKlinik.objects.filter(hastane=h).select_related("klinik").annotate(
            hekim=Count("hastane__hekim_atamalari", filter=Q(hastane__hekim_atamalari__klinik_id=F("klinik_id"),
                                                             hastane__hekim_atamalari__aktif=True), distinct=True)):
        satirlar.append({
            "hucreler": [hk.klinik.ad, hk.hekim, "Aktif" if hk.aktif else "Pasif"],
            "islemler": [_post_islem(reverse("panel_klinik_durum", args=[hk.pk]),
                                     "Pasifleştir" if hk.aktif else "Aktifleştir",
                                     "btn-outline-warning" if hk.aktif else "btn-outline-success",
                                     "Klinik durumu değişecek. Emin misiniz?")],
        })
    return render(request, "panel/liste.html", {
        "baslik": "Klinikler", "aciklama": f"{h.ad} bünyesindeki klinikler.",
        "kolonlar": ["Klinik", "Aktif hekim ataması", "Durum"], "satirlar": satirlar, "ekle_formu": form,
        "ekle_baslik": "Klinik ekle",
    })


@hastane_yoneticisi_gerekli
@require_POST
def klinik_durum(request, pk):
    hk = get_object_or_404(HastaneKlinik, pk=pk, hastane=_h(request))
    hk.aktif = not hk.aktif
    hk.save(update_fields=["aktif"])
    denetim_kaydet(request.user, "HASTANE_KLINIK_DURUM", hk, f"aktif={hk.aktif}", request=request)
    if not hk.aktif:
        gelecek = Randevu.objects.filter(hastane=hk.hastane, klinik=hk.klinik, durum__in=AKTIF_DURUMLAR,
                                         tarih__gte=simdi_yerel().date()).count()
        if gelecek:
            messages.warning(request, f"Bu klinikte {gelecek} aktif randevu var. Yeni randevular engellendi; mevcut "
                                      "randevuları 'Randevular' ekranından yönetin.")
    messages.success(request, "Klinik durumu güncellendi.")
    return redirect("panel_klinikler")


@hastane_yoneticisi_gerekli
def hekimler(request):
    h = _h(request)
    satirlar = []
    for a in HekimAtama.objects.filter(hastane=h).select_related("hekim__kullanici", "klinik", "hekim__uzmanlik") \
            .order_by("-aktif", "hekim__kullanici__first_name"):
        satirlar.append({
            "hucreler": [str(a.hekim), a.klinik.ad, a.hekim.kullanici.username,
                         f"{a.baslangic_tarihi:%d.%m.%Y}" + (f" - {a.bitis_tarihi:%d.%m.%Y}" if a.bitis_tarihi else ""),
                         "Aktif" if a.aktif else "Pasif"],
            "islemler": [_post_islem(reverse("panel_atama_durum", args=[a.pk]),
                                     "Görevden al" if a.aktif else "Yeniden ata",
                                     "btn-outline-danger" if a.aktif else "btn-outline-success",
                                     "Görevden alınırsa bu atamaya ait çalışma planları pasifleşir ve gelecekteki "
                                     "randevu sahiplerine yeniden planlama bildirimi gider. Emin misiniz?"
                                     if a.aktif else None)],
        })
    return render(request, "panel/liste.html", {
        "baslik": "Hekimler ve atamalar",
        "aciklama": "Bir hekim farklı hastane ve kliniklerde görevlendirilebilir; hangi gün nerede çalışacağını "
                    "çalışma planı belirler.",
        "kolonlar": ["Hekim", "Klinik", "Kullanıcı adı", "Görev tarihi", "Durum"], "satirlar": satirlar,
        "butonlar": [_link(reverse("panel_hekim_yeni"), "+ Yeni hekim hesabı", "btn-primary"),
                     _link(reverse("panel_hekim_ata"), "Mevcut hekimi ata", "btn-outline-primary")],
    })


@hastane_yoneticisi_gerekli
def hekim_yeni(request):
    h = _h(request)
    form = YeniHekimFormu(request.POST or None, hastane=h)
    if request.method == "POST" and form.is_valid():
        cd = form.cleaned_data
        with transaction.atomic():
            u = Kullanici(username=cd["username"], first_name=cd["first_name"], last_name=cd["last_name"],
                          email=cd["email"], rol=Rol.HEKIM)
            u.set_password(cd["sifre"])
            u.save()
            hekim = Hekim.objects.create(kullanici=u, unvan=cd["unvan"], uzmanlik=cd["uzmanlik"])
            HekimAtama.objects.create(hekim=hekim, hastane=h, klinik=cd["uzmanlik"])
        denetim_kaydet(request.user, "HEKIM_OLUSTURULDU", hekim, str(hekim), request=request)
        messages.success(request, f"{hekim} oluşturuldu ve {cd['uzmanlik']} kliniğine atandı. Şimdi çalışma planı "
                                  "tanımlayabilirsiniz.")
        return redirect("panel_plan_yeni")
    return render(request, "panel/form.html", {"baslik": "Yeni hekim hesabı", "form": form,
                                               "geri": reverse("panel_hekimler")})


@hastane_yoneticisi_gerekli
def hekim_ata(request):
    h = _h(request)
    form = HekimAtamaFormu(request.POST or None, hastane=h)
    if request.method == "POST" and form.is_valid():
        cd = form.cleaned_data
        a = HekimAtama.objects.create(hekim=cd["hekim"], hastane=h, klinik=cd["klinik"],
                                      baslangic_tarihi=cd["baslangic_tarihi"], bitis_tarihi=cd["bitis_tarihi"])
        denetim_kaydet(request.user, "HEKIM_ATANDI", a, str(a), request=request)
        messages.success(request, f"{a} ataması yapıldı.")
        return redirect("panel_hekimler")
    return render(request, "panel/form.html", {"baslik": "Mevcut hekimi hastaneye ata", "form": form,
                                               "geri": reverse("panel_hekimler")})


@hastane_yoneticisi_gerekli
@require_POST
def atama_durum(request, pk):
    a = get_object_or_404(HekimAtama, pk=pk, hastane=_h(request))
    toplam_cakisan = 0
    with transaction.atomic():
        a.aktif = not a.aktif
        a.save(update_fields=["aktif"])
        if not a.aktif:
            for plan in CalismaPlani.objects.filter(hekim=a.hekim, hastane=a.hastane, klinik=a.klinik, aktif=True):
                plan.aktif = False
                toplam_cakisan += len(services.plan_kaydet(plan, request.user, request=request))
    denetim_kaydet(request.user, "ATAMA_DURUM", a, f"aktif={a.aktif}", request=request)
    if toplam_cakisan:
        messages.warning(request, f"{toplam_cakisan} gelecek randevu için vatandaşlara yeniden planlama bildirimi "
                                  "gönderildi.")
    messages.success(request, "Atama durumu güncellendi.")
    return redirect("panel_hekimler")


@hastane_yoneticisi_gerekli
def planlar(request):
    h = _h(request)
    qs = CalismaPlani.objects.filter(hastane=h).select_related("hekim__kullanici", "klinik") \
        .order_by("-aktif", "hekim__kullanici__first_name", "gun", "baslangic_saati")
    hekim_id = request.GET.get("hekim")
    if hekim_id:
        qs = qs.filter(hekim_id=hekim_id)
    satirlar = []
    for p in qs:
        mola = f"{p.mola_baslangic:%H:%M}-{p.mola_bitis:%H:%M}" if p.mola_baslangic else "-"
        satirlar.append({
            "hucreler": [str(p.hekim), p.klinik.ad, p.get_gun_display(),
                         f"{p.baslangic_saati:%H:%M}-{p.bitis_saati:%H:%M}", mola, f"{p.muayene_suresi} dk",
                         len(p.slot_zamanlari()), "Aktif" if p.aktif else "Pasif"],
            "islemler": [_link(reverse("panel_plan_duzenle", args=[p.pk]), "Düzenle")],
        })
    return render(request, "panel/liste.html", {
        "baslik": "Çalışma takvimi ve kontenjan",
        "aciklama": "Randevu slotları bu planlardan dinamik olarak hesaplanır. Günlük kapasite = slot sayısı "
                    "(veya girilen kapasite sınırı).",
        "kolonlar": ["Hekim", "Klinik", "Gün", "Saat", "Mola", "Muayene", "Günlük kapasite", "Durum"],
        "satirlar": satirlar,
        "butonlar": [_link(reverse("panel_plan_yeni"), "+ Yeni çalışma planı", "btn-primary")],
    })


def _cakisma_onayli_kaydet(request, form, cakisma_fn, kaydet_fn, baslik, geri, basari):
    """Çakışma varsa önce uyarı gösterir; kullanıcı onaylarsa kaydeder."""
    if request.method == "POST" and form.is_valid():
        cakisan = cakisma_fn(form.instance)
        if cakisan and not form.cleaned_data.get("onay"):
            form.data = form.data.copy()
            form.data["onay"] = "True"
            return render(request, "panel/form.html", {"baslik": baslik, "form": form, "geri": geri,
                                                       "cakisan": cakisan})
        sonuc = kaydet_fn(form.instance)
        if sonuc:
            messages.warning(request, f"{len(sonuc)} randevu sahibine yeniden planlama bildirimi gönderildi.")
        messages.success(request, basari)
        return redirect(geri)
    return render(request, "panel/form.html", {"baslik": baslik, "form": form, "geri": geri})


@hastane_yoneticisi_gerekli
def plan_form(request, pk=None):
    h = _h(request)
    plan = get_object_or_404(CalismaPlani, pk=pk, hastane=h) if pk else None
    form = CalismaPlaniFormu(request.POST or None, instance=plan, hastane=h)
    return _cakisma_onayli_kaydet(
        request, form, services.plan_degisikligi_cakismalari,
        lambda p: services.plan_kaydet(p, request.user, request=request),
        "Çalışma planını düzenle" if plan else "Yeni çalışma planı", reverse("panel_planlar"),
        "Çalışma planı kaydedildi.")


@hastane_yoneticisi_gerekli
def izinler(request):
    h = _h(request)
    bugun = simdi_yerel().date()
    qs = Izin.objects.filter(hekim__atamalar__hastane=h).select_related("hekim__kullanici").distinct() \
        .order_by("-baslangic_tarihi")
    satirlar = []
    for i in qs[:200]:
        saat = "Tam gün" if i.tam_gun else f"{i.baslangic_saati:%H:%M}-{i.bitis_saati:%H:%M}"
        satirlar.append({
            "hucreler": [str(i.hekim), i.get_tur_display(), f"{i.baslangic_tarihi:%d.%m.%Y}",
                         f"{i.bitis_tarihi:%d.%m.%Y}", saat, i.aciklama or "-"],
            "islemler": [_post_islem(reverse("panel_izin_sil", args=[i.pk]), "Sil", "btn-outline-danger",
                                     "İzin silinecek ve slotlar yeniden açılacak. Emin misiniz?")]
            if i.bitis_tarihi >= bugun else [],
        })
    return render(request, "panel/liste.html", {
        "baslik": "Hekim izinleri",
        "aciklama": "İzin tanımlandığında o aralık için yeni randevu verilmez; mevcut randevu sahiplerine yeniden "
                    "planlama bildirimi gönderilir.",
        "kolonlar": ["Hekim", "Tür", "Başlangıç", "Bitiş", "Saat", "Açıklama"], "satirlar": satirlar,
        "butonlar": [_link(reverse("panel_izin_yeni"), "+ Yeni izin", "btn-primary")],
    })


@hastane_yoneticisi_gerekli
def izin_yeni(request):
    h = _h(request)
    form = IzinFormu(request.POST or None, hastane=h)
    return _cakisma_onayli_kaydet(
        request, form,
        lambda i: list(services.izin_cakisan_randevular(i.hekim, i.baslangic_tarihi, i.bitis_tarihi,
                                                        i.baslangic_saati, i.bitis_saati)),
        lambda i: services.izin_kaydet(i, request.user, request=request),
        "Yeni izin tanımla", reverse("panel_izinler"), "İzin kaydedildi; izin süresince yeni randevu verilmeyecek.")


@hastane_yoneticisi_gerekli
@require_POST
def izin_sil(request, pk):
    i = get_object_or_404(Izin.objects.filter(hekim__atamalar__hastane=_h(request)).distinct(), pk=pk)
    denetim_kaydet(request.user, "IZIN_SILINDI", i, str(i), request=request)
    klinik_idler = list(i.hekim.atamalar.filter(aktif=True).values_list("klinik_id", flat=True))
    i.delete()
    for k in set(klinik_idler):
        services.bekleme_listesi_tara(klinik_id=k, yeniden_bildirim_saat=0)
    messages.success(request, "İzin silindi; açılan slotlar bekleme listesiyle eşleştirildi.")
    return redirect("panel_izinler")


def _kapali_cakisan(kz):
    qs = Randevu.objects.filter(hastane=kz.hastane, tarih=kz.tarih, durum__in=AKTIF_DURUMLAR)
    if kz.klinik_id:
        qs = qs.filter(klinik_id=kz.klinik_id)
    if kz.baslangic_saati and kz.bitis_saati:
        qs = qs.filter(baslangic_saati__lt=kz.bitis_saati, bitis_saati__gt=kz.baslangic_saati)
    return list(qs.select_related("vatandas", "hastane", "klinik", "hekim__kullanici"))


@hastane_yoneticisi_gerekli
def kapali_zamanlar(request):
    h = _h(request)
    bugun = simdi_yerel().date()
    qs = KapaliZaman.objects.filter(Q(hastane=h) | Q(hastane__isnull=True), tarih__gte=bugun - timedelta(days=30)) \
        .select_related("klinik", "hastane").order_by("tarih")
    satirlar = []
    for k in qs:
        saat = f"{k.baslangic_saati:%H:%M}-{k.bitis_saati:%H:%M}" if k.baslangic_saati else "Tam gün"
        satirlar.append({
            "hucreler": [f"{k.tarih:%d.%m.%Y}", k.ad, "Tüm sistem (resmi tatil)" if not k.hastane_id else
                         (k.klinik.ad if k.klinik_id else "Tüm hastane"), saat],
            "islemler": [_post_islem(reverse("panel_kapali_sil", args=[k.pk]), "Sil", "btn-outline-danger",
                                     "Silinsin mi?")] if k.hastane_id == h.pk else [],
        })
    return render(request, "panel/liste.html", {
        "baslik": "Tatil ve kapalı saatler",
        "aciklama": "Resmi tatiller sistem yöneticisi tarafından tanımlanır. Hastaneye veya kliniğe özel kapalı "
                    "saatleri buradan ekleyebilirsiniz.",
        "kolonlar": ["Tarih", "Ad", "Kapsam", "Saat"], "satirlar": satirlar,
        "butonlar": [_link(reverse("panel_kapali_yeni"), "+ Kapalı saat ekle", "btn-primary")],
    })


@hastane_yoneticisi_gerekli
def kapali_yeni(request):
    h = _h(request)
    form = KapaliZamanFormu(request.POST or None, hastane=h)

    def kaydet(kz):
        cakisan = _kapali_cakisan(kz)
        kz.save()
        denetim_kaydet(request.user, "KAPALI_ZAMAN_EKLENDI", kz, str(kz), request=request)
        services._yeniden_planlama_bildir(cakisan, "hastane kapalı saati")
        return cakisan

    resp = _cakisma_onayli_kaydet(request, form, _kapali_cakisan, kaydet, "Kapalı saat / tatil ekle",
                                  reverse("panel_kapali"), "Kapalı saat kaydedildi.")
    return resp


@hastane_yoneticisi_gerekli
@require_POST
def kapali_sil(request, pk):
    k = get_object_or_404(KapaliZaman, pk=pk, hastane=_h(request))
    denetim_kaydet(request.user, "KAPALI_ZAMAN_SILINDI", k, str(k), request=request)
    klinik_id = k.klinik_id
    k.delete()
    services.bekleme_listesi_tara(klinik_id=klinik_id, yeniden_bildirim_saat=0)
    messages.success(request, "Kapalı saat silindi.")
    return redirect("panel_kapali")


@hastane_yoneticisi_gerekli
def hastane_randevular(request):
    h = _h(request)
    bugun = simdi_yerel().date()
    form = RandevuFiltreFormu(request.GET or None, hastane=h)
    qs = Randevu.objects.filter(hastane=h).select_related("vatandas", "hekim__kullanici", "klinik")
    bas, bit = bugun, bugun + timedelta(days=7)
    if form.is_bound and form.is_valid():
        cd = form.cleaned_data
        bas, bit = cd["baslangic"] or bas, cd["bitis"] or bit
        if cd["klinik"]:
            qs = qs.filter(klinik=cd["klinik"])
        if cd["hekim"]:
            qs = qs.filter(hekim=cd["hekim"])
        if cd["durum"]:
            qs = qs.filter(durum=cd["durum"])
    qs = qs.filter(tarih__range=(bas, bit)).order_by("tarih", "baslangic_saati")
    sayfa = Paginator(qs, 25).get_page(request.GET.get("sayfa"))
    q = request.GET.copy()
    q.pop("sayfa", None)
    return render(request, "panel/randevular.html", {"form": form, "sayfa": sayfa, "bas": bas, "bit": bit,
                                                     "sorgu_ek": q.urlencode()})


@hastane_yoneticisi_gerekli
@require_POST
def hastane_randevu_iptal(request, pk):
    r = get_object_or_404(Randevu, pk=pk, hastane=_h(request))
    try:
        services.randevu_iptal(r, request.user, neden=request.POST.get("neden") or "Hastane tarafından iptal",
                               request=request)
        messages.success(request, "Randevu iptal edildi ve vatandaşa bildirim gönderildi.")
    except RandevuHatasi as e:
        messages.error(request, str(e))
    return redirect(_guvenli_geri(request, reverse("panel_randevular")))


def _rapor_ekrani(request, sistem=False):
    bugun = simdi_yerel().date()
    varsayilan = {"baslangic": (bugun - timedelta(days=29)).isoformat(), "bitis": bugun.isoformat(),
                  "periyot": "gun"}
    veri = request.GET if request.GET.get("baslangic") else varsayilan
    form = RaporFiltreFormu(veri, sistem=sistem)
    rapor = None
    if form.is_valid():
        cd = form.cleaned_data
        if sistem:
            hastane, il = cd.get("hastane"), cd.get("il")
        else:
            hastane, il = _h(request), None
        rapor = raporlar.rapor_olustur(cd["baslangic"], cd["bitis"], cd["periyot"], hastane=hastane, il=il)
        bicim = request.GET.get("bicim")
        if bicim in ("csv", "xlsx"):
            ad = f"randevu_raporu_{cd['baslangic']:%Y%m%d}_{cd['bitis']:%Y%m%d}"
            denetim_kaydet(request.user, "RAPOR_DISA_AKTARIM", aciklama=f"{bicim} {ad}", request=request)
            return raporlar.csv_yanit(rapor, ad) if bicim == "csv" else raporlar.excel_yanit(rapor, ad)
    from urllib.parse import urlencode

    if request.GET.get("baslangic"):
        q = request.GET.copy()
        q.pop("bicim", None)
        sorgu = q.urlencode()
    else:
        sorgu = urlencode(varsayilan)
    return render(request, "panel/raporlar.html", {
        "form": form, "rapor": rapor, "sistem": sistem, "sorgu": sorgu,
        "kapsam": "Tüm sistem" if sistem else _h(request).ad,
    })


@hastane_yoneticisi_gerekli
def hastane_raporlar(request):
    return _rapor_ekrani(request, sistem=False)


# ==========================================================================
# MERKEZİ SİSTEM YÖNETİMİ
# ==========================================================================
@sistem_yoneticisi_gerekli
def sistem_panel(request):
    bugun = simdi_yerel().date()
    sayilar = {
        "il": Il.objects.count(),
        "hastane": Hastane.objects.filter(aktif=True).count(),
        "hekim": Hekim.objects.filter(aktif=True).count(),
        "vatandas": Kullanici.objects.filter(rol=Rol.VATANDAS).count(),
        "bugun_randevu": Randevu.objects.filter(tarih=bugun).exclude(durum=RandevuDurum.IPTAL).count(),
        "aktif_randevu": Randevu.objects.filter(durum__in=AKTIF_DURUMLAR, tarih__gte=bugun).count(),
        "acik_talep": BeklemeTalebi.objects.filter(durum__in=ACIK_BEKLEME_DURUMLARI).count(),
    }
    son30 = Randevu.objects.filter(tarih__range=(bugun - timedelta(days=29), bugun))
    il_dagilim = list(Randevu.objects.filter(tarih__range=(bugun - timedelta(days=29), bugun + timedelta(days=15)))
                      .values("hastane__ilce__il__ad").annotate(toplam=Count("id")).order_by("-toplam"))
    return render(request, "panel/sistem_panel.html", {
        "sayilar": sayilar, "ozet": raporlar.ozet(son30), "seri": raporlar.zaman_serisi(son30),
        "hastane_yogunluk": raporlar.yogunluk(son30, "hastane")[:10], "il_dagilim": il_dagilim,
        "son_kayitlar": DenetimKaydi.objects.select_related("hastane")[:10],
        "yetki_matrisi": YETKI_MATRISI,
    })


@sistem_yoneticisi_gerekli
def sistem_raporlar(request):
    return _rapor_ekrani(request, sistem=True)


@sistem_yoneticisi_gerekli
def denetim_kayitlari(request):
    qs = DenetimKaydi.objects.select_related("hastane")
    q = request.GET.get("q", "").strip()
    islem = request.GET.get("islem", "")
    hastane = request.GET.get("hastane", "")
    if q:
        qs = qs.filter(Q(kullanici_adi__icontains=q) | Q(aciklama__icontains=q) | Q(ip_adresi__icontains=q))
    if islem:
        qs = qs.filter(islem=islem)
    if hastane:
        qs = qs.filter(hastane_id=hastane)
    islemler = DenetimKaydi.objects.order_by("islem").values_list("islem", flat=True).distinct()
    q_ek = request.GET.copy()
    q_ek.pop("sayfa", None)
    return render(request, "panel/denetim.html", {
        "sayfa": Paginator(qs, 30).get_page(request.GET.get("sayfa")), "islemler": islemler,
        "sorgu_ek": q_ek.urlencode(),
        "hastaneler": Hastane.objects.all(), "q": q, "secili_islem": islem, "secili_hastane": hastane,
    })


@sistem_yoneticisi_gerekli
def merkezi_kurallar(request):
    kural = MerkeziKural.al()
    form = MerkeziKuralFormu(request.POST or None, instance=kural)
    if request.method == "POST" and form.is_valid():
        form.save()
        denetim_kaydet(request.user, "MERKEZI_KURAL_GUNCELLENDI", kural,
                       ", ".join(f"{k}={v}" for k, v in form.cleaned_data.items()), request=request)
        messages.success(request, "Merkezi randevu kuralları güncellendi.")
        return redirect("sistem_kurallar")
    return render(request, "panel/form.html", {"baslik": "Merkezi randevu kuralları", "form": form,
                                               "geri": reverse("sistem_panel")})


@sistem_yoneticisi_gerekli
def yonetici_olustur(request):
    form = HastaneYoneticisiFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        u = form.save()
        denetim_kaydet(request.user, "HASTANE_YONETICISI_OLUSTURULDU", u, f"{u.username} -> {u.hastane}",
                       request=request, hastane=u.hastane)
        messages.success(request, f"{u.get_full_name()} hastane yöneticisi olarak oluşturuldu.")
        return redirect("sistem_panel")
    return render(request, "panel/form.html", {"baslik": "Hastane yöneticisi hesabı oluştur", "form": form,
                                               "geri": reverse("sistem_panel")})


@sistem_yoneticisi_gerekli
@require_POST
def sistem_gorev_calistir(request, gorev):
    if gorev == "bekleme":
        s = services.bekleme_listesi_tara()
        messages.success(request, f"Bekleme listesi tarandı: {s['bildirilen']} bildirim, {s['suresi_dolan']} talep "
                                  "süresi doldu.")
    elif gorev == "hatirlatma":
        n = services.hatirlatmalari_gonder()
        messages.success(request, f"{n} randevu hatırlatması gönderildi.")
    denetim_kaydet(request.user, "ZAMANLANMIS_GOREV", aciklama=gorev, request=request)
    return redirect("sistem_panel")
