// Bekleme listesi talepleri (Senaryo 2): uygun saat bildirildiğinde vatandaş saati seçip onaylar.
import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { api } from '../api';
import { BosDurum, Buton, Ekran, HataKutusu, Kart, Rozet, Yukleniyor, st } from '../bilesenler';
import SlotListesi from '../SlotListesi';
import { noktaliTarih, saat, uzunTarih } from '../tarih';

const ACIK = ['AKTIF', 'BILDIRILDI'];

export default function BeklemeEkrani({ nav }) {
  const [liste, setListe] = useState(null);
  const [acikTalep, setAcikTalep] = useState(null);
  const [slotlar, setSlotlar] = useState(null);
  const [hata, setHata] = useState('');
  const [yenileniyor, setYenileniyor] = useState(false);

  const yukle = useCallback(async () => {
    setHata('');
    try { setListe(await api.beklemeTalepleri()); } catch (e) { setHata(e.message); setListe([]); }
  }, []);
  useEffect(() => { yukle(); }, [yukle]);

  const saatleriGoster = async (t) => {
    if (acikTalep === t.id) { setAcikTalep(null); return; }
    setAcikTalep(t.id); setSlotlar(null);
    try { setSlotlar(await api.beklemeUygunSlotlar(t.id)); } catch (e) { setSlotlar([]); Alert.alert('Hata', e.message); }
  };

  const slotSec = (t) => (slot) => Alert.alert('Randevu alınsın mı?',
    `${uzunTarih(slot.tarih)} ${saat(slot.baslangic)}\n${slot.hekim_adi}\n${slot.hastane_adi}`, [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'Randevu al', onPress: async () => {
        try {
          await api.randevuAl({ hekim: slot.hekim_id, hastane: slot.hastane_id, klinik: slot.klinik_id,
            tarih: slot.tarih, baslangic: slot.baslangic, bekleme_talebi: t.id });
          Alert.alert('Randevunuz alındı', 'Bekleme talebiniz karşılandı.');
          nav.sekmeyeGit('randevular');
        } catch (e) { Alert.alert('Randevu alınamadı', e.message); saatleriGoster(t); }
      } },
    ]);

  const iptal = (t) => Alert.alert('Talep iptal edilsin mi?', t.klinik_adi, [
    { text: 'Vazgeç', style: 'cancel' },
    { text: 'İptal et', style: 'destructive', onPress: async () => {
      try { await api.beklemeTalebiIptal(t.id); await yukle(); } catch (e) { Alert.alert('Hata', e.message); }
    } },
  ]);

  return (
    <Ekran baslik="Bekleme listesi" altBaslik="Boş saat açılınca bildirim alırsınız"
      yenile={async () => { setYenileniyor(true); await yukle(); setYenileniyor(false); }} yenileniyor={yenileniyor}>
      <HataKutusu mesaj={hata} />
      {liste === null ? <Yukleniyor /> : null}
      {liste && liste.length === 0 ? (
        <BosDurum baslik="Bekleme talebiniz yok"
          metin="Randevu ararken boş saat bulunamazsa bekleme listesine katılabilirsiniz.">
          <Buton baslik="Randevu ara" onPress={() => nav.sekmeyeGit('ara')} />
        </BosDurum>
      ) : null}
      {(liste || []).map((t) => (
        <Kart key={t.id}>
          <Text style={st.baslik}>{t.klinik_adi}</Text>
          <Rozet durum={t.durum} metin={t.durum_adi} />
          <Text style={[st.soluk, { marginTop: 8 }]}>
            {noktaliTarih(t.baslangic_tarihi)} – {noktaliTarih(t.bitis_tarihi)} arası
            {t.bildirim_sayisi ? ` · ${t.bildirim_sayisi} bildirim` : ''}
          </Text>
          {ACIK.includes(t.durum) ? (
            <View style={[st.satir, { marginTop: 12, gap: 8 }]}>
              <Buton kucuk style={{ flex: 1 }} tur={t.durum === 'BILDIRILDI' ? 'basari' : 'cizgi'}
                baslik={acikTalep === t.id ? 'Saatleri gizle' : 'Uygun saatler'} onPress={() => saatleriGoster(t)} />
              <Buton kucuk style={{ flex: 1 }} tur="tehlike" baslik="İptal" onPress={() => iptal(t)} />
            </View>
          ) : null}
          {acikTalep === t.id ? (
            <View style={{ marginTop: 12 }}>
              {slotlar === null ? <Yukleniyor /> : null}
              {slotlar && slotlar.length === 0 ? <Text style={st.soluk}>Şu an uygun boş saat yok.</Text> : null}
              {slotlar && slotlar.length > 0 ? <SlotListesi slotlar={slotlar} onSec={slotSec(t)} /> : null}
            </View>
          ) : null}
        </Kart>
      ))}
    </Ekran>
  );
}
