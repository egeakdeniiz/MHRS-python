from django.core.management import call_command
from django.test import TestCase

from merkez.models import Hastane, HastaneKlinik, Il, Ilce, Klinik
from merkez.sql_yukleyici import sql_dosyasi_yukle


class SqlVeriYuklemeTest(TestCase):
    def test_sql_dosyasi_referans_veriyi_yukler(self):
        sql_dosyasi_yukle()
        self.assertEqual(Il.objects.count(), 10)
        self.assertEqual(Ilce.objects.count(), 33)
        self.assertEqual(Klinik.objects.count(), 14)
        # Plastik cerrahi kliniği yalnızca Bakırköy Dr. Sadi Konuk EAH'de tanımlı
        plastik = HastaneKlinik.objects.filter(klinik__ad="Plastik, Rekonstrüktif ve Estetik Cerrahi")
        self.assertEqual([hk.hastane.ad for hk in plastik], ["Bakırköy Dr. Sadi Konuk Eğitim ve Araştırma Hastanesi"])
        self.assertEqual(Hastane.objects.count(), 58)
        goztepe = Hastane.objects.order_by("pk").first()
        self.assertIn("Göztepe", goztepe.ad)
        self.assertEqual(goztepe.ilce.ad, "Kadıköy")
        self.assertEqual(goztepe.ilce.il.ad, "İstanbul")
        self.assertTrue(HastaneKlinik.objects.filter(hastane=goztepe, klinik__ad="Dermatoloji").exists())
        # Her ilçede en az 1, her ilde en az 3 hastane
        for ilce in Ilce.objects.all():
            self.assertGreaterEqual(ilce.hastaneler.count(), 1, ilce.ad)
        for il in Il.objects.all():
            self.assertGreaterEqual(Hastane.objects.filter(ilce__il=il).count(), 3, il.ad)

    def test_ikinci_yukleme_tekillik_nedeniyle_geri_alinir(self):
        sql_dosyasi_yukle()
        with self.assertRaises(Exception):
            sql_dosyasi_yukle()
        self.assertEqual(Hastane.objects.count(), 58)

    def test_yonetim_komutu(self):
        from io import StringIO
        call_command("sql_veri_yukle", stdout=StringIO())
        self.assertEqual(Hastane.objects.count(), 58)
