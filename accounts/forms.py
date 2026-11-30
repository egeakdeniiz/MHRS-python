from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone

from .guvenlik import giris_kilitli_mi, kilit_mesaji
from .models import Kullanici, Rol
from .validators import tc_kimlik_dogrula


class BootstrapMixin:
    """Tüm alanlara Bootstrap sınıfı ekler."""

    def _bootstrap(self):
        for f in self.fields.values():
            w = f.widget
            if isinstance(w, (forms.CheckboxInput,)):
                w.attrs.setdefault("class", "form-check-input")
            elif isinstance(w, (forms.Select, forms.SelectMultiple)):
                w.attrs.setdefault("class", "form-select")
            else:
                w.attrs.setdefault("class", "form-control")


class GirisFormu(BootstrapMixin, AuthenticationForm):
    """Başarısız deneme sayısına göre geçici kilit uygulayan giriş formu."""

    username = forms.CharField(label="T.C. Kimlik No / Kullanıcı adı", max_length=150)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap()

    def clean(self):
        if giris_kilitli_mi(self.cleaned_data.get("username")):
            raise forms.ValidationError(kilit_mesaji(), code="kilitli")
        return super().clean()


class VatandasKayitFormu(BootstrapMixin, UserCreationForm):
    tc_kimlik_no = forms.CharField(label="T.C. Kimlik No", max_length=11, validators=[tc_kimlik_dogrula])
    first_name = forms.CharField(label="Ad", max_length=150)
    last_name = forms.CharField(label="Soyad", max_length=150)
    email = forms.EmailField(label="E-posta")
    telefon = forms.CharField(label="Telefon", max_length=20, required=False)
    dogum_tarihi = forms.DateField(label="Doğum tarihi", widget=forms.DateInput(attrs={"type": "date"}))
    cinsiyet = forms.ChoiceField(label="Cinsiyet", choices=Kullanici.Cinsiyet.choices)
    kvkk = forms.BooleanField(label="Kişisel verilerin işlenmesine ilişkin aydınlatma metnini okudum.")

    class Meta:
        model = Kullanici
        fields = ("tc_kimlik_no", "first_name", "last_name", "email", "telefon", "dogum_tarihi", "cinsiyet")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap()

    def clean_tc_kimlik_no(self):
        tc = self.cleaned_data["tc_kimlik_no"]
        if Kullanici.objects.filter(tc_kimlik_no=tc).exists() or Kullanici.objects.filter(username=tc).exists():
            raise forms.ValidationError("Bu T.C. Kimlik No ile kayıtlı bir hesap zaten var.")
        return tc

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if Kullanici.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Bu e-posta adresi kullanımda.")
        return email

    def clean_dogum_tarihi(self):
        d = self.cleaned_data["dogum_tarihi"]
        if d > timezone.localdate():
            raise forms.ValidationError("Doğum tarihi gelecekte olamaz.")
        return d

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["tc_kimlik_no"]
        user.rol = Rol.VATANDAS
        if commit:
            user.save()
        return user


class ProfilFormu(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Kullanici
        fields = ("first_name", "last_name", "email", "telefon", "eposta_bildirim")
        labels = {"first_name": "Ad", "last_name": "Soyad", "email": "E-posta"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap()

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").lower()
        if email and Kullanici.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Bu e-posta adresi kullanımda.")
        return email
