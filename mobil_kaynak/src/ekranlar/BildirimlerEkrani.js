import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Pressable, Text, View } from 'react-native';
import { api } from '../api';
import { BosDurum, Ekran, HataKutusu, Kart, Yukleniyor, st } from '../bilesenler';
import { zamanOnce } from '../tarih';
import { renk } from '../tema';

export default function BildirimlerEkrani({ nav }) {
  const [liste, setListe] = useState(null);
  const [hata, setHata] = useState('');
  const [yenileniyor, setYenileniyor] = useState(false);
  const vatandas = nav.kullanici.rol === 'VATANDAS';

  const yukle = useCallback(async () => {
    setHata('');
    try { setListe(await api.bildirimler()); } catch (e) { setHata(e.message); setListe([]); }
    nav.bildirimSayisiYenile();
  }, []);
  useEffect(() => { yukle(); }, [yukle]);

  const ac = async (b) => {
    if (!b.okundu) {
      try { await api.bildirimOkundu(b.id); } catch (e) { /* okundu işaretlenemese de devam */ }
    }
    await yukle();
    if (vatandas && b.bekleme_talebi) nav.sekmeyeGit('bekleme');
    else if (vatandas && b.randevu) nav.sekmeyeGit('randevular');
    else Alert.alert(b.baslik, b.mesaj);
  };

  const tumunuOkundu = async () => {
    try { await api.tumBildirimlerOkundu(); await yukle(); } catch (e) { Alert.alert('Hata', e.message); }
  };

  const okunmamis = (liste || []).filter((b) => !b.okundu).length;
  return (
    <Ekran baslik="Bildirimler" altBaslik={okunmamis ? `${okunmamis} okunmamış` : 'Hepsi okundu'}
      yenile={async () => { setYenileniyor(true); await yukle(); setYenileniyor(false); }} yenileniyor={yenileniyor}
      sag={okunmamis ? (
        <Pressable onPress={tumunuOkundu} hitSlop={10}>
          <Text style={{ color: renk.beyaz, fontWeight: '700' }}>Tümü okundu</Text>
        </Pressable>
      ) : null}>
      <HataKutusu mesaj={hata} />
      {liste === null ? <Yukleniyor /> : null}
      {liste && liste.length === 0 ? <BosDurum baslik="Bildiriminiz yok" /> : null}
      {(liste || []).map((b) => (
        <Kart key={b.id} onPress={() => ac(b)} style={!b.okundu && { borderLeftWidth: 4, borderLeftColor: renk.ana }}>
          <View style={[st.satir, { justifyContent: 'space-between' }]}>
            <Text style={[st.baslik, { flex: 1 }, b.okundu && { fontWeight: '500' }]}>{b.baslik}</Text>
            <Text style={st.soluk}>{zamanOnce(b.olusturma_zamani)}</Text>
          </View>
          <Text style={[st.metin, { marginTop: 4 }]}>{b.mesaj}</Text>
        </Kart>
      ))}
    </Ekran>
  );
}
