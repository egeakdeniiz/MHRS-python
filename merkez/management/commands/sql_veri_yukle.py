"""İl, ilçe, hastane ve klinik verisini SQL dosyasından yükler.

Kullanım:  python manage.py sql_veri_yukle [--dosya veri/il_ilce_hastane.sql]
"""
from django.core.management.base import BaseCommand, CommandError

from merkez.models import Hastane, HastaneKlinik, Il, Ilce, Klinik
from merkez.sql_yukleyici import VARSAYILAN_SQL, sql_dosyasi_yukle


class Command(BaseCommand):
    help = "İl/ilçe/hastane/klinik referans verisini SQL dosyasından yükler."

    def add_arguments(self, parser):
        parser.add_argument("--dosya", default=str(VARSAYILAN_SQL), help="Yüklenecek .sql dosyası")

    def handle(self, *args, **opts):
        try:
            n = sql_dosyasi_yukle(opts["dosya"])
        except FileNotFoundError:
            raise CommandError(f"Dosya bulunamadı: {opts['dosya']}")
        except Exception as e:  # tekillik ihlali vb.
            raise CommandError(f"SQL yüklenemedi (veri zaten yüklü olabilir): {e}")
        self.stdout.write(self.style.SUCCESS(
            f"{n} SQL komutu çalıştırıldı. İl: {Il.objects.count()}  İlçe: {Ilce.objects.count()}  "
            f"Hastane: {Hastane.objects.count()}  Klinik: {Klinik.objects.count()}  "
            f"Hastane-klinik: {HastaneKlinik.objects.count()}"))
