from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "MHRS Benzeri Randevu Sistemi - Sistem Yönetimi"
admin.site.site_title = "Sistem Yönetimi"
admin.site.index_title = "Merkezi Yönetim"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),
    path("", include("accounts.urls")),
    path("", include("randevu.urls")),
    path("panel/", include("panel.urls")),
]
