"""Yaklaşan randevular için hatırlatma bildirimi gönderir.

Cron örneği (saatte bir):  0 * * * *  cd /proje && python manage.py hatirlatma_gonder
"""
from django.core.management.base import BaseCommand

from randevu.services import hatirlatmalari_gonder


class Command(BaseCommand):
    help = "Yaklaşan randevular için hatırlatma bildirimi gönderir."

    def handle(self, *args, **kwargs):
        n = hatirlatmalari_gonder()
        self.stdout.write(self.style.SUCCESS(f"{n} hatırlatma gönderildi."))
