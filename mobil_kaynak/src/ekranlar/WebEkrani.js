// Web panelini uygulama içinde, oturum açık şekilde gösterir.
// Şifre WebView'e verilmez: API'den 60 sn geçerli, tek kullanımlık kod alınır ve /mobil-giris/ ile oturum açılır.
import React, { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, BackHandler, Pressable, Text, View } from 'react-native';
import { WebView } from 'react-native-webview';
import { api, sunucuAdresi } from '../api';
import { BosDurum, Buton, UstBar, st } from '../bilesenler';
import { renk } from '../tema';

export default function WebEkrani({ yol = '/', baslik = 'Web', geri }) {
  const [adres, setAdres] = useState(null);
  const [hata, setHata] = useState('');
  const [geriGidebilir, setGeriGidebilir] = useState(false);
  const web = useRef(null);

  const hazirla = async () => {
    setHata(''); setAdres(null);
    try {
      const { kod } = await api.webKodu();
      setAdres(`${sunucuAdresi()}/mobil-giris/?kod=${encodeURIComponent(kod)}&sonra=${encodeURIComponent(yol)}`);
    } catch (e) { setHata(e.message); }
  };
  useEffect(() => { hazirla(); }, [yol]);

  // Android geri tuşu önce web sayfasında geri gider
  useEffect(() => {
    const abonelik = BackHandler.addEventListener('hardwareBackPress', () => {
      if (geriGidebilir && web.current) { web.current.goBack(); return true; }
      return false;
    });
    return () => abonelik.remove();
  }, [geriGidebilir]);

  return (
    <View style={st.ekran}>
      <UstBar baslik={baslik} geri={geri} sag={(
        <Pressable onPress={() => (web.current ? web.current.reload() : hazirla())} hitSlop={10}>
          <Text style={{ color: renk.beyaz, fontSize: 20 }}>⟳</Text>
        </Pressable>
      )} />
      {hata ? (
        <BosDurum baslik="Sayfa açılamadı" metin={hata}>
          <Buton baslik="Tekrar dene" onPress={hazirla} />
        </BosDurum>
      ) : null}
      {!hata && !adres ? <ActivityIndicator style={{ marginTop: 40 }} size="large" color={renk.ana} /> : null}
      {adres ? (
        <WebView
          ref={web}
          source={{ uri: adres }}
          startInLoadingState
          sharedCookiesEnabled
          renderLoading={() => (
            <ActivityIndicator style={{ position: 'absolute', top: 40, alignSelf: 'center' }} size="large"
              color={renk.ana} />
          )}
          onNavigationStateChange={(n) => setGeriGidebilir(n.canGoBack)}
          onError={() => setHata('Sayfa yüklenemedi. Sunucunun çalıştığını kontrol edin.')}
          style={{ flex: 1 }}
        />
      ) : null}
    </View>
  );
}
