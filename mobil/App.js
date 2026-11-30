// MHRS Grup 3 — mobil uygulama (Expo). Django sunucusundaki REST API'yi kullanır; web sitesi aynen çalışmaya devam eder.
import { StatusBar } from 'expo-status-bar';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { BackHandler, Pressable, StyleSheet, Text, View } from 'react-native';
import { api, ayarlariYukle, oturumDustugundeCagir, oturumKaydet, oturumTemizle } from './src/api';
import { Yukleniyor } from './src/bilesenler';
import BeklemeEkrani from './src/ekranlar/BeklemeEkrani';
import BildirimlerEkrani from './src/ekranlar/BildirimlerEkrani';
import GirisEkrani from './src/ekranlar/GirisEkrani';
import HastaneRandevularEkrani from './src/ekranlar/HastaneRandevularEkrani';
import HekimTakvimEkrani from './src/ekranlar/HekimTakvimEkrani';
import KayitEkrani from './src/ekranlar/KayitEkrani';
import ProfilEkrani from './src/ekranlar/ProfilEkrani';
import RandevuAlEkrani from './src/ekranlar/RandevuAlEkrani';
import RandevularimEkrani from './src/ekranlar/RandevularimEkrani';
import WebEkrani from './src/ekranlar/WebEkrani';
import YonetimEkrani from './src/ekranlar/YonetimEkrani';
import { renk } from './src/tema';

// Rol bazlı alt menü (web'deki rol/yetki matrisinin karşılığı)
const SEKMELER = {
  VATANDAS: [
    { ad: 'ara', etiket: 'Randevu Al', simge: '🔍', bilesen: RandevuAlEkrani },
    { ad: 'randevular', etiket: 'Randevularım', simge: '📅', bilesen: RandevularimEkrani },
    { ad: 'bekleme', etiket: 'Bekleme', simge: '⏳', bilesen: BeklemeEkrani },
    { ad: 'bildirim', etiket: 'Bildirimler', simge: '🔔', bilesen: BildirimlerEkrani },
    { ad: 'profil', etiket: 'Profil', simge: '👤', bilesen: ProfilEkrani },
  ],
  HEKIM: [
    { ad: 'takvim', etiket: 'Takvim', simge: '📅', bilesen: HekimTakvimEkrani },
    { ad: 'bildirim', etiket: 'Bildirimler', simge: '🔔', bilesen: BildirimlerEkrani },
    { ad: 'profil', etiket: 'Profil', simge: '👤', bilesen: ProfilEkrani },
  ],
  HASTANE_YONETICISI: [
    { ad: 'yonetim', etiket: 'Panel', simge: '📊', bilesen: YonetimEkrani },
    { ad: 'hrandevu', etiket: 'Randevular', simge: '📋', bilesen: HastaneRandevularEkrani },
    { ad: 'bildirim', etiket: 'Bildirimler', simge: '🔔', bilesen: BildirimlerEkrani },
    { ad: 'profil', etiket: 'Profil', simge: '👤', bilesen: ProfilEkrani },
  ],
  SISTEM_YONETICISI: [
    { ad: 'yonetim', etiket: 'Panel', simge: '📊', bilesen: YonetimEkrani },
    { ad: 'profil', etiket: 'Profil', simge: '👤', bilesen: ProfilEkrani },
  ],
};

export default function App() {
  const [hazir, setHazir] = useState(false);
  const [kullanici, setKullanici] = useState(null);
  const [kayitModu, setKayitModu] = useState(false);
  const [sekme, setSekme] = useState(null);
  const [yigin, setYigin] = useState([]); // sekmenin üstünde açılan ekranlar: { ad, params }
  const [okunmamis, setOkunmamis] = useState(0);

  const cikisYap = useCallback(async () => {
    // Sunucuya çıkış bildirimi arka planda gider; sunucuya ulaşılamasa bile (ör. eski IP) beklemeden çıkılır
    api.cikis().catch(() => {});
    await oturumTemizle();
    setKullanici(null); setYigin([]); setSekme(null); setOkunmamis(0);
  }, []);

  useEffect(() => {
    oturumDustugundeCagir(async () => {
      await oturumTemizle();
      setKullanici(null); setYigin([]); setSekme(null);
    });
    ayarlariYukle().then(({ token, kullanici: k }) => {
      if (token && k) {
        setKullanici(k);
        api.ben().then((guncel) => setKullanici(guncel)).catch(() => {});
      }
      setHazir(true);
    });
  }, []);

  const sekmeler = kullanici ? (SEKMELER[kullanici.rol] || SEKMELER.VATANDAS) : [];
  useEffect(() => {
    if (kullanici && !sekmeler.find((s) => s.ad === sekme)) setSekme(sekmeler[0].ad);
  }, [kullanici]);

  const bildirimSayisiYenile = useCallback(() => {
    api.bildirimler(true).then((l) => setOkunmamis(l.length)).catch(() => {});
  }, []);
  useEffect(() => { if (kullanici) bildirimSayisiYenile(); }, [kullanici, sekme]);

  // Android geri tuşu: üstte açılan ekranı kapat. Bir kez kaydedilir; böylece sonradan açılan web ekranının
  // dinleyicisi önce çalışır (web sayfasında geri gidebiliyorsa önce o gider).
  const yiginUzunlugu = useRef(0);
  yiginUzunlugu.current = yigin.length;
  useEffect(() => {
    const abonelik = BackHandler.addEventListener('hardwareBackPress', () => {
      if (yiginUzunlugu.current) { setYigin((y) => y.slice(0, -1)); return true; }
      return false;
    });
    return () => abonelik.remove();
  }, []);

  const nav = {
    kullanici,
    ac: (ad, params = {}) => setYigin((y) => [...y, { ad, params }]),
    geri: () => setYigin((y) => y.slice(0, -1)),
    sekmeyeGit: (ad) => { setYigin([]); setSekme(ad); },
    cikisYap,
    kullaniciGuncelle: setKullanici,
    bildirimSayisiYenile,
  };

  if (!hazir) return <View style={{ flex: 1, justifyContent: 'center' }}><Yukleniyor /></View>;

  if (!kullanici) {
    return (
      <View style={{ flex: 1 }}>
        <StatusBar style="light" />
        {kayitModu ? <KayitEkrani geri={() => setKayitModu(false)} /> : (
          <GirisEkrani
            onKayit={() => setKayitModu(true)}
            onGiris={async (token, k) => { await oturumKaydet(token, k); setYigin([]); setSekme(null); setKullanici(k); }}
          />
        )}
      </View>
    );
  }

  const ust = yigin[yigin.length - 1];
  let icerik;
  if (ust && ust.ad === 'web') icerik = <WebEkrani {...ust.params} geri={nav.geri} />;
  else if (ust && ust.ad === 'degistir') icerik = <RandevuAlEkrani nav={nav} degistir={ust.params.degistir} geri={nav.geri} />;
  else {
    const aktif = sekmeler.find((s) => s.ad === sekme) || sekmeler[0];
    const Bilesen = aktif.bilesen;
    icerik = <Bilesen key={aktif.ad} nav={nav} />;
  }

  return (
    <View style={{ flex: 1, backgroundColor: renk.zemin }}>
      <StatusBar style="light" />
      <View style={{ flex: 1 }}>{icerik}</View>
      {!ust ? (
        <View style={stil.altMenu}>
          {sekmeler.map((s) => {
            const secili = s.ad === sekme;
            return (
              <Pressable key={s.ad} onPress={() => nav.sekmeyeGit(s.ad)} style={stil.sekme}>
                <View>
                  <Text style={[stil.simge, !secili && { opacity: 0.45 }]}>{s.simge}</Text>
                  {s.ad === 'bildirim' && okunmamis > 0 ? (
                    <View style={stil.rozet}><Text style={stil.rozetYazi}>{okunmamis > 9 ? '9+' : okunmamis}</Text></View>
                  ) : null}
                </View>
                <Text style={[stil.etiket, secili && { color: renk.ana, fontWeight: '700' }]} numberOfLines={1}>
                  {s.etiket}
                </Text>
              </Pressable>
            );
          })}
        </View>
      ) : null}
    </View>
  );
}

const stil = StyleSheet.create({
  altMenu: {
    flexDirection: 'row', backgroundColor: renk.beyaz, borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: renk.cizgi, paddingBottom: 22, paddingTop: 8,
  },
  sekme: { flex: 1, alignItems: 'center' },
  simge: { fontSize: 21, textAlign: 'center' },
  etiket: { fontSize: 11, color: renk.soluk, marginTop: 2 },
  rozet: {
    position: 'absolute', top: -4, right: -12, backgroundColor: renk.tehlike, borderRadius: 9, minWidth: 18,
    height: 18, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 4,
  },
  rozetYazi: { color: renk.beyaz, fontSize: 11, fontWeight: '700' },
});
