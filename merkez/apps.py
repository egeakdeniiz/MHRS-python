from django.apps import AppConfig


class MerkezConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "merkez"
    verbose_name = "Merkezi Yapı (İl, Hastane, Klinik, Hekim, Takvim)"
