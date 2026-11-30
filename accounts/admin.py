from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import DenetimKaydi, Kullanici


@admin.register(Kullanici)
class KullaniciAdmin(UserAdmin):
    list_display = ("username", "first_name", "last_name", "rol", "hastane", "is_active")
    list_filter = ("rol", "is_active", "hastane")
    search_fields = ("username", "first_name", "last_name", "email", "tc_kimlik_no")
    fieldsets = UserAdmin.fieldsets + (
        ("Sistem bilgileri", {
            "fields": ("rol", "hastane", "tc_kimlik_no", "telefon", "dogum_tarihi", "cinsiyet", "eposta_bildirim"),
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Sistem bilgileri", {"fields": ("rol", "hastane", "first_name", "last_name", "email")}),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        from .denetim import denetim_kaydet

        denetim_kaydet(request.user, "KULLANICI_GUNCELLENDI" if change else "KULLANICI_OLUSTURULDU",
                       obj, f"Rol: {obj.rol}", request=request)


@admin.register(DenetimKaydi)
class DenetimKaydiAdmin(admin.ModelAdmin):
    list_display = ("zaman", "kullanici_adi", "islem", "nesne_tipi", "nesne_id", "hastane", "ip_adresi")
    list_filter = ("islem", "hastane")
    search_fields = ("kullanici_adi", "aciklama", "nesne_id")
    date_hierarchy = "zaman"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
