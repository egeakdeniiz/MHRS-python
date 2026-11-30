from django.urls import path

from . import views

urlpatterns = [
    path("randevu/ara/", views.randevu_ara, name="randevu_ara"),
    path("randevu/al/", views.randevu_al, name="randevu_al"),
    path("randevu/tutma/birak/", views.tutma_birak, name="tutma_birak"),
    path("randevularim/", views.randevularim, name="randevularim"),
    path("randevu/<int:pk>/iptal/", views.randevu_iptal, name="randevu_iptal"),
    path("bekleme-talepleri/", views.bekleme_talepleri, name="bekleme_talepleri"),
    path("bekleme-talepleri/yeni/", views.bekleme_talebi_olustur, name="bekleme_talebi_olustur"),
    path("bekleme-talepleri/<int:pk>/iptal/", views.bekleme_talebi_iptal, name="bekleme_talebi_iptal"),
    path("bildirimler/", views.bildirimler, name="bildirimler"),
    path("bildirimler/<int:pk>/", views.bildirim_ac, name="bildirim_ac"),
    path("bildirimler/okundu/", views.bildirimleri_okundu_yap, name="bildirimleri_okundu_yap"),
]
