"""Test verisi yükler: il/ilçe/hastane/klinik SQL dosyasından; hekimler, planlar,
kullanıcılar, geçmiş/gelecek randevular, izin, tatil ve bekleme talepleri.

Kullanım:  python manage.py ornek_veri_yukle [--sifirla]
"""
import random
from datetime import date, time, timedelta

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Kullanici, Rol
from accounts.validators import sentetik_tc_uret
from merkez.sql_yukleyici import sql_dosyasi_yukle
from merkez.models import (CalismaPlani, Hastane, HastaneKlinik, Hekim, HekimAtama, Ilce, Izin, KapaliZaman,
                           Klinik, MerkeziKural)
from randevu import services
from randevu.models import Randevu, RandevuDurum
from randevu.slotlar import plan_sorgusu, simdi_yerel, slot_uret

# İl, ilçe, hastane ve klinik verisi SQL dosyasından gelir: veri/il_ilce_hastane.sql
# (hastane adları gerçek kamu hastanelerinden; hekim, vatandaş ve randevu verileri tamamen sentetiktir).
ADLAR = ["Ayşe", "Mehmet", "Fatma", "Ahmet", "Zeynep", "Mustafa", "Elif", "Emre", "Merve", "Burak", "Selin", "Can",
         "Deniz", "Ece", "Hakan", "İrem", "Kerem", "Leyla", "Murat", "Nazlı", "Oğuz", "Pınar", "Serkan", "Tuğba",
         "Umut", "Yasemin", "Barış", "Ceren", "Doğan", "Gizem"]
SOYADLAR = ["Yılmaz", "Kaya", "Demir", "Şahin", "Çelik", "Yıldız", "Aydın", "Öztürk", "Arslan", "Doğan", "Kılıç",
            "Aslan", "Çetin", "Kara", "Koç", "Kurt", "Özdemir", "Polat", "Erdoğan", "Güneş"]

VATANDAS_SIFRE = "Vatandas123!"
HEKIM_SIFRE = "Hekim123!"
YONETICI_SIFRE = "Yonetici123!"
ADMIN_SIFRE = "Admin123!"

# Hayali örnek hekim (gerçek bir kişi değildir). Diğer örnek verilerin ve sabit giriş bilgilerinin
# değişmemesi için ana döngüye katılmaz; tüm veriler oluştuktan sonra ayrı tohumlu üreticiyle eklenir.
ESTETIK_KLINIK = "Plastik, Rekonstrüktif ve Estetik Cerrahi"
ESTETIK_HASTANE = "Bakırköy Dr. Sadi Konuk Eğitim ve Araştırma Hastanesi"
ESTETIK_KADI = "ertugrul.kirac"


class Command(BaseCommand):
    help = "Sentetik test verisi yükler."

    def add_arguments(self, parser):
        parser.add_argument("--sifirla", action="store_true", help="Önce veritabanındaki tüm veriyi siler.")
        parser.add_argument("--vatandas", type=int, default=80)

    def handle(self, *args, **opts):
        if opts["sifirla"]:
            call_command("flush", interactive=False, verbosity=0)
        if Hastane.objects.exists():
            self.stdout.write(self.style.WARNING("Veri zaten var. Yeniden yüklemek için --sifirla kullanın."))
            return
        self.rng = random.Random(42)
        # Yükleme sırasında oluşan bildirim e-postaları konsolu doldurmasın
        from django.conf import settings
        settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
        with transaction.atomic():
            self._kurallar()
            self._yapi()
            self._kullanicilar(opts["vatandas"])
            self._hekimler_ve_planlar()
            self._izin_ve_tatil()
            self._gecmis_randevular()
        self._gelecek_randevular()
        self._bekleme_senaryosu()
        with transaction.atomic():
            self._estetik_hekimi()
        self._ornek_bekleme_talepleri()
        n = services.hatirlatmalari_gonder()
        self._ozet(n)

    # ------------------------------------------------------------------
    def _kurallar(self):
        MerkeziKural.al()

    def _yapi(self):
        sql_dosyasi_yukle()
        self.ilceler = {i.ad: i for i in Ilce.objects.select_related("il")}
        self.klinikler = {k.ad: k for k in Klinik.objects.all()}
        self.hastaneler = list(Hastane.objects.order_by("pk"))

    def _kullanici(self, username, ad, soyad, rol, sifre, **ek):
        # Şifre özeti her şifre için bir kez hesaplanır (yüzlerce kullanıcıda yüklemeyi hızlandırır)
        self._ozetler = getattr(self, "_ozetler", {})
        if sifre not in self._ozetler:
            from django.contrib.auth.hashers import make_password
            self._ozetler[sifre] = make_password(sifre)
        u = Kullanici(username=username, first_name=ad, last_name=soyad, rol=rol,
                      email=f"{username}@test.local", password=self._ozetler[sifre], **ek)
        u.save()
        return u

    def _kullanicilar(self, vatandas_sayisi):
        admin = self._kullanici("admin", "Sistem", "Yöneticisi", Rol.SISTEM_YONETICISI, ADMIN_SIFRE)
        admin.is_superuser = True
        admin.save()
        for i, h in enumerate(self.hastaneler, start=1):
            self._kullanici(f"yonetici{i}", self.rng.choice(ADLAR), self.rng.choice(SOYADLAR),
                            Rol.HASTANE_YONETICISI, YONETICI_SIFRE, hastane=h)
        # Vatandaşlar ayrı ve sabit tohumlu üreticiden gelir: hastane/hekim sayısı değişse de
        # T.C. numaraları, adlar ve diğer bilgiler her yüklemede aynı kalır.
        vrng = random.Random(2026)
        self.vatandaslar = []
        kullanilan = set()
        for i in range(vatandas_sayisi):
            tc = sentetik_tc_uret(vrng)
            while tc in kullanilan:
                tc = sentetik_tc_uret(vrng)
            kullanilan.add(tc)
            u = self._kullanici(tc, vrng.choice(ADLAR), vrng.choice(SOYADLAR), Rol.VATANDAS, VATANDAS_SIFRE,
                                tc_kimlik_no=tc, telefon=f"05{vrng.randint(30, 59)}{vrng.randint(1000000, 9999999)}",
                                dogum_tarihi=date(vrng.randint(1950, 2005), vrng.randint(1, 12),
                                                  vrng.randint(1, 28)),
                                cinsiyet=vrng.choice(["K", "E"]), eposta_bildirim=(i % 3 == 0))
            self.vatandaslar.append(u)

    def _hekimler_ve_planlar(self):
        sayac = 0
        self.hekimler = []
        for h in self.hastaneler:
            for hk in HastaneKlinik.objects.filter(hastane=h).select_related("klinik").order_by("pk"):
                if hk.klinik.ad == ESTETIK_KLINIK:
                    continue  # bu klinikteki hekim _estetik_hekimi() ile ayrıca eklenir
                buyuk = HastaneKlinik.objects.filter(hastane=h).count() >= 10
                hekim_sayisi = 2 if (buyuk and hk.klinik.ad in ("Dahiliye", "Göz Hastalıkları")) else 1
                for _ in range(hekim_sayisi):
                    sayac += 1
                    u = self._kullanici(f"hekim{sayac}", self.rng.choice(ADLAR), self.rng.choice(SOYADLAR),
                                        Rol.HEKIM, HEKIM_SIFRE)
                    hekim = Hekim.objects.create(kullanici=u, uzmanlik=hk.klinik,
                                                 unvan=self.rng.choice(["Uzm. Dr.", "Uzm. Dr.", "Doç. Dr.",
                                                                        "Prof. Dr.", "Dr. Öğr. Üyesi"]))
                    HekimAtama.objects.create(hekim=hekim, hastane=h, klinik=hk.klinik,
                                              baslangic_tarihi=date.today() - timedelta(days=365))
                    self.hekimler.append(hekim)
                    sure = 10 if hk.klinik.ad == "Dermatoloji" else (20 if hk.klinik.ad == "Psikiyatri" else 15)
                    # Senaryo 2 için: ilk hastanenin dermatoloji kliniği çok düşük kapasiteli
                    kisitli = (h == self.hastaneler[0] and hk.klinik.ad == "Dermatoloji")
                    gunler = [1, 3] if kisitli else [0, 1, 2, 3, 4]
                    for g in gunler:
                        CalismaPlani.objects.create(
                            hekim=hekim, hastane=h, klinik=hk.klinik, gun=g,
                            baslangic_saati=time(8, 30), bitis_saati=time(16, 30),
                            mola_baslangic=time(12, 0), mola_bitis=time(13, 0), muayene_suresi=sure,
                            gunluk_kapasite=3 if kisitli else None,
                            gecerlilik_baslangic=date.today() - timedelta(days=60))
        # Bir hekimin haftanın bazı günleri başka hastanede çalışması (çoklu atama örneği)
        kaynak = Hastane.objects.get(ad="Haydarpaşa Numune Eğitim ve Araştırma Hastanesi")
        hedef = Hastane.objects.get(ad="Bakırköy Dr. Sadi Konuk Eğitim ve Araştırma Hastanesi")
        gezici = Hekim.objects.filter(uzmanlik__ad="Kardiyoloji", atamalar__hastane=kaynak).first()
        if gezici:
            HekimAtama.objects.create(hekim=gezici, hastane=hedef, klinik=gezici.uzmanlik)
            CalismaPlani.objects.filter(hekim=gezici, gun=4).delete()
            CalismaPlani.objects.create(hekim=gezici, hastane=hedef, klinik=gezici.uzmanlik, gun=4,
                                        baslangic_saati=time(9, 0), bitis_saati=time(13, 0), muayene_suresi=15,
                                        gecerlilik_baslangic=date.today() - timedelta(days=60))
            self.gezici = gezici

    def _izin_ve_tatil(self):
        bugun = simdi_yerel().date()
        hekim = Hekim.objects.filter(uzmanlik__ad="Dahiliye").first()
        Izin.objects.create(hekim=hekim, tur=Izin.Tur.YILLIK, baslangic_tarihi=bugun + timedelta(days=5),
                            bitis_tarihi=bugun + timedelta(days=7), aciklama="Örnek yıllık izin")
        KapaliZaman.objects.create(ad="Örnek resmi tatil (test)", tarih=bugun + timedelta(days=12))
        KapaliZaman.objects.create(ad="Bina bakım çalışması", tarih=bugun + timedelta(days=3),
                                   hastane=self.hastaneler[3], baslangic_saati=time(13, 0),
                                   bitis_saati=time(16, 30))

    def _gecmis_randevular(self):
        """Raporlar için son 30 günün randevuları (doğrudan model ile, geçmiş tarihli)."""
        bugun = simdi_yerel().date()
        # "Gelmedi" kayıtları ceza süresinden eski tarihlere konur; aksi halde örnek vatandaşlar
        # yeni randevu alamaz ve demo senaryoları çalışmaz.
        ceza_siniri = bugun - timedelta(days=MerkeziKural.al().gelmeme_ceza_gun + 1)
        slotlar = slot_uret(plan_sorgusu(), bugun - timedelta(days=30), bugun - timedelta(days=1),
                            gecmis_dahil=True)
        kayitlar = []
        for s in slotlar:
            if self.rng.random() > 0.15:
                continue
            x = self.rng.random()
            durum = (RandevuDurum.TAMAMLANDI if x < 0.78 else RandevuDurum.GELMEDI if x < 0.86
                     else RandevuDurum.IPTAL)
            if durum == RandevuDurum.GELMEDI and s.tarih >= ceza_siniri:
                durum = RandevuDurum.TAMAMLANDI
            kayitlar.append(Randevu(
                vatandas=self.rng.choice(self.vatandaslar), hekim_id=s.hekim_id, hastane_id=s.hastane_id,
                klinik_id=s.klinik_id, tarih=s.tarih, baslangic_saati=s.baslangic, bitis_saati=s.bitis,
                durum=durum, iptal_nedeni="Vatandaş tarafından iptal" if durum == RandevuDurum.IPTAL else ""))
        Randevu.objects.bulk_create(kayitlar, batch_size=1000)
        self.gecmis_sayisi = len(kayitlar)

    def _gelecek_randevular(self):
        """Gelecek randevular iş kurallarından geçirilerek servis katmanıyla oluşturulur."""
        self.gelecek_sayisi = 0
        klinik_listesi = list(Klinik.objects.filter(hastane_klinikleri__isnull=False).exclude(ad=ESTETIK_KLINIK)
                              .distinct())
        # Her klinik için onu sunan hastaneler; arama tek hastanede yapılır (çok hastanede yükleme hızlı kalır)
        klinik_hastaneleri = {k.pk: list(Hastane.objects.filter(hastane_klinikleri__klinik=k)) for k in klinik_listesi}
        for v in self.vatandaslar:
            for klinik in self.rng.sample(klinik_listesi, 3):
                hastane = self.rng.choice(klinik_hastaneleri[klinik.pk])
                slotlar = services.bos_slotlari_bul(hastane=hastane, klinik=klinik)
                if not slotlar:
                    continue
                s = self.rng.choice(slotlar[: max(1, len(slotlar) // 2)])
                try:
                    services.randevu_olustur(v, s.hekim_id, s.hastane_id, s.klinik_id, s.tarih, s.baslangic,
                                             bildir=self.rng.random() < 0.3)
                    # Eski katılım teyidi adımı kaldırıldı; rastgele sayı dizisi (ve örnek veriler) aynı kalsın
                    self.rng.random()
                    self.gelecek_sayisi += 1
                except services.RandevuHatasi:
                    pass

    def _bekleme_senaryosu(self):
        """Senaryo 2: Kadıköy dermatoloji kliniğini doldur, kalan vatandaşlar için bekleme talebi aç."""
        h = self.hastaneler[0]
        derm = self.klinikler["Dermatoloji"]
        bosta = [v for v in self.vatandaslar
                 if not Randevu.objects.filter(vatandas=v, klinik=derm, durum__in=["OLUSTURULDU", "ONAYLANDI"]).exists()]
        for s in services.bos_slotlari_bul(hastane=h, klinik=derm):
            if not bosta:
                break
            try:
                services.randevu_olustur(bosta.pop(), s.hekim_id, s.hastane_id, s.klinik_id, s.tarih, s.baslangic,
                                         bildir=False)
            except services.RandevuHatasi:
                pass
        self.talep_sayisi = 0
        bugun = simdi_yerel().date()
        for v in bosta[:4]:
            try:
                services.bekleme_talebi_olustur(v, derm, bugun, bugun + timedelta(days=14), hastane=h)
                self.talep_sayisi += 1
            except services.RandevuHatasi:
                pass
        self.ornek_vatandas = bosta[0] if bosta else self.vatandaslar[0]

    def _estetik_hekimi(self):
        """Hayali hekim Doç. Dr. Ertuğrul Kıraç: Sadi Konuk EAH, Plastik, Rekonstrüktif ve Estetik Cerrahi."""
        rng = random.Random(1907)
        hastane = Hastane.objects.get(ad=ESTETIK_HASTANE)
        klinik = self.klinikler[ESTETIK_KLINIK]
        u = self._kullanici(ESTETIK_KADI, "Ertuğrul", "Kıraç", Rol.HEKIM, HEKIM_SIFRE)
        hekim = Hekim.objects.create(kullanici=u, uzmanlik=klinik, unvan=Hekim.Unvan.DOC)
        HekimAtama.objects.create(hekim=hekim, hastane=hastane, klinik=klinik,
                                  baslangic_tarihi=date.today() - timedelta(days=365))
        for g in range(5):
            CalismaPlani.objects.create(
                hekim=hekim, hastane=hastane, klinik=klinik, gun=g,
                baslangic_saati=time(9, 0), bitis_saati=time(16, 0),
                mola_baslangic=time(12, 0), mola_bitis=time(13, 0), muayene_suresi=20,
                gecerlilik_baslangic=date.today() - timedelta(days=60))

        # Ana demo hesapları etkilenmesin diye ilk vatandaşlar ve bekleme senaryosundaki vatandaş hariç
        adaylar = [v for v in self.vatandaslar[5:] if v != self.ornek_vatandas]
        bugun = simdi_yerel().date()
        gecmis = []
        for s in slot_uret(plan_sorgusu(hekim=hekim), bugun - timedelta(days=30), bugun - timedelta(days=1),
                           gecmis_dahil=True):
            if rng.random() < 0.2:
                durum = RandevuDurum.TAMAMLANDI if rng.random() < 0.9 else RandevuDurum.IPTAL
                gecmis.append(Randevu(
                    vatandas=rng.choice(adaylar), hekim=hekim, hastane=hastane, klinik=klinik, tarih=s.tarih,
                    baslangic_saati=s.baslangic, bitis_saati=s.bitis, durum=durum,
                    iptal_nedeni="Vatandaş tarafından iptal" if durum == RandevuDurum.IPTAL else ""))
        Randevu.objects.bulk_create(gecmis)
        self.gecmis_sayisi += len(gecmis)

        slotlar = services.bos_slotlari_bul(hekim=hekim, klinik=klinik)
        secilen = rng.sample(slotlar[:60], min(10, len(slotlar[:60])))
        for v, s in zip(rng.sample(adaylar, len(secilen)), secilen):
            try:
                services.randevu_olustur(v, s.hekim_id, s.hastane_id, s.klinik_id, s.tarih, s.baslangic,
                                         bildir=False)
                self.gelecek_sayisi += 1
            except services.RandevuHatasi:
                pass

    def _ornek_bekleme_talepleri(self):
        """Ana demo vatandaşına (ilk vatandaş) farklı türlerde 3 bekleme talebi.

        Talepler randevu penceresinin (15 gün) ötesindeki tarihler içindir; o tarihlerde henüz boş saat
        listelenmediği için iş kuralına uygun olarak açılabilir. Rastgele üretici kullanılmaz, diğer
        örnek veriler değişmez.
        """
        v = self.vatandaslar[0]
        bugun = simdi_yerel().date()
        bas, bit = bugun + timedelta(days=16), bugun + timedelta(days=29)
        istanbul = Ilce.objects.filter(il__plaka_kodu=34).first().il
        sadi = Hastane.objects.get(ad=ESTETIK_HASTANE)
        adaylar = [
            dict(klinik=self.klinikler["Kardiyoloji"], il=istanbul),
            dict(klinik=self.klinikler["Göz Hastalıkları"], hastane=sadi,
                 hekim=Hekim.objects.filter(atamalar__hastane=sadi, atamalar__klinik__ad="Göz Hastalıkları",
                                            atamalar__aktif=True).order_by("pk").first()),
            dict(klinik=self.klinikler[ESTETIK_KLINIK], hastane=sadi,
                 hekim=Hekim.objects.filter(kullanici__username=ESTETIK_KADI).first()),
            dict(klinik=self.klinikler["Ortopedi"], il=istanbul),
            dict(klinik=self.klinikler["Nöroloji"], il=istanbul),
        ]
        eklenen = 0
        for a in adaylar:
            if eklenen >= 3:
                break
            try:
                services.bekleme_talebi_olustur(v, a["klinik"], bas, bit, il=a.get("il"), hastane=a.get("hastane"),
                                                hekim=a.get("hekim"))
                eklenen += 1
            except services.RandevuHatasi:
                pass  # bu klinikte aktif randevusu ya da açık talebi var; sıradakini dene
        self.talep_sayisi += eklenen

    def _ozet(self, hatirlatma):
        y = self.stdout.write
        y(self.style.SUCCESS("\nÖrnek veri yüklendi."))
        y(f"  Hastane: {Hastane.objects.count()}  Klinik: {Klinik.objects.count()}  Hekim: {Hekim.objects.count()}  "
          f"Vatandaş: {len(self.vatandaslar)}")
        y(f"  Geçmiş randevu: {self.gecmis_sayisi}  Gelecek randevu: {self.gelecek_sayisi}  "
          f"Bekleme talebi: {self.talep_sayisi}  Hatırlatma: {hatirlatma}")
        y("\nGiriş bilgileri:")
        y(f"  Sistem yöneticisi : admin / {ADMIN_SIFRE}")
        y(f"  Hastane yöneticisi: yonetici1 ({self.hastaneler[0].ad}) / {YONETICI_SIFRE}  (yonetici1..{len(self.hastaneler)})")
        for kadi in ("hekim1", "hekim3", "hekim24", "hekim98"):
            hekim = Hekim.objects.filter(kullanici__username=kadi).select_related("kullanici", "uzmanlik").first()
            if hekim:
                atama = hekim.atamalar.select_related("hastane").first()
                y(f"  Hekim             : {kadi} / {HEKIM_SIFRE}  ({hekim.uzmanlik}, {atama.hastane.ad if atama else '-'})")
        y(f"  Hekim             : {ESTETIK_KADI} / {HEKIM_SIFRE}  (Doç. Dr. Ertuğrul Kıraç, {ESTETIK_KLINIK}, "
          f"{ESTETIK_HASTANE})")
        y(f"  Vatandaş          : {self.vatandaslar[0].username} / {VATANDAS_SIFRE}  (her yüklemede aynı)")
        y(f"  Diğer vatandaşlar : {', '.join(v.username for v in self.vatandaslar[1:5])} / {VATANDAS_SIFRE}")
        y(f"  Bekleme listesinde: {self.ornek_vatandas.username} / {VATANDAS_SIFRE}")
        y(f"  Bekleme talepleri : {self.vatandaslar[0].username} hesabında "
          f"{self.vatandaslar[0].bekleme_talepleri.count()} talep (Bekleme Taleplerim sayfası)")
