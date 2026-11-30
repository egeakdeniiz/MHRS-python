"""İl / ilçe / hastane / klinik referans verisini SQL dosyasından veritabanına yükler.

Varsayılan dosya: veri/il_ilce_hastane.sql (SQLite ve PostgreSQL uyumlu INSERT komutları).
"""
from pathlib import Path

from django.conf import settings
from django.db import connection, transaction

VARSAYILAN_SQL = Path(settings.BASE_DIR) / "veri" / "il_ilce_hastane.sql"


def sql_komutlari(yol):
    """Dosyadaki SQL komutlarını sırayla döndürür ('--' yorumları ve boş satırlar atlanır)."""
    parca = []
    for satir in Path(yol).read_text(encoding="utf-8").splitlines():
        s = satir.strip()
        if not s or s.startswith("--"):
            continue
        parca.append(s)
        if s.endswith(";"):
            yield " ".join(parca).rstrip(";")
            parca = []
    if parca:
        yield " ".join(parca).rstrip(";")


def sql_dosyasi_yukle(yol=VARSAYILAN_SQL):
    """Komutları tek bir işlemde çalıştırır; hata olursa hiçbir satır kaydedilmez. Komut sayısını döndürür."""
    n = 0
    with transaction.atomic(), connection.cursor() as cursor:
        for komut in sql_komutlari(yol):
            cursor.execute(komut)
            n += 1
    return n
