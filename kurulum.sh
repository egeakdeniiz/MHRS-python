#!/usr/bin/env bash
set -e
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations accounts merkez randevu
python manage.py migrate
python manage.py ornek_veri_yukle
python manage.py test
echo ""
echo "Kurulum tamam. Başlatmak için:  source .venv/bin/activate && python manage.py runserver"
