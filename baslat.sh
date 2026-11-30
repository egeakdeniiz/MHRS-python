#!/usr/bin/env bash
# Mac / Linux: ilk çalıştırmada kurulumu yapar, sonra siteyi başlatır.
cd "$(dirname "$0")"
set -e
if [ ! -f .venv/bin/activate ] || [ ! -f db.sqlite3 ]; then
  echo "İlk kurulum yapılıyor..."
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  python manage.py makemigrations accounts merkez randevu
  python manage.py migrate
  python manage.py ornek_veri_yukle
fi
source .venv/bin/activate
# Kod güncellendiyse mevcut veritabanını da güncelle (veriler korunur)
python manage.py makemigrations accounts merkez randevu --noinput >/dev/null
python manage.py migrate --noinput >/dev/null
echo "Bilgisayarda: http://127.0.0.1:8000"
echo "Giriş: admin / Admin123!  yonetici1 / Yonetici123!  hekim3 / Hekim123!  25881399814 / Vatandas123!"
python manage.py runserver 0.0.0.0:8000
