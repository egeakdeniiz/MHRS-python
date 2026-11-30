from django import forms

from accounts.forms import BootstrapMixin
from merkez.models import Hastane, Hekim, Il, Ilce, Klinik


def _deger(data, ad):
    if not data:
        return None
    v = data.get(ad)
    return v if v not in ("", None) else None


class RandevuAramaFormu(BootstrapMixin, forms.Form):
    il = forms.ModelChoiceField(Il.objects.all(), required=False, empty_label="Tüm iller", label="İl")
    ilce = forms.ModelChoiceField(Ilce.objects.all(), required=False, empty_label="Tüm ilçeler", label="İlçe")
    hastane = forms.ModelChoiceField(Hastane.objects.filter(aktif=True), required=False,
                                     empty_label="Hastane seçiniz", label="Hastane")
    klinik = forms.ModelChoiceField(Klinik.objects.filter(aktif=True), empty_label="Klinik seçiniz", label="Klinik")
    hekim = forms.ModelChoiceField(Hekim.objects.filter(aktif=True).select_related("kullanici"), required=False,
                                   empty_label="Hekim seçiniz", label="Hekim")
    baslangic = forms.DateField(required=False, label="Başlangıç", widget=forms.DateInput(attrs={"type": "date"}))
    bitis = forms.DateField(required=False, label="Bitiş", widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        data = self.data or self.initial
        il, ilce, hastane, klinik = (_deger(data, k) for k in ("il", "ilce", "hastane", "klinik"))
        if il:
            self.fields["ilce"].queryset = Ilce.objects.filter(il_id=il)
            self.fields["hastane"].queryset = self.fields["hastane"].queryset.filter(ilce__il_id=il)
        if ilce:
            self.fields["hastane"].queryset = self.fields["hastane"].queryset.filter(ilce_id=ilce)
        atama = {}
        if klinik:
            atama["atamalar__klinik_id"] = klinik
        if hastane:
            atama["atamalar__hastane_id"] = hastane
        hekimler = self.fields["hekim"].queryset
        if atama:
            # Tek filter() çağrısı: koşullar aynı atama kaydına uygulanır
            hekimler = hekimler.filter(atamalar__aktif=True, **atama)
        self.fields["hekim"].queryset = hekimler.distinct()
        self._bootstrap()

    def clean(self):
        cd = super().clean()
        if cd.get("baslangic") and cd.get("bitis") and cd["bitis"] < cd["baslangic"]:
            raise forms.ValidationError("Bitiş tarihi başlangıçtan önce olamaz.")
        return cd


class BeklemeTalebiFormu(BootstrapMixin, forms.Form):
    il = forms.ModelChoiceField(Il.objects.all(), required=False, empty_label="İl seçiniz", label="İl")
    ilce = forms.ModelChoiceField(Ilce.objects.all(), required=False, empty_label="İlçe seçiniz", label="İlçe")
    hastane = forms.ModelChoiceField(Hastane.objects.filter(aktif=True), required=False, empty_label="Hastane seçiniz",
                                     label="Hastane")
    klinik = forms.ModelChoiceField(Klinik.objects.filter(aktif=True), empty_label="Klinik seçiniz", label="Klinik")
    hekim = forms.ModelChoiceField(Hekim.objects.filter(aktif=True).select_related("kullanici"), required=False,
                                  empty_label="Hekim seçiniz", label="Tercih Edilen Hekim")
    baslangic_tarihi = forms.DateField(label="Başlangıç tarihi", widget=forms.DateInput(attrs={"type": "date"}))
    bitis_tarihi = forms.DateField(label="Bitiş tarihi", widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap()
