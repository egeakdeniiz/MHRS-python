import React, { useState } from 'react';
import { Alert, KeyboardAvoidingView, Platform } from 'react-native';
import { api } from '../api';
import { Alan, Buton, Ekran, HataKutusu, Kart, st } from '../bilesenler';

export default function KayitEkrani({ geri }) {
  const [b, setB] = useState({ tc_kimlik_no: '', first_name: '', last_name: '', email: '', telefon: '',
    dogum_tarihi: '', password: '', password2: '' });
  const [hata, setHata] = useState('');
  const [yukleniyor, setYukleniyor] = useState(false);
  const d = (k) => (v) => setB((o) => ({ ...o, [k]: v }));

  const kaydet = async () => {
    setHata('');
    if (b.password !== b.password2) { setHata('Şifreler eşleşmiyor.'); return; }
    if (b.dogum_tarihi && !/^\d{4}-\d{2}-\d{2}$/.test(b.dogum_tarihi)) {
      setHata('Doğum tarihini YYYY-AA-GG biçiminde girin (ör. 1990-05-21).'); return;
    }
    setYukleniyor(true);
    try {
      const { password2, ...gonder } = b;
      if (!gonder.dogum_tarihi) delete gonder.dogum_tarihi;
      await api.kayit(gonder);
      Alert.alert('Kayıt tamamlandı', 'T.C. Kimlik No ve şifrenle giriş yapabilirsin.', [{ text: 'Tamam', onPress: geri }]);
    } catch (e) {
      setHata(e.message);
    } finally {
      setYukleniyor(false);
    }
  };

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <Ekran baslik="Vatandaş kaydı" geri={geri}>
        <Kart>
          <HataKutusu mesaj={hata} />
          <Alan etiket="T.C. Kimlik No" value={b.tc_kimlik_no} onChangeText={d('tc_kimlik_no')}
            keyboardType="number-pad" maxLength={11} />
          <Alan etiket="Ad" value={b.first_name} onChangeText={d('first_name')} />
          <Alan etiket="Soyad" value={b.last_name} onChangeText={d('last_name')} />
          <Alan etiket="E-posta" value={b.email} onChangeText={d('email')} keyboardType="email-address"
            autoCapitalize="none" />
          <Alan etiket="Telefon (isteğe bağlı)" value={b.telefon} onChangeText={d('telefon')}
            keyboardType="phone-pad" />
          <Alan etiket="Doğum tarihi (isteğe bağlı)" value={b.dogum_tarihi} onChangeText={d('dogum_tarihi')}
            placeholder="YYYY-AA-GG" />
          <Alan etiket="Şifre" value={b.password} onChangeText={d('password')} secureTextEntry
            ipucu="En az 8 karakter; çok basit veya yalnızca rakamdan oluşan şifreler kabul edilmez." />
          <Alan etiket="Şifre (tekrar)" value={b.password2} onChangeText={d('password2')} secureTextEntry />
          <Buton baslik="Kayıt ol" onPress={kaydet} yukleniyor={yukleniyor} />
        </Kart>
      </Ekran>
    </KeyboardAvoidingView>
  );
}
