// Hastane yöneticisi: yalnızca kendi hastanesinin randevuları (veri izolasyonu sunucuda uygulanır).
import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Pressable, Text, View } from 'react-native';
import { api } from '../api';
import { BosDurum, Buton, Ekran, HataKutusu, Kart, Rozet, Yukleniyor, st } from '../bilesenler';
import { bugunIso, gunEkle, saat, uzunTarih } from '../tarih';
import { renk } from '../tema';

export default function HastaneRandevularEkrani({ nav }) {
  const [gun, setGun] = useState(bugunIso());
  const [liste, setListe] = useState(null);
  const [hata, setHata] = useState('');

  const yukle = useCallback(async () => {
    setHata('');
    try { setListe(await api.hastaneRandevulari({ baslangic: gun, bitis: gun })); } catch (e) {
      setHata(e.message); setListe([]);
    }
  }, [gun]);
  useEffect(() => { setListe(null); yukle(); }, [yukle]);

  const iptal = (r) => Alert.alert('Randevu hastane tarafından iptal edilsin mi?',
    `${saat(r.baslangic_saati)} · ${r.vatandas_adi}\n${r.hekim_adi}\nVatandaşa bildirim gönderilir.`, [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'İptal et', style: 'destructive', onPress: async () => {
        try { await api.hastaneRandevuIptal(r.id, 'Hastane tarafından iptal (mobil)'); await yukle(); } catch (e) {
          Alert.alert('İptal edilemedi', e.message);
        }
      } },
    ]);

  const aktif = (d) => d === 'OLUSTURULDU' || d === 'ONAYLANDI';
  return (
    <Ekran baslik="Hastane randevuları" altBaslik={nav.kullanici.hastane_adi}>
      <Kart style={[st.satir, { justifyContent: 'space-between' }]}>
        <Pressable onPress={() => setGun(gunEkle(gun, -1))} hitSlop={10}>
          <Text style={{ fontSize: 26, color: renk.ana, paddingHorizontal: 8 }}>‹</Text>
        </Pressable>
        <Pressable onPress={() => setGun(bugunIso())} style={{ alignItems: 'center', flex: 1 }}>
          <Text style={st.baslik}>{uzunTarih(gun)}</Text>
          <Text style={st.soluk}>{liste ? `${liste.length} randevu` : ''}</Text>
        </Pressable>
        <Pressable onPress={() => setGun(gunEkle(gun, 1))} hitSlop={10}>
          <Text style={{ fontSize: 26, color: renk.ana, paddingHorizontal: 8 }}>›</Text>
        </Pressable>
      </Kart>
      <HataKutusu mesaj={hata} />
      {liste === null ? <Yukleniyor /> : null}
      {liste && liste.length === 0 ? <BosDurum baslik="Bu gün için randevu yok" /> : null}
      {(liste || []).map((r) => (
        <Kart key={r.id}>
          <View style={[st.satir, { justifyContent: 'space-between' }]}>
            <Text style={st.baslik}>{saat(r.baslangic_saati)} · {r.klinik_adi}</Text>
            <Rozet durum={r.durum} metin={r.durum_adi} />
          </View>
          <Text style={st.metin}>{r.hekim_adi}</Text>
          <Text style={st.soluk}>{r.vatandas_adi} · T.C. {r.vatandas_tc}</Text>
          {aktif(r.durum) ? (
            <Buton kucuk tur="tehlike" baslik="İptal et" style={{ marginTop: 10, alignSelf: 'flex-start' }}
              onPress={() => iptal(r)} />
          ) : null}
        </Kart>
      ))}
    </Ekran>
  );
}
