"""Dinamik randevu slotu hesaplama.

Slotlar veritabanında saklanmaz; çalışma planı, izinler, tatil/kapalı
saatler ve mevcut randevulardan her sorguda hesaplanır. Böylece takvim
değişiklikleri anında yansır ve "hayalet slot" oluşmaz.

Algoritma (her tarih d ve her plan p için):
  1. p, d gününde geçerli mi? (hafta günü, geçerlilik aralığı, aktiflik)
  2. p.slot_zamanlari(): başlangıçtan bitişe muayene süresi adımıyla
     ilerle, molaya denk gelen slotları atla, günlük kapasite kadar kes.
  3. Geçmişte kalan slotları ele.
  4. Hekim izni veya hastane/klinik kapalı saati ile kesişenleri ele.
  5. İptal edilmemiş randevusu olan ya da onay ekranında başka bir vatandaş
     adına geçici olarak tutulan (süresi dolmamış) slotları "dolu" işaretle (veya ele).
Karmaşıklık: O(gün sayısı × plan sayısı × plan başına slot); izin, tatil
ve dolu slotlar tek sorguda önceden çekilip sözlük/kümeye konur.
"""
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta

from django.db.models import F
from django.utils import timezone

from merkez.models import CalismaPlani, Izin, KapaliZaman, MerkeziKural

from .models import GeciciTutma, Randevu, RandevuDurum


def simdi_yerel():
    """Yerel saat diliminde, saat dilimi bilgisi olmayan 'şimdi'."""
    return timezone.localtime().replace(tzinfo=None, microsecond=0)


def _id(x):
    if x in (None, ""):
        return None
    return getattr(x, "pk", x)


@dataclass(frozen=True)
class Slot:
    hekim_id: int
    hekim_adi: str
    hastane_id: int
    hastane_adi: str
    klinik_id: int
    klinik_adi: str
    tarih: date
    baslangic: time
    bitis: time
    dolu: bool = False

    @property
    def anahtar(self):
        return f"{self.hekim_id}|{self.hastane_id}|{self.klinik_id}|{self.tarih.isoformat()}|{self.baslangic:%H:%M}"

    def sozluk(self):
        d = asdict(self)
        d["tarih"] = self.tarih.isoformat()
        d["baslangic"] = self.baslangic.strftime("%H:%M")
        d["bitis"] = self.bitis.strftime("%H:%M")
        return d


def plan_sorgusu(il=None, ilce=None, hastane=None, klinik=None, hekim=None):
    """Randevuya açık (aktif hekim, aktif hastane-klinik, aktif atama) çalışma planları."""
    qs = CalismaPlani.objects.filter(
        aktif=True, hekim__aktif=True, hastane__aktif=True, klinik__aktif=True,
        hastane__hastane_klinikleri__klinik_id=F("klinik_id"),
        hastane__hastane_klinikleri__aktif=True,
    ).filter(
        hekim__atamalar__hastane_id=F("hastane_id"),
        hekim__atamalar__klinik_id=F("klinik_id"),
        hekim__atamalar__aktif=True,
    )
    if _id(il):
        qs = qs.filter(hastane__ilce__il_id=_id(il))
    if _id(ilce):
        qs = qs.filter(hastane__ilce_id=_id(ilce))
    if _id(hastane):
        qs = qs.filter(hastane_id=_id(hastane))
    if _id(klinik):
        qs = qs.filter(klinik_id=_id(klinik))
    if _id(hekim):
        qs = qs.filter(hekim_id=_id(hekim))
    return qs.select_related("hekim__kullanici", "hastane", "klinik").distinct()


def slot_uret(planlar, baslangic, bitis, simdi=None, dolu_dahil=False, gecmis_dahil=False, tutmalar_dahil=True):
    """tutmalar_dahil: süresi dolmamış geçici tutmalar da dolu sayılır (raporlarda False)."""
    planlar = list(planlar)
    if not planlar or baslangic > bitis:
        return []
    hekim_idler = {p.hekim_id for p in planlar}

    izinler = defaultdict(list)
    for iz in Izin.objects.filter(hekim_id__in=hekim_idler, baslangic_tarihi__lte=bitis, bitis_tarihi__gte=baslangic):
        izinler[iz.hekim_id].append(iz)

    kapalilar = defaultdict(list)
    for k in KapaliZaman.objects.filter(tarih__range=(baslangic, bitis)):
        kapalilar[k.tarih].append(k)

    dolu = set(
        Randevu.objects.filter(hekim_id__in=hekim_idler, tarih__range=(baslangic, bitis))
        .exclude(durum=RandevuDurum.IPTAL)
        .values_list("hekim_id", "tarih", "baslangic_saati")
    )
    if tutmalar_dahil:
        dolu |= set(
            GeciciTutma.objects.filter(hekim_id__in=hekim_idler, tarih__range=(baslangic, bitis),
                                       son_gecerlilik__gt=timezone.now())
            .values_list("hekim_id", "tarih", "baslangic_saati")
        )

    zamanlar = {p.pk: p.slot_zamanlari() for p in planlar}
    sonuc = []
    gun = baslangic
    while gun <= bitis:
        for p in planlar:
            if not p.gecerli_mi(gun):
                continue
            for bas, bit in zamanlar[p.pk]:
                if not gecmis_dahil and simdi is not None and datetime.combine(gun, bas) <= simdi:
                    continue
                if any(iz.kapsar(gun, bas, bit) for iz in izinler[p.hekim_id]):
                    continue
                if any(k.kapsar(p.hastane_id, p.klinik_id, gun, bas, bit) for k in kapalilar[gun]):
                    continue
                d = (p.hekim_id, gun, bas) in dolu
                if d and not dolu_dahil:
                    continue
                sonuc.append(Slot(
                    hekim_id=p.hekim_id, hekim_adi=str(p.hekim),
                    hastane_id=p.hastane_id, hastane_adi=p.hastane.ad,
                    klinik_id=p.klinik_id, klinik_adi=p.klinik.ad,
                    tarih=gun, baslangic=bas, bitis=bit, dolu=d,
                ))
        gun += timedelta(days=1)
    sonuc.sort(key=lambda s: (s.tarih, s.baslangic, s.hekim_adi))
    return sonuc


def randevu_penceresi():
    """Randevu alınabilecek tarih aralığı (bugün .. bugün + merkezi limit)."""
    kural = MerkeziKural.al()
    bugun = simdi_yerel().date()
    return bugun, bugun + timedelta(days=kural.ileri_tarih_gun_limiti)


def bos_slotlari_bul(il=None, ilce=None, hastane=None, klinik=None, hekim=None, baslangic=None, bitis=None):
    pencere_bas, pencere_bit = randevu_penceresi()
    bas = max(baslangic or pencere_bas, pencere_bas)
    bit = min(bitis or pencere_bit, pencere_bit)
    if bas > bit:
        return []
    planlar = plan_sorgusu(il=il, ilce=ilce, hastane=hastane, klinik=klinik, hekim=hekim)
    return slot_uret(planlar, bas, bit, simdi=simdi_yerel())


def slot_dogrula(hekim_id, hastane_id, klinik_id, tarih, baslangic):
    """Verilen slot bugün itibarıyla randevuya açık bir plan slotu mu? (dolu olsa bile döner)"""
    pencere_bas, pencere_bit = randevu_penceresi()
    if not (pencere_bas <= tarih <= pencere_bit):
        return None
    planlar = plan_sorgusu(hastane=hastane_id, klinik=klinik_id, hekim=hekim_id)
    for s in slot_uret(planlar, tarih, tarih, simdi=simdi_yerel(), dolu_dahil=True):
        if s.baslangic == baslangic:
            return s
    return None


def slotlari_grupla(slotlar):
    """Arayüz için: tarih -> hekim -> slot listesi."""
    gruplar = {}
    for s in slotlar:
        gruplar.setdefault(s.tarih, {}).setdefault((s.hekim_id, s.hekim_adi, s.hastane_adi, s.klinik_adi), []).append(s)
    return gruplar
