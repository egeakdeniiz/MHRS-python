"""Raporlama ve analiz: randevu sayıları, yoğunluk, doluluk, iptal/gelmeme ve bekleme metrikleri."""
import csv
import io
from datetime import timedelta

from django.db.models import Count, F, Q
from django.db.models.functions import TruncMonth, TruncWeek
from django.http import HttpResponse

from merkez.models import HastaneKlinik
from randevu.models import AKTIF_DURUMLAR, BeklemeDurum, BeklemeTalebi, Randevu, RandevuDurum
from randevu.slotlar import plan_sorgusu, slot_uret

MAKS_DOLULUK_GUN = 62


def _oran(pay, payda):
    return round(100.0 * pay / payda, 1) if payda else 0.0


def randevu_sorgusu(baslangic, bitis, hastane=None, il=None):
    qs = Randevu.objects.filter(tarih__range=(baslangic, bitis))
    if hastane is not None:
        qs = qs.filter(hastane=hastane)
    if il is not None:
        qs = qs.filter(hastane__ilce__il=il)
    return qs


def _durum_sayilari():
    return dict(
        toplam=Count("id"),
        aktif=Count("id", filter=Q(durum__in=AKTIF_DURUMLAR)),
        tamamlandi=Count("id", filter=Q(durum=RandevuDurum.TAMAMLANDI)),
        iptal=Count("id", filter=Q(durum=RandevuDurum.IPTAL)),
        gelmedi=Count("id", filter=Q(durum=RandevuDurum.GELMEDI)),
    )


def ozet(qs):
    o = qs.aggregate(**_durum_sayilari())
    sonuclanan = o["tamamlandi"] + o["gelmedi"]
    o["iptal_orani"] = _oran(o["iptal"], o["toplam"])
    o["gelmeme_orani"] = _oran(o["gelmedi"], sonuclanan)
    o["tamamlanma_orani"] = _oran(o["tamamlandi"], sonuclanan)
    return o


def zaman_serisi(qs, periyot="gun"):
    if periyot == "hafta":
        qs = qs.annotate(donem=TruncWeek("tarih"))
    elif periyot == "ay":
        qs = qs.annotate(donem=TruncMonth("tarih"))
    else:
        qs = qs.annotate(donem=F("tarih"))
    satirlar = qs.values("donem").annotate(**_durum_sayilari()).order_by("donem")
    sonuc = []
    for s in satirlar:
        d = s["donem"]
        d = d.date() if hasattr(d, "date") and callable(d.date) else d
        etiket = d.strftime("%m.%Y") if periyot == "ay" else d.strftime("%d.%m.%Y")
        sonuc.append({**s, "donem": etiket})
    return sonuc


def yogunluk(qs, alan):
    if alan == "hastane":
        satirlar = qs.values("hastane_id", ad=F("hastane__ad"))
    elif alan == "klinik":
        satirlar = qs.values("klinik_id", ad=F("klinik__ad"))
    else:
        satirlar = qs.values("hekim_id", "hekim__unvan", "hekim__kullanici__first_name",
                             "hekim__kullanici__last_name")
    satirlar = satirlar.annotate(**_durum_sayilari()).order_by("-toplam")
    sonuc = []
    for s in satirlar:
        if alan == "hekim":
            s["ad"] = f"{s['hekim__unvan']} {s['hekim__kullanici__first_name']} {s['hekim__kullanici__last_name']}"
        s["iptal_orani"] = _oran(s["iptal"], s["toplam"])
        s["gelmeme_orani"] = _oran(s["gelmedi"], s["tamamlandi"] + s["gelmedi"])
        sonuc.append(s)
    return sonuc


def doluluk(baslangic, bitis, hastane=None, il=None):
    """Kontenjan doluluğu: planlardan üretilen toplam slot sayısına karşı dolu slot sayısı (klinik bazında)."""
    bitis = min(bitis, baslangic + timedelta(days=MAKS_DOLULUK_GUN))
    planlar = plan_sorgusu(il=il, hastane=hastane)
    slotlar = slot_uret(planlar, baslangic, bitis, dolu_dahil=True, gecmis_dahil=True, tutmalar_dahil=False)
    tablo = {}
    for s in slotlar:
        anahtar = (s.hastane_adi, s.klinik_adi)
        t = tablo.setdefault(anahtar, {"hastane": s.hastane_adi, "klinik": s.klinik_adi, "kapasite": 0, "dolu": 0})
        t["kapasite"] += 1
        t["dolu"] += int(s.dolu)
    sonuc = sorted(tablo.values(), key=lambda x: (x["hastane"], x["klinik"]))
    for t in sonuc:
        t["bos"] = t["kapasite"] - t["dolu"]
        t["oran"] = _oran(t["dolu"], t["kapasite"])
    toplam_kap = sum(t["kapasite"] for t in sonuc)
    toplam_dolu = sum(t["dolu"] for t in sonuc)
    return {"satirlar": sonuc, "kapasite": toplam_kap, "dolu": toplam_dolu, "oran": _oran(toplam_dolu, toplam_kap),
            "bitis": bitis}


def bekleme_sorgusu(baslangic, bitis, hastane=None, il=None):
    qs = BeklemeTalebi.objects.filter(olusturma_zamani__date__range=(baslangic, bitis))
    if hastane is not None:
        klinikler = HastaneKlinik.objects.filter(hastane=hastane).values("klinik_id")
        qs = qs.filter(
            Q(hastane=hastane)
            | (Q(hastane__isnull=True) & Q(klinik_id__in=klinikler)
               & (Q(ilce__isnull=True) | Q(ilce_id=hastane.ilce_id))
               & (Q(il__isnull=True) | Q(il_id=hastane.ilce.il_id)))
        )
    if il is not None:
        qs = qs.filter(Q(il=il) | Q(il__isnull=True))
    return qs


def bekleme_metrikleri(qs):
    m = qs.aggregate(
        toplam=Count("id"),
        acik=Count("id", filter=Q(durum__in=[BeklemeDurum.AKTIF, BeklemeDurum.BILDIRILDI])),
        bildirilen=Count("id", filter=Q(bildirim_sayisi__gt=0)),
        karsilanan=Count("id", filter=Q(durum=BeklemeDurum.KARSILANDI)),
        iptal=Count("id", filter=Q(durum=BeklemeDurum.IPTAL)),
        suresi_dolan=Count("id", filter=Q(durum=BeklemeDurum.SURESI_DOLDU)),
    )
    # Ortalama karşılanma süresi (veritabanından bağımsız olması için Python'da hesaplanır)
    sureler = [
        (k - o).total_seconds() / 3600
        for o, k in qs.filter(durum=BeklemeDurum.KARSILANDI, karsilanma_zamani__isnull=False)
        .values_list("olusturma_zamani", "karsilanma_zamani")
    ]
    m["ortalama_karsilanma_saat"] = round(sum(sureler) / len(sureler), 1) if sureler else None
    m["karsilanma_orani"] = _oran(m["karsilanan"], m["toplam"])
    m["klinik_bazinda"] = list(qs.values(ad=F("klinik__ad")).annotate(toplam=Count("id")).order_by("-toplam")[:10])
    return m


def rapor_olustur(baslangic, bitis, periyot="gun", hastane=None, il=None):
    qs = randevu_sorgusu(baslangic, bitis, hastane=hastane, il=il)
    return {
        "baslangic": baslangic, "bitis": bitis, "periyot": periyot,
        "ozet": ozet(qs),
        "seri": zaman_serisi(qs, periyot),
        "hastane_yogunluk": yogunluk(qs, "hastane") if hastane is None else [],
        "klinik_yogunluk": yogunluk(qs, "klinik"),
        "hekim_yogunluk": yogunluk(qs, "hekim")[:20],
        "doluluk": doluluk(baslangic, bitis, hastane=hastane, il=il),
        "bekleme": bekleme_metrikleri(bekleme_sorgusu(baslangic, bitis, hastane=hastane, il=il)),
    }


# --------------------------------------------------------------------------
# Dışa aktarım
# --------------------------------------------------------------------------
def _tablolar(r):
    o = r["ozet"]
    yield "Özet", ["Metrik", "Değer"], [
        ["Dönem", f"{r['baslangic']:%d.%m.%Y} - {r['bitis']:%d.%m.%Y}"],
        ["Toplam randevu", o["toplam"]], ["Aktif", o["aktif"]], ["Tamamlandı", o["tamamlandi"]],
        ["İptal", o["iptal"]], ["Gelmedi", o["gelmedi"]], ["İptal oranı (%)", o["iptal_orani"]],
        ["Gelmeme oranı (%)", o["gelmeme_orani"]], ["Tamamlanma oranı (%)", o["tamamlanma_orani"]],
        ["Kontenjan doluluk (%)", r["doluluk"]["oran"]],
        ["Bekleme talebi", r["bekleme"]["toplam"]], ["Karşılanan talep", r["bekleme"]["karsilanan"]],
    ]
    yield "Zaman serisi", ["Dönem", "Toplam", "Aktif", "Tamamlandı", "İptal", "Gelmedi"], [
        [s["donem"], s["toplam"], s["aktif"], s["tamamlandi"], s["iptal"], s["gelmedi"]] for s in r["seri"]]
    if r["hastane_yogunluk"]:
        yield "Hastane yoğunluğu", ["Hastane", "Toplam", "Tamamlandı", "İptal", "Gelmedi", "İptal %"], [
            [s["ad"], s["toplam"], s["tamamlandi"], s["iptal"], s["gelmedi"], s["iptal_orani"]]
            for s in r["hastane_yogunluk"]]
    yield "Klinik yoğunluğu", ["Klinik", "Toplam", "Tamamlandı", "İptal", "Gelmedi", "İptal %"], [
        [s["ad"], s["toplam"], s["tamamlandi"], s["iptal"], s["gelmedi"], s["iptal_orani"]]
        for s in r["klinik_yogunluk"]]
    yield "Hekim yoğunluğu", ["Hekim", "Toplam", "Tamamlandı", "İptal", "Gelmedi", "Gelmeme %"], [
        [s["ad"], s["toplam"], s["tamamlandi"], s["iptal"], s["gelmedi"], s["gelmeme_orani"]]
        for s in r["hekim_yogunluk"]]
    yield "Kontenjan doluluk", ["Hastane", "Klinik", "Kapasite", "Dolu", "Boş", "Doluluk %"], [
        [s["hastane"], s["klinik"], s["kapasite"], s["dolu"], s["bos"], s["oran"]]
        for s in r["doluluk"]["satirlar"]]


def csv_yanit(r, dosya_adi):
    tampon = io.StringIO()
    tampon.write("﻿")  # Excel'in Türkçe karakterleri doğru açması için BOM
    yazici = csv.writer(tampon, delimiter=";")
    for baslik, kolonlar, satirlar in _tablolar(r):
        yazici.writerow([f"## {baslik}"])
        yazici.writerow(kolonlar)
        yazici.writerows(satirlar)
        yazici.writerow([])
    yanit = HttpResponse(tampon.getvalue(), content_type="text/csv; charset=utf-8")
    yanit["Content-Disposition"] = f'attachment; filename="{dosya_adi}.csv"'
    return yanit


def excel_yanit(r, dosya_adi):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    wb.remove(wb.active)
    for baslik, kolonlar, satirlar in _tablolar(r):
        ws = wb.create_sheet(baslik[:31])
        ws.append(kolonlar)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F6FB2")
        for s in satirlar:
            ws.append(s)
        for i, _ in enumerate(kolonlar, start=1):
            harf = ws.cell(row=1, column=i).column_letter
            ws.column_dimensions[harf].width = 22 if i > 1 else 36
    tampon = io.BytesIO()
    wb.save(tampon)
    yanit = HttpResponse(tampon.getvalue(),
                         content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    yanit["Content-Disposition"] = f'attachment; filename="{dosya_adi}.xlsx"'
    return yanit
