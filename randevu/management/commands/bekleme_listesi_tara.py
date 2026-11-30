"""Açık bekleme taleplerini tarar: süresi dolanları kapatır, uygun slot bulunanlara bildirim gönderir.

Cron örneği (15 dakikada bir):  */15 * * * *  cd /proje && python manage.py bekleme_listesi_tara
"""
from django.core.management.base import BaseCommand

from randevu.services import bekleme_listesi_tara


class Command(BaseCommand):
    help = "Bekleme listesini uygun slotlarla eşleştirir."

    def handle(self, *args, **kwargs):
        s = bekleme_listesi_tara()
        self.stdout.write(self.style.SUCCESS(
            f"{s['bildirilen']} talebe bildirim gönderildi, {s['suresi_dolan']} talebin süresi doldu."))
