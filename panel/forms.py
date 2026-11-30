from datetime import timedelta

from django import forms
from django.utils import timezone

from accounts.forms import BootstrapMixin
from accounts.models import Kullanici, Rol
from merkez.models import (CalismaPlani, Hastane, HastaneKlinik, Hekim, HekimAtama, Il, Izin, KapaliZaman, Klinik,
                           MerkeziKural)
from randevu.models import RandevuDurum

ZAMAN = forms.TimeInput(attrs={"type": "time"}, format="%H:%M")
TARIH = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


def hastane_hekimleri(hastane):
    return Hekim.objects.filter(atamalar__hastane=hastane, atamalar__aktif=True).select_related("kullanici").distinct()


def hastane_klinikleri(hastane):
    return Klinik.objects.filter(hastane_klinikleri__hastane=hastane, hastane_klinikleri__aktif=True, aktif=True)


def onay_alani():
    """Çakışma uyarısını gördükten sonra kullanıcının 'yine de kaydet' onayı."""
    return forms.BooleanField(required=False, widget=forms.HiddenInput)


class HastaneKlinikFormu(BootstrapMixin, forms.Form):
    klinik = forms.ModelChoiceField(Klinik.objects.filter(aktif=True), label="Eklenecek klinik")

    def __init__(self, *args, hastane=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["klinik"].queryset = Klinik.objects.filter(aktif=True).exclude(hastane_klinikleri__hastane=hastane)
        self._bootstrap()


class YeniHekimFormu(BootstrapMixin, forms.Form):
    first_name = forms.CharField(label="Ad", max_length=150)
    last_name = forms.CharField(label="Soyad", max_length=150)
    username = forms.CharField(label="Kullanıcı adı", max_length=150)
    email = forms.EmailField(label="E-posta")
    sifre = forms.CharField(label="Geçici şifre", widget=forms.PasswordInput, min_length=8)
    unvan = forms.ChoiceField(label="Unvan", choices=Hekim.Unvan.choices)
    uzmanlik = forms.ModelChoiceField(Klinik.objects.none(), label="Uzmanlık / görev kliniği")

    def __init__(self, *args, hastane=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["uzmanlik"].queryset = hastane_klinikleri(hastane)
        self._bootstrap()

    def clean_username(self):
        u = self.cleaned_data["username"]
        if Kullanici.objects.filter(username=u).exists():
            raise forms.ValidationError("Bu kullanıcı adı kullanımda.")
        return u


class HekimAtamaFormu(BootstrapMixin, forms.Form):
    hekim = forms.ModelChoiceField(Hekim.objects.filter(aktif=True).select_related("kullanici", "uzmanlik"),
                                   label="Hekim (başka hastanede kayıtlı olabilir)")
    klinik = forms.ModelChoiceField(Klinik.objects.none(), label="Görev yapacağı klinik")
    baslangic_tarihi = forms.DateField(label="Başlangıç", widget=TARIH, initial=timezone.localdate)
    bitis_tarihi = forms.DateField(label="Bitiş (opsiyonel)", widget=TARIH, required=False)

    def __init__(self, *args, hastane=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.hastane = hastane
        self.fields["klinik"].queryset = hastane_klinikleri(hastane)
        self._bootstrap()

    def clean(self):
        cd = super().clean()
        if cd.get("hekim") and cd.get("klinik") and HekimAtama.objects.filter(
                hekim=cd["hekim"], hastane=self.hastane, klinik=cd["klinik"]).exists():
            raise forms.ValidationError("Bu hekim bu klinikte zaten atanmış.")
        return cd


class CalismaPlaniFormu(BootstrapMixin, forms.ModelForm):
    onay = onay_alani()

    class Meta:
        model = CalismaPlani
        fields = ("hekim", "klinik", "gun", "baslangic_saati", "bitis_saati", "mola_baslangic", "mola_bitis",
                  "muayene_suresi", "gunluk_kapasite", "gecerlilik_baslangic", "gecerlilik_bitis", "aktif")
        widgets = {"baslangic_saati": ZAMAN, "bitis_saati": ZAMAN, "mola_baslangic": ZAMAN, "mola_bitis": ZAMAN,
                   "gecerlilik_baslangic": TARIH, "gecerlilik_bitis": TARIH}

    def __init__(self, *args, hastane=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.hastane = hastane
        self.fields["hekim"].queryset = hastane_hekimleri(hastane)
        self.fields["klinik"].queryset = hastane_klinikleri(hastane)
        self._bootstrap()


class IzinFormu(BootstrapMixin, forms.ModelForm):
    onay = onay_alani()

    class Meta:
        model = Izin
        fields = ("hekim", "tur", "baslangic_tarihi", "bitis_tarihi", "baslangic_saati", "bitis_saati", "aciklama")
        widgets = {"baslangic_tarihi": TARIH, "bitis_tarihi": TARIH, "baslangic_saati": ZAMAN,
                   "bitis_saati": ZAMAN}

    def __init__(self, *args, hastane=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["hekim"].queryset = hastane_hekimleri(hastane)
        self._bootstrap()


class KapaliZamanFormu(BootstrapMixin, forms.ModelForm):
    onay = onay_alani()

    class Meta:
        model = KapaliZaman
        fields = ("ad", "tarih", "klinik", "baslangic_saati", "bitis_saati")
        widgets = {"tarih": TARIH, "baslangic_saati": ZAMAN, "bitis_saati": ZAMAN}
        labels = {"klinik": "Klinik (boşsa tüm hastane)"}

    def __init__(self, *args, hastane=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.hastane = hastane
        self.fields["klinik"].queryset = hastane_klinikleri(hastane)
        self._bootstrap()


class RandevuFiltreFormu(BootstrapMixin, forms.Form):
    baslangic = forms.DateField(required=False, widget=TARIH, label="Başlangıç")
    bitis = forms.DateField(required=False, widget=TARIH, label="Bitiş")
    klinik = forms.ModelChoiceField(Klinik.objects.none(), required=False, empty_label="Tüm klinikler")
    hekim = forms.ModelChoiceField(Hekim.objects.none(), required=False, empty_label="Tüm hekimler")
    durum = forms.ChoiceField(choices=[("", "Tüm durumlar")] + list(RandevuDurum.choices), required=False)

    def __init__(self, *args, hastane=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["klinik"].queryset = hastane_klinikleri(hastane)
        self.fields["hekim"].queryset = hastane_hekimleri(hastane)
        self._bootstrap()


class RaporFiltreFormu(BootstrapMixin, forms.Form):
    PERIYOT = [("gun", "Günlük"), ("hafta", "Haftalık"), ("ay", "Aylık")]
    baslangic = forms.DateField(widget=TARIH, label="Başlangıç")
    bitis = forms.DateField(widget=TARIH, label="Bitiş")
    periyot = forms.ChoiceField(choices=PERIYOT, initial="gun", label="Periyot")
    il = forms.ModelChoiceField(Il.objects.all(), required=False, empty_label="Tüm iller", label="İl")
    hastane = forms.ModelChoiceField(Hastane.objects.all(), required=False, empty_label="Tüm hastaneler",
                                     label="Hastane")

    def __init__(self, *args, sistem=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not sistem:
            del self.fields["il"]
            del self.fields["hastane"]
        self._bootstrap()

    def clean(self):
        cd = super().clean()
        if cd.get("baslangic") and cd.get("bitis"):
            if cd["bitis"] < cd["baslangic"]:
                raise forms.ValidationError("Bitiş tarihi başlangıçtan önce olamaz.")
            if cd["bitis"] - cd["baslangic"] > timedelta(days=366):
                raise forms.ValidationError("Rapor aralığı en fazla 1 yıl olabilir.")
        return cd


class MerkeziKuralFormu(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = MerkeziKural
        exclude = ("guncelleme_zamani",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap()


class HastaneYoneticisiFormu(BootstrapMixin, forms.Form):
    first_name = forms.CharField(label="Ad")
    last_name = forms.CharField(label="Soyad")
    username = forms.CharField(label="Kullanıcı adı")
    email = forms.EmailField(label="E-posta")
    sifre = forms.CharField(label="Geçici şifre", widget=forms.PasswordInput, min_length=8)
    hastane = forms.ModelChoiceField(Hastane.objects.filter(aktif=True), label="Hastane")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap()

    def clean_username(self):
        u = self.cleaned_data["username"]
        if Kullanici.objects.filter(username=u).exists():
            raise forms.ValidationError("Bu kullanıcı adı kullanımda.")
        return u

    def save(self):
        cd = self.cleaned_data
        u = Kullanici(username=cd["username"], first_name=cd["first_name"], last_name=cd["last_name"],
                      email=cd["email"], rol=Rol.HASTANE_YONETICISI, hastane=cd["hastane"])
        u.set_password(cd["sifre"])
        u.save()
        return u


__all__ = [n for n in dir() if n.endswith("Formu")] + ["hastane_hekimleri", "hastane_klinikleri", "HastaneKlinik"]
