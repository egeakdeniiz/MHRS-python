from django.contrib import admin

from accounts.denetim import denetim_kaydet

from .models import (CalismaPlani, Hastane, HastaneKlinik, Hekim, HekimAtama, Il, Ilce, Izin, KapaliZaman,
                     Klinik, MerkeziKural)


class DenetimliAdmin(admin.ModelAdmin):
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        denetim_kaydet(request.user, f"{obj.__class__.__name__.upper()}_{'GUNCELLENDI' if change else 'EKLENDI'}",
                       obj, str(obj), request=request)

    def delete_model(self, request, obj):
        denetim_kaydet(request.user, f"{obj.__class__.__name__.upper()}_SILINDI", obj, str(obj), request=request)
        super().delete_model(request, obj)


class IlceInline(admin.TabularInline):
    model = Ilce
    extra = 0


@admin.register(Il)
class IlAdmin(DenetimliAdmin):
    list_display = ("ad", "plaka_kodu")
    search_fields = ("ad",)
    inlines = [IlceInline]


@admin.register(Ilce)
class IlceAdmin(DenetimliAdmin):
    list_display = ("ad", "il")
    list_filter = ("il",)
    search_fields = ("ad",)


class HastaneKlinikInline(admin.TabularInline):
    model = HastaneKlinik
    extra = 0


@admin.register(Hastane)
class HastaneAdmin(DenetimliAdmin):
    list_display = ("ad", "tur", "ilce", "telefon", "aktif")
    list_filter = ("aktif", "tur", "ilce__il")
    search_fields = ("ad", "adres")
    inlines = [HastaneKlinikInline]


@admin.register(Klinik)
class KlinikAdmin(DenetimliAdmin):
    list_display = ("ad", "aktif")
    list_filter = ("aktif",)
    search_fields = ("ad",)


class HekimAtamaInline(admin.TabularInline):
    model = HekimAtama
    extra = 0


@admin.register(Hekim)
class HekimAdmin(DenetimliAdmin):
    list_display = ("__str__", "uzmanlik", "aktif")
    list_filter = ("aktif", "uzmanlik")
    search_fields = ("kullanici__first_name", "kullanici__last_name")
    inlines = [HekimAtamaInline]


@admin.register(CalismaPlani)
class CalismaPlaniAdmin(DenetimliAdmin):
    list_display = ("hekim", "hastane", "klinik", "gun", "baslangic_saati", "bitis_saati", "muayene_suresi", "aktif")
    list_filter = ("hastane", "klinik", "gun", "aktif")


@admin.register(Izin)
class IzinAdmin(DenetimliAdmin):
    list_display = ("hekim", "tur", "baslangic_tarihi", "bitis_tarihi", "baslangic_saati", "bitis_saati")
    list_filter = ("tur",)


@admin.register(KapaliZaman)
class KapaliZamanAdmin(DenetimliAdmin):
    list_display = ("tarih", "ad", "hastane", "klinik", "baslangic_saati", "bitis_saati")
    list_filter = ("hastane",)


@admin.register(MerkeziKural)
class MerkeziKuralAdmin(DenetimliAdmin):
    def has_add_permission(self, request):
        return not MerkeziKural.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
