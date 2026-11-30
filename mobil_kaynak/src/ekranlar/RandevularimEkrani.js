// Vatandaşın randevuları: onaylama, değiştirme, iptal (Senaryo 4).
import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { api } from '../api';
import { BosDurum, Buton, Ekran, HataKutusu, Kart, Rozet, Sekmeler, Yukleniyor, st } from '../bilesenler';
import { saat, uzunTarih } from '../tarih';

export default function RandevularimEkrani({ nav }) {
  const [tur, setTur] = useState('aktif');
  const [liste, setListe] = useState(null);
  const [yenileniyor, setYenileniyor] = useState(false);
  const [hata, setHata] = useState('');

  const yukle = useCallback(async () => {
    setHata('');
    try { setListe(await api.randevular(tur)); } catch (e) { setHata(e.message); setListe([]); }
  }, [tur]);

  useEffect(() => { setListe(null); yukle(); }, [yukle]);

  const yenile = async () => { setYenileniyor(true); await yukle(); setYenileniyor(false); };

  const islem = async (fn, basari) => {
    try { await fn(); if (basari) Alert.alert(basari); await yukle(); } catch (e) { Alert.alert('İşlem yapılamadı', e.message); }
  };

  const iptal = (r) => Alert.alert('Randevu iptal edilsin mi?',
    `${uzunTarih(r.tarih)} ${saat(r.baslangic_saati)}\n${r.hekim_adi}`, [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'İptal et', style: 'destructive',
        onPress: () => islem(() => api.randevuIptal(r.id, 'Vatandaş tarafından iptal (mobil)'), 'Randevu iptal edildi') },
    ]);

  return (
    <Ekran baslik="Randevularım" yenile={yenile} yenileniyor={yenileniyor}>
      <Sekmeler deger={tur} onSec={setTur}
        secenekler={[{ deger: 'aktif', etiket: 'Aktif' }, { deger: 'gecmis', etiket: 'Geçmiş' }]} />
      <HataKutusu mesaj={hata} />
      {liste === null ? <Yukleniyor /> : null}
      {liste && liste.length === 0 ? (
        <BosDurum baslik={tur === 'aktif' ? 'Aktif randevunuz yok' : 'Geçmiş randevunuz yok'}>
          {tur === 'aktif' ? <Buton baslik="Randevu al" onPress={() => nav.sekmeyeGit('ara')} /> : null}
        </BosDurum>
      ) : null}
      {(liste || []).map((r) => (
        <Kart key={r.id}>
          <View style={[st.satir, { justifyContent: 'space-between', marginBottom: 6 }]}>
            <Text style={st.baslik}>{saat(r.baslangic_saati)}  ·  {uzunTarih(r.tarih)}</Text>
          </View>
          <Rozet durum={r.durum} metin={r.durum_adi} />
          <Text style={[st.metin, { marginTop: 8, fontWeight: '600' }]}>{r.hekim_adi}</Text>
          <Text style={st.soluk}>{r.klinik_adi}</Text>
          <Text style={st.soluk}>{r.hastane_adi}</Text>
          {r.iptal_nedeni ? <Text style={[st.soluk, { marginTop: 4 }]}>İptal nedeni: {r.iptal_nedeni}</Text> : null}
          {tur === 'aktif' ? (
            <View style={[st.satir, { marginTop: 12, gap: 8 }]}>
              <Buton kucuk baslik="Değiştir" tur="cizgi" style={{ flex: 1 }}
                onPress={() => nav.ac('degistir', { degistir: r })} />
              <Buton kucuk baslik="İptal" tur="tehlike" style={{ flex: 1 }} onPress={() => iptal(r)} />
            </View>
          ) : null}
        </Kart>
      ))}
    </Ekran>
  );
}
