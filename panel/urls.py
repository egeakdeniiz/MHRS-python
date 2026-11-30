from django.urls import path

from . import views

urlpatterns = [
    # Hekim paneli
    path("hekim/", views.hekim_takvim, name="hekim_takvim"),
    path("hekim/randevu/<int:pk>/durum/", views.muayene_durumu, name="hekim_muayene_durumu"),
    # Hastane yönetim paneli
    path("hastane/", views.hastane_panel, name="hastane_panel"),
    path("hastane/klinikler/", views.klinikler, name="panel_klinikler"),
    path("hastane/klinikler/<int:pk>/durum/", views.klinik_durum, name="panel_klinik_durum"),
    path("hastane/hekimler/", views.hekimler, name="panel_hekimler"),
    path("hastane/hekimler/yeni/", views.hekim_yeni, name="panel_hekim_yeni"),
    path("hastane/hekimler/ata/", views.hekim_ata, name="panel_hekim_ata"),
    path("hastane/atamalar/<int:pk>/durum/", views.atama_durum, name="panel_atama_durum"),
    path("hastane/planlar/", views.planlar, name="panel_planlar"),
    path("hastane/planlar/yeni/", views.plan_form, name="panel_plan_yeni"),
    path("hastane/planlar/<int:pk>/", views.plan_form, name="panel_plan_duzenle"),
    path("hastane/izinler/", views.izinler, name="panel_izinler"),
    path("hastane/izinler/yeni/", views.izin_yeni, name="panel_izin_yeni"),
    path("hastane/izinler/<int:pk>/sil/", views.izin_sil, name="panel_izin_sil"),
    path("hastane/kapali/", views.kapali_zamanlar, name="panel_kapali"),
    path("hastane/kapali/yeni/", views.kapali_yeni, name="panel_kapali_yeni"),
    path("hastane/kapali/<int:pk>/sil/", views.kapali_sil, name="panel_kapali_sil"),
    path("hastane/randevular/", views.hastane_randevular, name="panel_randevular"),
    path("hastane/randevular/<int:pk>/iptal/", views.hastane_randevu_iptal, name="panel_randevu_iptal"),
    path("hastane/raporlar/", views.hastane_raporlar, name="panel_raporlar"),
    # Merkezi sistem yönetimi
    path("sistem/", views.sistem_panel, name="sistem_panel"),
    path("sistem/raporlar/", views.sistem_raporlar, name="sistem_raporlar"),
    path("sistem/denetim/", views.denetim_kayitlari, name="sistem_denetim"),
    path("sistem/kurallar/", views.merkezi_kurallar, name="sistem_kurallar"),
    path("sistem/yonetici/", views.yonetici_olustur, name="sistem_yonetici_olustur"),
    path("sistem/gorev/<str:gorev>/", views.sistem_gorev_calistir, name="sistem_gorev"),
]
