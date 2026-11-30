"""Randevu iş kuralları (servis katmanı).

Web görünümleri ve REST API aynı fonksiyonları çağırır; böylece iş
kuralları tek yerde tutulur.
"""
import logging
from datetime import datetime, timedelta
from urllib.parse import urlencode

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from accounts.denetim import denetim_kaydet
from accounts.models import Rol
from merkez.models import CalismaPlani, Hekim, MerkeziKural

from .bildirim import bildirim_gonder
from .models import (ACIK_BEKLEME_DURUMLARI, AKTIF_DURUMLAR, BeklemeDurum, BeklemeTalebi, BildirimTur, GeciciTutma,
                     Randevu, RandevuDurum, yaklasan_q)
from .slotlar import bos_slotlari_bul, simdi_yerel, slot_dogrula

logger = logging.getLogger("randevu")


class RandevuHatasi(Exception):
    """İş kuralı ihlali; mesajı kullanıcıya gösterilebilir."""


def randevu_metni(r):
    return (f"{r.tarih:%d.%m.%Y} {r.baslangic_saati:%H:%M} - {r.hastane.ad} / "
            f"{r.klinik.ad} / {r.hekim}")


def _randevu_baslangici(r):
    return datetime.combine(r.tarih, r.baslangic_saati)


# --------------------------------------------------------------------------
# Randevu oluşturma
# --------------------------------------------------------------------------
def _kural_kontrolu(vatandas, klinik_id, tarih, baslangic, kural, onceki=None):
    """Merkezi randevu kuralları (aktif randevu sınırları, aynı saat, gelmeme cezası)."""
    # Tarihi geçmiş (sonucu girilmemiş) randevular sınırlara sayılmaz
    aktif = Randevu.objects.filter(yaklasan_q(simdi_yerel()), vatandas=vatandas)
    if onceki is not None:
        aktif = aktif.exclude(pk=onceki.pk)
    if aktif.count() >= kural.toplam_aktif_randevu_limiti:
        raise RandevuHatasi(f"En fazla {kural.toplam_aktif_randevu_limiti} aktif randevunuz olabilir.")
    if aktif.filter(klinik_id=klinik_id).count() >= kural.ayni_klinik_aktif_randevu_limiti:
        raise RandevuHatasi("Bu klinikte zaten aktif bir randevunuz var. Değiştirmek için mevcut randevunuzu "
                            "kullanın.")
    if aktif.filter(tarih=tarih, baslangic_saati=baslangic).exists():
        raise RandevuHatasi("Aynı tarih ve saatte başka bir randevunuz var.")
    if kural.gelmeme_ceza_gun:
        sinir = simdi_yerel().date() - timedelta(days=kural.gelmeme_ceza_gun)
        if Randevu.objects.filter(vatandas=vatandas, klinik_id=klinik_id, durum=RandevuDurum.GELMEDI,
                                  tarih__gte=sinir).exists():
            raise RandevuHatasi(f"Son {kural.gelmeme_ceza_gun} gün içinde bu klinikteki randevunuza "
                                "gitmediğiniz için yeni randevu alamazsınız.")


def randevu_olustur(vatandas, hekim_id, hastane_id, klinik_id, tarih, baslangic,
                    bekleme_talebi=None, onceki=None, request=None, bildir=True):
    if not getattr(vatandas, "vatandas_mi", False):
        raise RandevuHatasi("Yalnızca vatandaş hesapları randevu alabilir.")
    kural = MerkeziKural.al()

    with transaction.atomic():
        # Hekim satırını kilitle (PostgreSQL'de aynı hekime yönelik eş zamanlı
        # rezervasyonları sıraya sokar; SQLite yazmaları zaten tek tek işler).
        list(Hekim.objects.select_for_update().filter(pk=hekim_id))

        slot = slot_dogrula(hekim_id, hastane_id, klinik_id, tarih, baslangic)
        if slot is None:
            raise RandevuHatasi("Seçilen saat randevuya açık değil (geçmiş, kapalı, izinli ya da plan dışı).")
        if slot.dolu:
            raise RandevuHatasi("Seçilen saat dolu ya da şu anda başka bir kullanıcı tarafından onaylanıyor. "
                                "Lütfen başka bir saat seçin.")

        _kural_kontrolu(vatandas, klinik_id, tarih, baslangic, kural, onceki=onceki)

        try:
            with transaction.atomic():  # savepoint: IntegrityError dış işlemi bozmasın
                # Vatandaş onayı saat seçiminden sonraki onay ekranında (geçici tutma) alındığı için
                # randevu doğrudan "Onaylandı" durumunda oluşur; ayrıca katılım teyidi istenmez.
                r = Randevu.objects.create(
                    vatandas=vatandas, hekim_id=hekim_id, hastane_id=hastane_id, klinik_id=klinik_id,
                    tarih=tarih, baslangic_saati=slot.baslangic, bitis_saati=slot.bitis,
                    onceki_randevu=onceki, bekleme_talebi=bekleme_talebi,
                    durum=RandevuDurum.ONAYLANDI, onay_zamani=timezone.now(),
                )
        except IntegrityError:
            # Veritabanı tekillik kısıtı: aynı slot eş zamanlı olarak başkasına verildi
            raise RandevuHatasi("Bu saat az önce başka bir kullanıcı tarafından alındı. Lütfen başka bir saat seçin.")

        # Vatandaşın bu klinikteki açık bekleme talepleri karşılanmış sayılır
        BeklemeTalebi.objects.filter(vatandas=vatandas, klinik_id=klinik_id, durum__in=ACIK_BEKLEME_DURUMLARI) \
            .update(durum=BeklemeDurum.KARSILANDI, karsilanma_zamani=timezone.now())

    r = Randevu.objects.select_related("hastane", "klinik", "hekim__kullanici").get(pk=r.pk)
    denetim_kaydet(vatandas, "RANDEVU_OLUSTURULDU", r, randevu_metni(r), request=request)
    if bildir:
        bildirim_gonder(vatandas, BildirimTur.RANDEVU_OLUSTURULDU, "Randevunuz oluşturuldu",
                        f"Randevunuz oluşturuldu ve onaylandı: {randevu_metni(r)}. Randevu saatinden önce "
                        f"hatırlatma bildirimi alacaksınız.",
                        randevu=r, link=reverse("randevularim"))
    return r


# --------------------------------------------------------------------------
# İptal ve değiştirme
# --------------------------------------------------------------------------
def _iptal_yetkisi(randevu, kullanici):
    if kullanici.sistem_yoneticisi_mi:
        return
    if kullanici.rol == Rol.VATANDAS and randevu.vatandas_id == kullanici.pk:
        return
    if kullanici.rol == Rol.HASTANE_YONETICISI and randevu.hastane_id == kullanici.hastane_id:
        return
    raise RandevuHatasi("Bu randevuyu iptal etme yetkiniz yok.")


def _vatandas_sure_kontrolu(randevu):
    kural = MerkeziKural.al()
    if _randevu_baslangici(randevu) - simdi_yerel() < timedelta(hours=kural.iptal_son_saat):
        raise RandevuHatasi(f"Randevuya {kural.iptal_son_saat} saatten az kaldığı için işlem yapılamaz.")


def randevu_iptal(randevu, kullanici, neden="", request=None, slotu_ac=True):
    _iptal_yetkisi(randevu, kullanici)
    if not randevu.aktif_mi:
        raise RandevuHatasi("Yalnızca aktif randevular iptal edilebilir.")
    if kullanici.rol == Rol.VATANDAS:
        _vatandas_sure_kontrolu(randevu)

    with transaction.atomic():
        r = Randevu.objects.select_for_update().get(pk=randevu.pk)
        if not r.aktif_mi:
            raise RandevuHatasi("Randevu zaten iptal edilmiş veya işlenmiş.")
        r.durum = RandevuDurum.IPTAL
        r.iptal_zamani = timezone.now()
        r.iptal_nedeni = neden or ("Vatandaş tarafından iptal" if kullanici.rol == Rol.VATANDAS
                                   else "Hastane tarafından iptal")
        r.iptal_eden = kullanici
        r.save(update_fields=["durum", "iptal_zamani", "iptal_nedeni", "iptal_eden", "guncelleme_zamani"])

    denetim_kaydet(kullanici, "RANDEVU_IPTAL", r, f"{randevu_metni(r)} | {r.iptal_nedeni}", request=request)
    ek = "" if kullanici.pk == r.vatandas_id else f" Neden: {r.iptal_nedeni}"
    bildirim_gonder(r.vatandas, BildirimTur.RANDEVU_IPTAL, "Randevunuz iptal edildi",
                    f"Randevunuz iptal edildi: {randevu_metni(r)}.{ek}", randevu=r, link=reverse("randevu_ara"))
    if slotu_ac:
        # Kontenjan yeniden açıldı: bekleme listesini değerlendir
        bekleme_listesi_esle(r.hekim_id, r.hastane, r.klinik_id, r.tarih)
    return r


def randevu_degistir(randevu, vatandas, hekim_id, hastane_id, klinik_id, tarih, baslangic, request=None):
    _degisiklik_kontrolu(randevu, vatandas, klinik_id)

    with transaction.atomic():
        eski = Randevu.objects.select_for_update().get(pk=randevu.pk)
        eski.durum = RandevuDurum.IPTAL
        eski.iptal_zamani = timezone.now()
        eski.iptal_nedeni = "Randevu değişikliği"
        eski.iptal_eden = vatandas
        eski.save(update_fields=["durum", "iptal_zamani", "iptal_nedeni", "iptal_eden", "guncelleme_zamani"])
        # Yeni randevu oluşturulamazsa tüm işlem geri alınır (eski randevu korunur)
        yeni = randevu_olustur(vatandas, hekim_id, hastane_id, klinik_id, tarih, baslangic,
                               onceki=eski, request=request, bildir=False)

    denetim_kaydet(vatandas, "RANDEVU_DEGISTIRILDI", yeni, f"{randevu_metni(eski)} -> {randevu_metni(yeni)}",
                   request=request)
    bildirim_gonder(vatandas, BildirimTur.RANDEVU_DEGISTI, "Randevunuz değiştirildi",
                    f"Eski: {randevu_metni(eski)}\nYeni: {randevu_metni(yeni)}", randevu=yeni,
                    link=reverse("randevularim"))
    bekleme_listesi_esle(eski.hekim_id, eski.hastane, eski.klinik_id, eski.tarih)
    return yeni


# --------------------------------------------------------------------------
# Hekim: muayene durumu
# --------------------------------------------------------------------------
def muayene_durumu_isle(randevu, hekim_kullanici, durum, request=None):
    if durum not in (RandevuDurum.TAMAMLANDI, RandevuDurum.GELMEDI):
        raise RandevuHatasi("Geçersiz durum.")
    if randevu.hekim.kullanici_id != hekim_kullanici.pk:
        raise RandevuHatasi("Bu randevu size ait değil.")
    if randevu.durum == RandevuDurum.IPTAL:
        raise RandevuHatasi("İptal edilmiş randevu işlenemez.")
    if randevu.tarih > simdi_yerel().date():
        raise RandevuHatasi("Gelecek tarihli randevu için muayene durumu girilemez.")
    eski = randevu.durum
    randevu.durum = durum
    randevu.save(update_fields=["durum", "guncelleme_zamani"])
    denetim_kaydet(hekim_kullanici, "MUAYENE_DURUMU", randevu, f"{eski} -> {durum}", request=request)
    if durum == RandevuDurum.GELMEDI:
        kural = MerkeziKural.al()
        bildirim_gonder(randevu.vatandas, BildirimTur.MUAYENE_DURUMU, "Randevunuza gelmediniz",
                        f"{randevu_metni(randevu)} randevunuza gelmediğiniz kaydedildi. "
                        f"{kural.gelmeme_ceza_gun} gün boyunca bu klinikten randevu alamazsınız.",
                        randevu=randevu)
    return randevu


# --------------------------------------------------------------------------
# Bekleme listesi
# --------------------------------------------------------------------------
def talep_kriterleri(talep):
    return dict(il=talep.il_id, ilce=talep.ilce_id, hastane=talep.hastane_id,
                klinik=talep.klinik_id, hekim=talep.hekim_id)


def talep_icin_slotlar(talep):
    bugun = simdi_yerel().date()
    return bos_slotlari_bul(baslangic=max(talep.baslangic_tarihi, bugun), bitis=talep.bitis_tarihi,
                            **talep_kriterleri(talep))


def talep_arama_linki(talep):
    params = {k: v for k, v in talep_kriterleri(talep).items() if v}
    params.update(baslangic=talep.baslangic_tarihi.isoformat(), bitis=talep.bitis_tarihi.isoformat(),
                  talep=talep.pk)
    return f"{reverse('randevu_ara')}?{urlencode(params)}"


def bekleme_talebi_olustur(vatandas, klinik, baslangic_tarihi, bitis_tarihi, il=None, ilce=None,
                           hastane=None, hekim=None, request=None):
    if not getattr(vatandas, "vatandas_mi", False):
        raise RandevuHatasi("Yalnızca vatandaşlar talep açabilir.")
    kural = MerkeziKural.al()
    bugun = simdi_yerel().date()
    if baslangic_tarihi < bugun:
        raise RandevuHatasi("Başlangıç tarihi bugünden önce olamaz.")
    if bitis_tarihi < baslangic_tarihi:
        raise RandevuHatasi("Bitiş tarihi başlangıçtan önce olamaz.")
    if (bitis_tarihi - baslangic_tarihi).days > kural.bekleme_talebi_maks_gun:
        raise RandevuHatasi(f"Talep aralığı en fazla {kural.bekleme_talebi_maks_gun} gün olabilir.")
    if hekim is not None and not hekim.atamalar.filter(klinik=klinik, aktif=True).exists():
        raise RandevuHatasi("Seçilen hekim bu klinikte hizmet vermiyor.")
    if hastane is not None:
        ilce = hastane.ilce
    if ilce is not None:
        il = ilce.il
    if BeklemeTalebi.objects.filter(vatandas=vatandas, klinik=klinik, durum__in=ACIK_BEKLEME_DURUMLARI).exists():
        raise RandevuHatasi("Bu klinik için zaten açık bir talebiniz var.")
    if Randevu.objects.filter(yaklasan_q(simdi_yerel()), vatandas=vatandas, klinik=klinik).exists():
        raise RandevuHatasi("Bu klinikte aktif randevunuz bulunduğu için talep açamazsınız.")

    talep = BeklemeTalebi(vatandas=vatandas, klinik=klinik, il=il, ilce=ilce, hastane=hastane, hekim=hekim,
                          baslangic_tarihi=baslangic_tarihi, bitis_tarihi=bitis_tarihi)
    if talep_icin_slotlar(talep):
        raise RandevuHatasi("Kriterlerinize uygun boş randevu bulunuyor; talep açmak yerine doğrudan randevu "
                            "alabilirsiniz.")
    talep.save()
    denetim_kaydet(vatandas, "BEKLEME_TALEBI_OLUSTURULDU", talep, str(talep), request=request)
    bildirim_gonder(vatandas, BildirimTur.GENEL, "Randevu talebiniz alındı",
                    f"{klinik.ad} için {baslangic_tarihi:%d.%m.%Y}-{bitis_tarihi:%d.%m.%Y} aralığındaki talebiniz "
                    "kaydedildi. Uygun bir saat açıldığında size bildirim göndereceğiz; randevuyu siz seçip "
                    "onaylayacaksınız.", bekleme_talebi=talep, link=reverse("bekleme_talepleri"))
    return talep


def bekleme_talebi_iptal(talep, vatandas, request=None):
    if talep.vatandas_id != vatandas.pk:
        raise RandevuHatasi("Bu talep size ait değil.")
    if not talep.acik_mi:
        raise RandevuHatasi("Talep zaten kapalı.")
    talep.durum = BeklemeDurum.IPTAL
    talep.save(update_fields=["durum"])
    denetim_kaydet(vatandas, "BEKLEME_TALEBI_IPTAL", talep, request=request)
    return talep


def _bekleme_bildir(talep, aciklama):
    bildirim_gonder(
        talep.vatandas, BildirimTur.BEKLEME_UYGUN, "Talebinize uygun randevu açıldı",
        f"{talep.klinik.ad} için talebinize uygun boş saat açıldı: {aciklama}. Randevu otomatik "
        "oluşturulmaz; bağlantıdan uygun saati seçip onaylamanız gerekir. Boş saatler ilk onaylayana verilir.",
        bekleme_talebi=talep, link=talep_arama_linki(talep),
    )
    talep.durum = BeklemeDurum.BILDIRILDI
    talep.son_bildirim_zamani = timezone.now()
    talep.bildirim_sayisi += 1
    talep.save(update_fields=["durum", "son_bildirim_zamani", "bildirim_sayisi"])


def bekleme_listesi_esle(hekim_id, hastane, klinik_id, tarih):
    """Yeni açılan bir slotu (iptal / değişiklik) uygun bekleme talepleriyle eşleştirir.

    Talepler oluşturulma sırasına göre (FIFO) değerlendirilir; en fazla
    merkezi kuraldaki kişi sayısı kadar talebe bildirim gönderilir.
    """
    kural = MerkeziKural.al()
    if tarih < simdi_yerel().date():
        return 0
    talepler = (
        BeklemeTalebi.objects.filter(durum__in=ACIK_BEKLEME_DURUMLARI, klinik_id=klinik_id,
                                     baslangic_tarihi__lte=tarih, bitis_tarihi__gte=tarih)
        .filter(Q(hekim__isnull=True) | Q(hekim_id=hekim_id))
        .filter(Q(hastane__isnull=True) | Q(hastane_id=hastane.pk))
        .filter(Q(ilce__isnull=True) | Q(ilce_id=hastane.ilce_id))
        .filter(Q(il__isnull=True) | Q(il_id=hastane.ilce.il_id))
        .select_related("vatandas", "klinik")
        .order_by("olusturma_zamani", "pk")  # FIFO: ilk açılan talep önce bildirilir
    )
    sayi = 0
    for talep in talepler[: kural.bekleme_bildirim_kisi_sayisi]:
        _bekleme_bildir(talep, f"{tarih:%d.%m.%Y} - {hastane.ad}")
        sayi += 1
    if sayi:
        logger.info("Açılan slot için %s bekleme talebine bildirim gönderildi", sayi)
    return sayi


def bekleme_listesi_tara(klinik_id=None, yeniden_bildirim_saat=6):
    """Tüm açık talepleri tarar: süresi dolanları kapatır, uygun slot bulunanlara bildirim gönderir.

    Yeni çalışma planı eklendiğinde, izin silindiğinde veya periyodik olarak
    (yönetim komutu) çağrılır.
    """
    bugun = simdi_yerel().date()
    qs = BeklemeTalebi.objects.filter(durum__in=ACIK_BEKLEME_DURUMLARI).select_related("vatandas", "klinik")
    if klinik_id:
        qs = qs.filter(klinik_id=klinik_id)
    sure_dolan = qs.filter(bitis_tarihi__lt=bugun).update(durum=BeklemeDurum.SURESI_DOLDU)
    bildirilen = 0
    esik = timezone.now() - timedelta(hours=yeniden_bildirim_saat)
    for talep in qs.filter(bitis_tarihi__gte=bugun):
        if talep.son_bildirim_zamani and talep.son_bildirim_zamani > esik:
            continue
        slotlar = talep_icin_slotlar(talep)
        if slotlar:
            ilk = slotlar[0]
            _bekleme_bildir(talep, f"{len(slotlar)} boş saat, ilki {ilk.tarih:%d.%m.%Y} {ilk.baslangic:%H:%M} "
                                   f"- {ilk.hastane_adi}")
            bildirilen += 1
    return {"suresi_dolan": sure_dolan, "bildirilen": bildirilen}


# --------------------------------------------------------------------------
# Takvim değişiklikleri: izin ve çalışma planı
# --------------------------------------------------------------------------
def izin_cakisan_randevular(hekim, baslangic_tarihi, bitis_tarihi, baslangic_saati=None, bitis_saati=None):
    qs = Randevu.objects.filter(hekim=hekim, durum__in=AKTIF_DURUMLAR,
                                tarih__range=(baslangic_tarihi, bitis_tarihi))
    if baslangic_saati and bitis_saati:
        qs = qs.filter(baslangic_saati__lt=bitis_saati, bitis_saati__gt=baslangic_saati)
    return qs.select_related("vatandas", "hastane", "klinik", "hekim__kullanici").order_by("tarih", "baslangic_saati")


def _yeniden_planlama_bildir(randevular, sebep):
    for r in randevular:
        bildirim_gonder(r.vatandas, BildirimTur.YENIDEN_PLANLAMA, "Randevunuz için yeniden planlama gerekli",
                        f"{randevu_metni(r)} randevunuz {sebep} nedeniyle gerçekleştirilemeyecek. Lütfen "
                        "randevunuzu değiştirin veya iptal edin.", randevu=r, link=reverse("randevularim"))


def izin_kaydet(izin, kullanici, request=None):
    """İzni kaydeder; çakışan randevuların sahiplerine yeniden planlama bildirimi gönderir.

    Yeni randevular izin süresince slot üretilmediği için otomatik engellenir.
    """
    cakisan = list(izin_cakisan_randevular(izin.hekim, izin.baslangic_tarihi, izin.bitis_tarihi,
                                           izin.baslangic_saati, izin.bitis_saati))
    izin.olusturan = kullanici
    izin.save()
    denetim_kaydet(kullanici, "IZIN_TANIMLANDI", izin, f"{izin} | çakışan randevu: {len(cakisan)}", request=request)
    _yeniden_planlama_bildir(cakisan, "hekim izni")
    return cakisan


def plan_degisikligi_cakismalari(plan):
    """Kaydedilmemiş plan değişikliği sonrası artık geçerli olmayacak gelecek randevuları döndürür."""
    if not plan.pk:
        return []
    eski = CalismaPlani.objects.get(pk=plan.pk)
    bugun = simdi_yerel().date()
    adaylar = Randevu.objects.filter(hekim_id=eski.hekim_id, hastane_id=eski.hastane_id, klinik_id=eski.klinik_id,
                                     durum__in=AKTIF_DURUMLAR, tarih__gte=bugun) \
        .select_related("vatandas", "hastane", "klinik", "hekim__kullanici").order_by("tarih", "baslangic_saati")
    yeni_zamanlar = {bas for bas, _ in plan.slot_zamanlari()} if plan.aktif else set()
    cakisan = []
    for r in adaylar:
        if not eski.gecerli_mi(r.tarih):
            continue  # bu randevu başka bir plana ait
        ayni_yer = (plan.hekim_id, plan.hastane_id, plan.klinik_id) == (r.hekim_id, r.hastane_id, r.klinik_id)
        if not (ayni_yer and plan.gecerli_mi(r.tarih) and r.baslangic_saati in yeni_zamanlar):
            cakisan.append(r)
    return cakisan


def plan_kaydet(plan, kullanici, request=None):
    yeni = plan.pk is None
    cakisan = plan_degisikligi_cakismalari(plan)
    plan.save()
    denetim_kaydet(kullanici, "PLAN_EKLENDI" if yeni else "PLAN_GUNCELLENDI", plan,
                   f"{plan} | çakışan randevu: {len(cakisan)}", request=request)
    _yeniden_planlama_bildir(cakisan, "çalışma takvimi değişikliği")
    # Yeni slotlar açılmış olabilir: bu kliniğin bekleme taleplerini değerlendir
    bekleme_listesi_tara(klinik_id=plan.klinik_id, yeniden_bildirim_saat=0)
    return cakisan


# --------------------------------------------------------------------------
# Hatırlatma
# --------------------------------------------------------------------------
def hatirlatmalari_gonder():
    kural = MerkeziKural.al()
    simdi = simdi_yerel()
    sinir = simdi + timedelta(hours=kural.hatirlatma_saat_once)
    adaylar = Randevu.objects.filter(durum__in=AKTIF_DURUMLAR, hatirlatma_gonderildi=False,
                                     tarih__gte=simdi.date(), tarih__lte=sinir.date()) \
        .select_related("vatandas", "hastane", "klinik", "hekim__kullanici")
    sayi = 0
    for r in adaylar:
        bas = _randevu_baslangici(r)
        if not (simdi < bas <= sinir):
            continue
        bildirim_gonder(r.vatandas, BildirimTur.HATIRLATMA, "Yaklaşan randevu hatırlatması",
                        f"Yaklaşan randevunuz: {randevu_metni(r)}.", randevu=r, link=reverse("randevularim"))
        r.hatirlatma_gonderildi = True
        r.save(update_fields=["hatirlatma_gonderildi"])
        sayi += 1
    return sayi


# --------------------------------------------------------------------------
# Geçici tutma: seçilen saat onay ekranında kısa süre vatandaşa ayrılır
# --------------------------------------------------------------------------
def suresi_dolan_tutmalari_temizle():
    """Süresi geçmiş geçici tutmaları siler; silinen kayıt sayısını döndürür."""
    silinen, _ = GeciciTutma.objects.filter(son_gecerlilik__lte=timezone.now()).delete()
    return silinen


def _degisiklik_kontrolu(randevu, vatandas, klinik_id):
    if randevu.vatandas_id != vatandas.pk:
        raise RandevuHatasi("Bu randevu size ait değil.")
    if not randevu.aktif_mi:
        raise RandevuHatasi("Yalnızca aktif randevular değiştirilebilir.")
    if int(klinik_id) != randevu.klinik_id:
        raise RandevuHatasi("Değişiklik yalnızca aynı klinik içinde yapılabilir.")
    _vatandas_sure_kontrolu(randevu)


def slot_tut(vatandas, hekim_id, hastane_id, klinik_id, tarih, baslangic, degistirilen=None, bekleme_talebi=None):
    """Seçilen saati merkezi kuraldaki süre kadar vatandaş adına ayırır.

    Bu sürede saat başkalarına dolu görünür. Vatandaşın önceki geçici tutması varsa
    bırakılır (bir kişi aynı anda tek saat tutabilir). Randevu kuralları burada da
    kontrol edilir; böylece vatandaş onay ekranına geçmeden olası engeli öğrenir.
    """
    if not getattr(vatandas, "vatandas_mi", False):
        raise RandevuHatasi("Yalnızca vatandaş hesapları randevu alabilir.")
    if degistirilen is not None:
        _degisiklik_kontrolu(degistirilen, vatandas, klinik_id)
    kural = MerkeziKural.al()

    with transaction.atomic():
        list(Hekim.objects.select_for_update().filter(pk=hekim_id))
        suresi_dolan_tutmalari_temizle()
        GeciciTutma.objects.filter(vatandas=vatandas).delete()

        slot = slot_dogrula(hekim_id, hastane_id, klinik_id, tarih, baslangic)
        if slot is None:
            raise RandevuHatasi("Seçilen saat randevuya açık değil (geçmiş, kapalı, izinli ya da plan dışı).")
        if slot.dolu:
            raise RandevuHatasi("Seçilen saat dolu ya da şu anda başka bir kullanıcı tarafından onaylanıyor. "
                                "Lütfen başka bir saat seçin.")
        _kural_kontrolu(vatandas, klinik_id, tarih, slot.baslangic, kural, onceki=degistirilen)
        try:
            with transaction.atomic():
                tutma = GeciciTutma.objects.create(
                    vatandas=vatandas, hekim_id=hekim_id, hastane_id=hastane_id, klinik_id=klinik_id,
                    tarih=tarih, baslangic_saati=slot.baslangic, bitis_saati=slot.bitis,
                    degistirilen_randevu=degistirilen, bekleme_talebi=bekleme_talebi,
                    son_gecerlilik=timezone.now() + timedelta(minutes=kural.gecici_tutma_dakika),
                )
        except IntegrityError:
            raise RandevuHatasi("Bu saat az önce başka bir kullanıcı tarafından seçildi. Lütfen başka bir saat seçin.")
    return GeciciTutma.objects.select_related("hekim__kullanici", "hastane", "klinik").get(pk=tutma.pk)


def tutma_birak(tutma_id, vatandas):
    """Vatandaşın 'Vazgeç' demesi: saat hemen serbest kalır."""
    GeciciTutma.objects.filter(pk=tutma_id, vatandas=vatandas).delete()


def tutmayi_onayla(tutma_id, vatandas, request=None):
    """Onay süresi içindeki tutmayı gerçek randevuya (ya da randevu değişikliğine) çevirir."""
    tutma = GeciciTutma.objects.filter(pk=tutma_id, vatandas=vatandas).first()
    dakika = MerkeziKural.al().gecici_tutma_dakika
    sure_doldu = (f"{dakika} dakikalık onay süresi doldu ve saat serbest bırakıldı. "
                  "Lütfen saati yeniden seçin.")
    if tutma is None:
        raise RandevuHatasi(sure_doldu)
    if not tutma.gecerli_mi:
        tutma.delete()
        raise RandevuHatasi(sure_doldu)

    with transaction.atomic():
        # Tutma silinip randevu aynı işlemde oluşturulur; randevu oluşturulamazsa
        # işlem geri alınır ve tutma (kalan süresiyle) korunur.
        GeciciTutma.objects.filter(pk=tutma.pk).delete()
        if tutma.degistirilen_randevu_id:
            eski = Randevu.objects.get(pk=tutma.degistirilen_randevu_id)
            return randevu_degistir(eski, vatandas, tutma.hekim_id, tutma.hastane_id, tutma.klinik_id,
                                    tutma.tarih, tutma.baslangic_saati, request=request)
        return randevu_olustur(vatandas, tutma.hekim_id, tutma.hastane_id, tutma.klinik_id, tutma.tarih,
                               tutma.baslangic_saati, bekleme_talebi=tutma.bekleme_talebi, request=request)
