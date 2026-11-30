from django.contrib import admin

from .models import BeklemeTalebi, Bildirim, GeciciTutma, Randevu


@admin.register(Randevu)
class RandevuAdmin(admin.ModelAdmin):
    list_display = ("tarih", "baslangic_saati", "vatandas", "hekim", "hastane", "klinik", "durum")
    list_filter = ("durum", "hastane", "klinik")
    search_fields = ("vatandas__first_name", "vatandas__last_name", "vatandas__username")
    date_hierarchy = "tarih"
    raw_id_fields = ("vatandas", "hekim", "onceki_randevu", "bekleme_talebi", "iptal_eden")


@admin.register(BeklemeTalebi)
class BeklemeTalebiAdmin(admin.ModelAdmin):
    list_display = ("vatandas", "klinik", "hastane", "hekim", "baslangic_tarihi", "bitis_tarihi", "durum",
                    "bildirim_sayisi")
    list_filter = ("durum", "klinik")
    raw_id_fields = ("vatandas",)


@admin.register(Bildirim)
class BildirimAdmin(admin.ModelAdmin):
    list_display = ("olusturma_zamani", "kullanici", "tur", "baslik", "okundu", "eposta_gonderildi")
    list_filter = ("tur", "okundu")
    raw_id_fields = ("kullanici", "randevu", "bekleme_talebi")


@admin.register(GeciciTutma)
class GeciciTutmaAdmin(admin.ModelAdmin):
    list_display = ("tarih", "baslangic_saati", "vatandas", "hekim", "hastane", "son_gecerlilik")
    raw_id_fields = ("vatandas", "hekim", "degistirilen_randevu", "bekleme_talebi")
