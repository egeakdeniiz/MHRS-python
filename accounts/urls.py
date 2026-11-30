from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.anasayfa, name="anasayfa"),
    path("giris/", views.GirisView.as_view(), name="giris"),
    path("cikis/", auth_views.LogoutView.as_view(), name="cikis"),
    path("kayit/", views.kayit, name="kayit"),
    path("mobil-giris/", views.mobil_giris, name="mobil_giris"),
    path("profil/", views.profil, name="profil"),
    path("profil/sifre/", views.SifreDegistirView.as_view(), name="sifre_degistir"),
]
