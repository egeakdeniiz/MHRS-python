"""Yetkilendirme, hastane bazlı veri izolasyonu, panel ekranları ve raporlama testleri."""
from datetime import time, timedelta

from django.test import TestCase
from django.urls import reverse

from accounts.models import Kullanici, Rol
from merkez.models import Hastane, HastaneKlinik
from randevu import services
from randevu.models import Randevu, RandevuDurum
from randevu.test_yardimci import TemelKurulum, hekim_olustur, vatandas_olustur, yonetici_olustur

from . import raporlar


class YetkiVeIzolasyonTesti(TemelKurulum, TestCase):
    def setUp(self):
        self.kur()
        self.v = vatandas_olustur()
        self.r = services.randevu_olustur(self.v, *self.slot_args())
        self.yonetici = yonetici_olustur(self.hastane)
        # İkinci hastane ve yöneticisi
        self.h2 = Hastane.objects.create(ad="Diğer Hastane", ilce=self.ilce)
        HastaneKlinik.objects.create(hastane=self.h2, klinik=self.klinik)
        self.yonetici2 = yonetici_olustur(self.h2)

    def test_vatandas_yonetim_paneline_giremez(self):
        self.client.force_login(self.v)
        self.assertEqual(self.client.get(reverse("hastane_panel")).status_code, 403)
        self.assertEqual(self.client.get(reverse("sistem_panel")).status_code, 403)
        self.assertEqual(self.client.get(reverse("hekim_takvim")).status_code, 403)

    def test_hekim_randevu_alamaz(self):
        self.client.force_login(self.hekim.kullanici)
        self.assertEqual(self.client.get(reverse("randevu_ara")).status_code, 403)
        self.assertEqual(self.client.get(reverse("hekim_takvim")).status_code, 200)

    def test_giris_yapmayan_yonlendirilir(self):
        yanit = self.client.get(reverse("randevularim"))
        self.assertEqual(yanit.status_code, 302)
        self.assertIn(reverse("giris"), yanit["Location"])

    def test_diger_hastanenin_randevusu_iptal_edilemez(self):
        self.client.force_login(self.yonetici2)
        yanit = self.client.post(reverse("panel_randevu_iptal", args=[self.r.pk]))
        self.assertEqual(yanit.status_code, 404)
        self.r.refresh_from_db()
        self.assertEqual(self.r.durum, RandevuDurum.ONAYLANDI)

    def test_kendi_hastanesinin_randevusunu_iptal_eder(self):
        self.client.force_login(self.yonetici)
        self.client.post(reverse("panel_randevu_iptal", args=[self.r.pk]), {"neden": "Test"})
        self.r.refresh_from_db()
        self.assertEqual(self.r.durum, RandevuDurum.IPTAL)

    def test_randevu_listesi_izolasyonu(self):
        self.client.force_login(self.yonetici2)
        yanit = self.client.get(reverse("panel_randevular"),
                                {"baslangic": self.hedef.isoformat(), "bitis": self.hedef.isoformat()})
        self.assertEqual(yanit.status_code, 200)
        self.assertEqual(yanit.context["sayfa"].paginator.count, 0)

    def test_diger_hastanenin_plani_duzenlenemez(self):
        self.client.force_login(self.yonetici2)
        self.assertEqual(self.client.get(reverse("panel_plan_duzenle", args=[self.plan.pk])).status_code, 404)

    def test_hekim_baskasinin_randevusunu_isleyemez(self):
        diger = hekim_olustur(self.hastane, self.klinik)
        self.client.force_login(diger.kullanici)
        yanit = self.client.post(reverse("hekim_muayene_durumu", args=[self.r.pk]), {"durum": "TAMAMLANDI"})
        self.assertEqual(yanit.status_code, 404)

    def test_tum_panel_sayfalari_acilir(self):
        self.client.force_login(self.yonetici)
        for ad in ["hastane_panel", "panel_klinikler", "panel_hekimler", "panel_hekim_yeni", "panel_hekim_ata",
                   "panel_planlar", "panel_plan_yeni", "panel_izinler", "panel_izin_yeni", "panel_kapali",
                   "panel_kapali_yeni", "panel_randevular", "panel_raporlar"]:
            self.assertEqual(self.client.get(reverse(ad)).status_code, 200, ad)
        admin = Kullanici.objects.create_superuser("admin", "a@test.local", "Sifre12345!",
                                                   rol=Rol.SISTEM_YONETICISI)
        self.client.force_login(admin)
        for ad in ["sistem_panel", "sistem_raporlar", "sistem_denetim", "sistem_kurallar",
                   "sistem_yonetici_olustur"]:
            self.assertEqual(self.client.get(reverse(ad)).status_code, 200, ad)

    def test_vatandas_sayfalari_acilir(self):
        self.client.force_login(self.v)
        for ad in ["randevu_ara", "randevularim", "bekleme_talepleri", "bekleme_talebi_olustur", "bildirimler",
                   "profil"]:
            self.assertEqual(self.client.get(reverse(ad)).status_code, 200, ad)
        yanit = self.client.get(reverse("randevu_ara"), {"klinik": self.klinik.pk})
        self.assertEqual(yanit.status_code, 200)
        self.assertGreater(yanit.context["slot_sayisi"], 0)

    def test_rapor_disa_aktarim(self):
        self.client.force_login(self.yonetici)
        bas = self.hedef - timedelta(days=5)
        for bicim, tur in (("csv", "text/csv"), ("xlsx", "spreadsheetml")):
            yanit = self.client.get(reverse("panel_raporlar"), {"baslangic": bas.isoformat(),
                                                                "bitis": self.hedef.isoformat(),
                                                                "periyot": "gun", "bicim": bicim})
            self.assertEqual(yanit.status_code, 200)
            self.assertIn(tur, yanit["Content-Type"])


class WebAkisTesti(TemelKurulum, TestCase):
    """Senaryo 1: arama -> onay ekranı -> randevu oluşturma (web arayüzü üzerinden)."""

    def setUp(self):
        self.kur()
        self.v = vatandas_olustur()
        self.client.force_login(self.v)

    def test_iki_adimli_randevu_alma(self):
        veri = {"hekim": self.hekim.pk, "hastane": self.hastane.pk, "klinik": self.klinik.pk,
                "tarih": self.hedef.isoformat(), "saat": "09:00"}
        onay = self.client.post(reverse("randevu_al"), veri)
        self.assertEqual(onay.status_code, 200)
        self.assertFalse(Randevu.objects.exists())
        tutma = onay.context["tutma"]
        self.assertContains(onay, "Kalan süre")
        self.client.post(reverse("randevu_al"), {"tutma": tutma.pk, "onay": "1"})
        self.assertEqual(Randevu.objects.filter(vatandas=self.v).count(), 1)

    def test_onay_ekraninda_vazgec_saati_birakir(self):
        from randevu.models import GeciciTutma
        veri = {"hekim": self.hekim.pk, "hastane": self.hastane.pk, "klinik": self.klinik.pk,
                "tarih": self.hedef.isoformat(), "saat": "09:00"}
        onay = self.client.post(reverse("randevu_al"), veri)
        self.assertTrue(GeciciTutma.objects.filter(vatandas=self.v).exists())
        self.client.post(reverse("tutma_birak"), {"tutma": onay.context["tutma"].pk})
        self.assertFalse(GeciciTutma.objects.exists())
        self.assertFalse(Randevu.objects.exists())


class PlanFormuCakismaTesti(TemelKurulum, TestCase):
    def setUp(self):
        self.kur()
        self.v = vatandas_olustur()
        self.r = services.randevu_olustur(self.v, *self.slot_args(time(11, 0)))
        self.yonetici = yonetici_olustur(self.hastane)
        self.client.force_login(self.yonetici)

    def _veri(self, **ek):
        p = self.plan
        veri = {"hekim": p.hekim_id, "klinik": p.klinik_id, "gun": p.gun, "baslangic_saati": "09:00",
                "bitis_saati": "10:00", "muayene_suresi": 15, "gecerlilik_baslangic": p.gecerlilik_baslangic,
                "gecerlilik_bitis": p.gecerlilik_bitis, "aktif": "on"}
        veri.update(ek)
        return veri

    def test_cakisan_degisiklik_once_uyari_gosterir(self):
        url = reverse("panel_plan_duzenle", args=[self.plan.pk])
        yanit = self.client.post(url, self._veri())
        self.assertEqual(yanit.status_code, 200)
        self.assertEqual(len(yanit.context["cakisan"]), 1)
        self.plan.refresh_from_db()
        self.assertEqual(self.plan.bitis_saati, time(12, 0))  # henüz kaydedilmedi
        yanit = self.client.post(url, self._veri(onay="True"))
        self.assertEqual(yanit.status_code, 302)
        self.plan.refresh_from_db()
        self.assertEqual(self.plan.bitis_saati, time(10, 0))
        self.assertTrue(self.v.bildirimler.filter(tur="YENIDEN_PLANLAMA").exists())


class RaporTesti(TemelKurulum, TestCase):
    def test_oranlar(self):
        self.kur()
        v = vatandas_olustur()
        gun = self.hedef - timedelta(days=10)
        for i, durum in enumerate(["TAMAMLANDI", "TAMAMLANDI", "TAMAMLANDI", "GELMEDI", "IPTAL"]):
            Randevu.objects.create(vatandas=v, hekim=self.hekim, hastane=self.hastane, klinik=self.klinik,
                                   tarih=gun, baslangic_saati=time(9, i * 10), bitis_saati=time(9, i * 10 + 5),
                                   durum=durum)
        o = raporlar.ozet(Randevu.objects.all())
        self.assertEqual(o["toplam"], 5)
        self.assertEqual(o["iptal_orani"], 20.0)
        self.assertEqual(o["gelmeme_orani"], 25.0)
        self.assertEqual(o["tamamlanma_orani"], 75.0)
        r = raporlar.rapor_olustur(gun, gun, "gun", hastane=self.hastane)
        self.assertEqual(r["klinik_yogunluk"][0]["toplam"], 5)
        self.assertEqual(len(r["seri"]), 1)

    def test_doluluk(self):
        self.kur(kapasite=4)
        v = vatandas_olustur()
        services.randevu_olustur(v, *self.slot_args())
        d = raporlar.doluluk(self.hedef, self.hedef, hastane=self.hastane)
        self.assertEqual(d["kapasite"], 4)
        self.assertEqual(d["dolu"], 1)
        self.assertEqual(d["oran"], 25.0)


class GirisGuvenligiTesti(TestCase):
    def test_bes_hatali_denemeden_sonra_kilit(self):
        u = Kullanici(username="kullanici1", rol=Rol.VATANDAS)
        u.set_password("DogruSifre123!")
        u.save()
        for _ in range(5):
            self.client.post(reverse("giris"), {"username": "kullanici1", "password": "yanlis"})
        yanit = self.client.post(reverse("giris"), {"username": "kullanici1", "password": "DogruSifre123!"})
        self.assertEqual(yanit.status_code, 200)
        self.assertContains(yanit, "Çok fazla hatalı deneme")
        self.assertNotIn("_auth_user_id", self.client.session)

