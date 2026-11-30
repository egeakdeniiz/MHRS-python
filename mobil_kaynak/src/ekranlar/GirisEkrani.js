import React, { useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, Text, View } from 'react-native';
import { api, istek, sunucuAdresi, sunucuAyarla } from '../api';
import { Alan, Buton, HataKutusu, Kart, st } from '../bilesenler';
import { renk, ustBosluk } from '../tema';

export default function GirisEkrani({ onGiris, onKayit }) {
  const [sunucu, setSunucu] = useState(sunucuAdresi() || 'http://192.168.1.');
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState('');
  const [mesaj, setMesaj] = useState('');
  const [yukleniyor, setYukleniyor] = useState(false);

  const baglantiDene = async () => {
    setHata(''); setMesaj('');
    try {
      await sunucuAyarla(sunucu);
      setSunucu(sunucuAdresi());
      await istek('iller/', { kimlikli: false });
      setMesaj('Sunucuya bağlanıldı ✓');
    } catch (e) { setHata(e.message); }
  };

  const girisYap = async () => {
    setHata(''); setMesaj('');
    if (!kullaniciAdi || !sifre) { setHata('T.C. Kimlik No / kullanıcı adı ve şifre giriniz.'); return; }
    setYukleniyor(true);
    try {
      await sunucuAyarla(sunucu);
      const y = await api.giris(kullaniciAdi, sifre);
      await onGiris(y.token, y.kullanici);
    } catch (e) {
      setHata(e.message);
    } finally {
      setYukleniyor(false);
    }
  };

  return (
    <KeyboardAvoidingView style={{ flex: 1, backgroundColor: renk.ana }}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView contentContainerStyle={{ padding: 20, paddingTop: ustBosluk + 30 }}
        keyboardShouldPersistTaps="handled">
        <View style={{ alignItems: 'center', marginBottom: 26 }}>
          <View style={{ width: 74, height: 74, borderRadius: 22, backgroundColor: renk.beyaz,
            alignItems: 'center', justifyContent: 'center', marginBottom: 14 }}>
            <Text style={{ fontSize: 34, fontWeight: '900', color: renk.ana }}>+</Text>
          </View>
          <Text style={{ color: renk.beyaz, fontSize: 26, fontWeight: '800' }}>Merkezi Randevu</Text>
          <Text style={{ color: '#cfe6f3', marginTop: 4 }}>Grup 3 · MHRS benzeri randevu sistemi</Text>
        </View>

        <Kart>
          <HataKutusu mesaj={hata} />
          {mesaj ? <Text style={{ color: renk.basari, marginBottom: 10 }}>{mesaj}</Text> : null}
          <Alan etiket="T.C. Kimlik No / Kullanıcı adı" value={kullaniciAdi} onChangeText={setKullaniciAdi}
            autoCapitalize="none" autoCorrect={false} placeholder="ör. 25881399814 veya hekim3" />
          <Alan etiket="Şifre" value={sifre} onChangeText={setSifre} secureTextEntry placeholder="Şifre"
            onSubmitEditing={girisYap} />
          <Buton baslik="Giriş yap" onPress={girisYap} yukleniyor={yukleniyor} />
          <Pressable onPress={onKayit} style={{ marginTop: 16, alignItems: 'center' }}>
            <Text style={{ color: renk.ana, fontWeight: '700' }}>Hesabın yok mu? Vatandaş kaydı oluştur</Text>
          </Pressable>
        </Kart>

        <Kart>
          <Text style={st.baslik}>Sunucu adresi</Text>
          <Text style={[st.soluk, { marginBottom: 10 }]}>
            Bilgisayarında çalışan Django sunucusunun adresi. Bilgisayarda "ipconfig" ile bulduğun IPv4 adresinin
            sonuna :8000 ekle.
          </Text>
          <Alan value={sunucu} onChangeText={setSunucu} autoCapitalize="none" autoCorrect={false}
            keyboardType="url" placeholder="http://192.168.1.35:8000" />
          <Buton baslik="Bağlantıyı dene" tur="cizgi" kucuk onPress={baglantiDene} />
        </Kart>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}
