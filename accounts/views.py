from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme

from .denetim import denetim_kaydet
from .forms import GirisFormu, ProfilFormu, VatandasKayitFormu
from .mobil import web_kodu_coz
from .models import Rol


class GirisView(auth_views.LoginView):
    template_name = "registration/login.html"
    authentication_form = GirisFormu
    redirect_authenticated_user = True


class SifreDegistirView(auth_views.PasswordChangeView):
    template_name = "accounts/sifre_degistir.html"
    success_url = reverse_lazy("profil")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for f in form.fields.values():
            f.widget.attrs.setdefault("class", "form-control")
        return form

    def form_valid(self, form):
        resp = super().form_valid(form)
        denetim_kaydet(self.request.user, "SIFRE_DEGISTIRILDI", request=self.request)
        messages.success(self.request, "Şifreniz değiştirildi.")
        return resp


def kayit(request):
    if request.user.is_authenticated:
        return redirect("anasayfa")
    form = VatandasKayitFormu(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        denetim_kaydet(user, "VATANDAS_KAYIT", user, request=request)
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "Kaydınız oluşturuldu. Hoş geldiniz!")
        return redirect("anasayfa")
    return render(request, "accounts/kayit.html", {"form": form})


@login_required
def profil(request):
    form = ProfilFormu(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        denetim_kaydet(request.user, "PROFIL_GUNCELLENDI", request.user, request=request)
        messages.success(request, "Profil bilgileriniz güncellendi.")
        return redirect("profil")
    return render(request, "accounts/profil.html", {"form": form})


def anasayfa(request):
    """Kullanıcıyı rolüne göre ilgili ana ekrana yönlendirir."""
    u = request.user
    if not u.is_authenticated:
        return render(request, "home.html")
    if u.is_superuser or u.rol == Rol.SISTEM_YONETICISI:
        return redirect("sistem_panel")
    if u.rol == Rol.HASTANE_YONETICISI:
        return redirect("hastane_panel")
    if u.rol == Rol.HEKIM:
        return redirect("hekim_takvim")
    return redirect("randevularim")


def mobil_giris(request):
    """Mobil uygulamanın WebView'i için: tek kullanımlık kodla oturum açıp istenen sayfaya yönlendirir."""
    kullanici = web_kodu_coz(request.GET.get("kod", ""))
    sonra = request.GET.get("sonra") or "/"
    if not url_has_allowed_host_and_scheme(sonra, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        sonra = "/"
    if kullanici is None:
        messages.error(request, "Oturum bağlantısının süresi dolmuş. Lütfen giriş yapın.")
        return redirect("giris")
    login(request, kullanici, backend="django.contrib.auth.backends.ModelBackend")
    return redirect(sonra)
