// Hekim paneli: günlük randevular ve muayene durumu girişi (Senaryo 5).
import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Pressable, Text, View } from 'react-native';
import { api } from '../api';
import { BosDurum, Buton, Ekran, HataKutusu, Kart, Rozet, Yukleniyor, st } from '../bilesenler';
import { bugunIso, gunEkle, saat, uzunTarih } from '../tarih';
import { renk } from '../tema';

export default function HekimTakvimEkrani({ nav }) {
  const [gun, setGun] = useState(bugunIso());
  const [liste, setListe] = useState(null);
  const [hata, setHata] = useState('');
  const [yenileniyor, setYenileniyor] = useState(false);

  const yukle = useCallback(async () => {
    setHata('');
    try { setListe(await api.hekimRandevulari(gun, gun)); } catch (e) { setHata(e.message); setListe([]); }
  }, [gun]);
  useEffect(() => { setListe(null); yukle(); }, [yukle]);

  const durumGir = (r, durum) => Alert.alert(
    durum === 'TAMAMLANDI' ? 'Muayene tamamlandı olarak işaretlensin mi?' : '"Gelmedi" olarak işaretlensin mi?',
    `${saat(r.baslangic_saati)} · ${r.vatandas_adi}`, [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'Onayla', onPress: async () => {
        try { await api.muayeneDurumu(r.id, durum); await yukle(); } catch (e) { Alert.alert('İşlenemedi', e.message); }
      } },
    ]);

  const gecmisVeyaBugun = gun <= bugunIso();
  const sayilar = (liste || []).reduce((a, r) => ({ ...a, [r.durum]: (a[r.durum] || 0) + 1 }), {});

  return (
    <Ekran baslik="Takvimim" altBaslik={nav.kullanici.ad_soyad}
      yenile={async () => { setYenileniyor(true); await yukle(); setYenileniyor(false); }} yenileniyor={yenileniyor}>
      <Kart style={[st.satir, { justifyContent: 'space-between' }]}>
        <Pressable onPress={() => setGun(gunEkle(gun, -1))} hitSlop={10}>
          <Text style={{ fontSize: 26, color: renk.ana, paddingHorizontal: 8 }}>‹</Text>
        </Pressable>
        <Pressable onPress={() => setGun(bugunIso())} style={{ alignItems: 'center', flex: 1 }}>
          <Text style={st.baslik}>{uzunTarih(gun)}</Text>
          <Text style={st.soluk}>{gun === bugunIso() ? 'Bugün' : 'Bugüne dönmek için dokunun'}</Text>
        </Pressable>
        <Pressable onPress={() => setGun(gunEkle(gun, 1))} hitSlop={10}>
          <Text style={{ fontSize: 26, color: renk.ana, paddingHorizontal: 8 }}>›</Text>
        </Pressable>
      </Kart>

      {liste && liste.length ? (
        <Text style={st.bolumBaslik}>
          {liste.length} RANDEVU · {sayilar.TAMAMLANDI || 0} TAMAMLANDI · {sayilar.GELMEDI || 0} GELMEDİ
        </Text>
      ) : null}
      <HataKutusu mesaj={hata} />
      {liste === null ? <Yukleniyor /> : null}
      {liste && liste.length === 0 ? <BosDurum baslik="Bu gün için randevu yok" /> : null}
      {(liste || []).map((r) => (
        <Kart key={r.id}>
          <View style={[st.satir, { justifyContent: 'space-between' }]}>
            <Text style={[st.baslik, { fontSize: 18 }]}>{saat(r.baslangic_saati)}</Text>
            <Rozet durum={r.durum} metin={r.durum_adi} />
          </View>
          <Text style={[st.metin, { fontWeight: '600', marginTop: 4 }]}>{r.vatandas_adi}</Text>
          <Text style={st.soluk}>T.C. {r.vatandas_tc} · {r.klinik_adi}</Text>
          <Text style={st.soluk}>{r.hastane_adi}</Text>
          {gecmisVeyaBugun ? (
            <View style={[st.satir, { marginTop: 12, gap: 8 }]}>
              <Buton kucuk style={{ flex: 1 }} tur={r.durum === 'TAMAMLANDI' ? 'basari' : 'cizgi'} baslik="Geldi"
                onPress={() => durumGir(r, 'TAMAMLANDI')} devreDisi={r.durum === 'TAMAMLANDI'} />
              <Buton kucuk style={{ flex: 1 }} tur="tehlike" baslik="Gelmedi"
                onPress={() => durumGir(r, 'GELMEDI')} devreDisi={r.durum === 'GELMEDI'} />
            </View>
          ) : null}
        </Kart>
      ))}
      <Buton baslik="Haftalık takvim ve çalışma planı" tur="sade"
        onPress={() => nav.ac('web', { yol: '/panel/hekim/', baslik: 'Hekim takvimi' })} />
    </Ekran>
  );
}
