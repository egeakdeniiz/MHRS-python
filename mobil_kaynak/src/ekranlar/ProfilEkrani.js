import React, { useEffect, useState } from 'react';
import { Alert, Switch, Text, View } from 'react-native';
import { api, kullaniciKaydet, sunucuAdresi } from '../api';
import { Alan, BilgiSatiri, Buton, Ekran, HataKutusu, Kart, Yukleniyor, st } from '../bilesenler';
import { renk } from '../tema';

export default function ProfilEkrani({ nav }) {
  const [b, setB] = useState(null);
  const [hata, setHata] = useState('');
  const [kaydediliyor, setKaydediliyor] = useState(false);

  useEffect(() => {
    api.ben().then(setB).catch((e) => { setHata(e.message); setB(nav.kullanici); });
  }, []);

  const d = (k) => (v) => setB((o) => ({ ...o, [k]: v }));

  const kaydet = async () => {
    setKaydediliyor(true); setHata('');
    try {
      const y = await api.benGuncelle({ first_name: b.first_name, last_name: b.last_name, email: b.email,
        telefon: b.telefon, eposta_bildirim: b.eposta_bildirim });
      setB(y);
      await kullaniciKaydet(y);
      nav.kullaniciGuncelle(y);
      Alert.alert('Bilgileriniz güncellendi');
    } catch (e) { setHata(e.message); } finally { setKaydediliyor(false); }
  };

  const cikis = () => Alert.alert('Çıkış yapılsın mı?', '', [
    { text: 'Vazgeç', style: 'cancel' }, { text: 'Çıkış yap', style: 'destructive', onPress: nav.cikisYap },
  ]);

  if (!b) return <Ekran baslik="Profil"><Yukleniyor /></Ekran>;
  return (
    <Ekran baslik="Profil" altBaslik={b.rol_adi}>
      <Kart>
        <Text style={st.baslik}>{b.ad_soyad || `${b.first_name} ${b.last_name}`}</Text>
        <BilgiSatiri etiket="Rol" deger={b.rol_adi} />
        <BilgiSatiri etiket={b.rol === 'VATANDAS' ? 'T.C. Kimlik No' : 'Kullanıcı adı'}
          deger={b.rol === 'VATANDAS' ? (b.maskeli_tc || b.username) : b.username} />
        {b.hastane_adi ? <BilgiSatiri etiket="Hastane" deger={b.hastane_adi} /> : null}
        <BilgiSatiri etiket="Sunucu" deger={sunucuAdresi()} />
      </Kart>

      <Kart>
        <HataKutusu mesaj={hata} />
        <Alan etiket="Ad" value={b.first_name} onChangeText={d('first_name')} />
        <Alan etiket="Soyad" value={b.last_name} onChangeText={d('last_name')} />
        <Alan etiket="E-posta" value={b.email} onChangeText={d('email')} keyboardType="email-address"
          autoCapitalize="none" />
        <Alan etiket="Telefon" value={b.telefon || ''} onChangeText={d('telefon')} keyboardType="phone-pad" />
        <View style={[st.satir, { justifyContent: 'space-between', marginBottom: 14 }]}>
          <Text style={[st.metin, { flex: 1 }]}>Bildirimleri e-posta ile de gönder</Text>
          <Switch value={!!b.eposta_bildirim} onValueChange={d('eposta_bildirim')}
            trackColor={{ true: renk.vurgu }} thumbColor={b.eposta_bildirim ? renk.ana : undefined} />
        </View>
        <Buton baslik="Kaydet" onPress={kaydet} yukleniyor={kaydediliyor} />
      </Kart>

      <Kart>
        <Buton baslik="Şifre değiştir" tur="sade" style={{ marginBottom: 10 }}
          onPress={() => nav.ac('web', { yol: '/profil/sifre/', baslik: 'Şifre değiştir' })} />
        <Buton baslik="Web sitesini uygulamada aç" tur="sade" style={{ marginBottom: 10 }}
          onPress={() => nav.ac('web', { yol: '/', baslik: 'Web sitesi' })} />
        <Buton baslik="Çıkış yap" tur="tehlike" onPress={cikis} />
      </Kart>
    </Ekran>
  );
}
