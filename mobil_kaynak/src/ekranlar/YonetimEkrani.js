// Hastane yöneticisi ve sistem yöneticisi paneli: özet göstergeler (API) + yönetim sayfaları (web paneli).
import React, { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { api } from '../api';
import { BilgiSatiri, Ekran, HataKutusu, Kart, Sekmeler, Yukleniyor, st } from '../bilesenler';
import { bugunIso, gunEkle, noktaliTarih } from '../tarih';
import { golge, renk } from '../tema';

const HASTANE_MENU = [
  { baslik: 'Klinikler', aciklama: 'Hizmet verilen klinikler', yol: '/panel/hastane/klinikler/' },
  { baslik: 'Hekimler', aciklama: 'Hekim ekle, kliniğe ata', yol: '/panel/hastane/hekimler/' },
  { baslik: 'Çalışma planları', aciklama: 'Gün, saat, muayene süresi, kapasite', yol: '/panel/hastane/planlar/' },
  { baslik: 'İzinler', aciklama: 'Hekim izni ve etkilenen randevular', yol: '/panel/hastane/izinler/' },
  { baslik: 'Tatil / kapalı saat', aciklama: 'Hastane veya klinik kapanışları', yol: '/panel/hastane/kapali/' },
  { baslik: 'Raporlar', aciklama: 'Grafikler, CSV / Excel', yol: '/panel/hastane/raporlar/' },
];

const SISTEM_MENU = [
  { baslik: 'Sistem paneli', aciklama: 'İl, ilçe, hastane ve kullanıcılar', yol: '/panel/sistem/' },
  { baslik: 'Raporlar', aciklama: 'Tüm hastaneler, CSV / Excel', yol: '/panel/sistem/raporlar/' },
  { baslik: 'Merkezi kurallar', aciklama: 'Randevu penceresi, iptal süresi, limitler', yol: '/panel/sistem/kurallar/' },
  { baslik: 'Hastane yöneticisi oluştur', aciklama: 'Hastaneye yönetici ata', yol: '/panel/sistem/yonetici/' },
  { baslik: 'Denetim kayıtları', aciklama: 'Kim, ne zaman, ne yaptı', yol: '/panel/sistem/denetim/' },
  { baslik: 'Veri yönetimi', aciklama: 'Tüm kayıtlar (Django yönetim)', yol: '/admin/' },
];

function Gosterge({ etiket, deger, renkKodu }) {
  return (
    <View style={{ width: '48%', backgroundColor: renk.beyaz, borderRadius: 14, padding: 14, marginBottom: 12, ...golge }}>
      <Text style={{ fontSize: 24, fontWeight: '800', color: renkKodu || renk.ana }}>{deger}</Text>
      <Text style={st.soluk}>{etiket}</Text>
    </View>
  );
}

export default function YonetimEkrani({ nav }) {
  const sistem = nav.kullanici.rol === 'SISTEM_YONETICISI';
  const [gunSayisi, setGunSayisi] = useState(7);
  const [rapor, setRapor] = useState(null);
  const [hata, setHata] = useState('');
  const [yenileniyor, setYenileniyor] = useState(false);

  const yukle = useCallback(async () => {
    setHata('');
    const bit = bugunIso();
    try { setRapor(await api.rapor({ baslangic: gunEkle(bit, -(gunSayisi - 1)), bitis: bit })); } catch (e) {
      setHata(e.message); setRapor({});
    }
  }, [gunSayisi]);
  useEffect(() => { setRapor(null); yukle(); }, [yukle]);

  const o = (rapor && rapor.ozet) || null;
  const menu = sistem ? SISTEM_MENU : HASTANE_MENU;
  return (
    <Ekran baslik={sistem ? 'Sistem yönetimi' : 'Hastane yönetimi'}
      altBaslik={sistem ? 'Tüm hastaneler' : nav.kullanici.hastane_adi}
      yenile={async () => { setYenileniyor(true); await yukle(); setYenileniyor(false); }} yenileniyor={yenileniyor}>
      <Sekmeler deger={gunSayisi} onSec={setGunSayisi}
        secenekler={[{ deger: 1, etiket: 'Bugün' }, { deger: 7, etiket: '7 gün' }, { deger: 30, etiket: '30 gün' }]} />
      <HataKutusu mesaj={hata} />
      {rapor === null ? <Yukleniyor metin="Rapor hazırlanıyor…" /> : null}
      {o ? (
        <>
          <Text style={st.bolumBaslik}>
            {noktaliTarih(rapor.baslangic)} – {noktaliTarih(rapor.bitis)}
          </Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between' }}>
            <Gosterge etiket="Toplam randevu" deger={o.toplam} />
            <Gosterge etiket="Tamamlanan" deger={o.tamamlandi} renkKodu={renk.basari} />
            <Gosterge etiket="İptal oranı" deger={`%${o.iptal_orani}`} renkKodu={renk.uyari} />
            <Gosterge etiket="Gelmeme oranı" deger={`%${o.gelmeme_orani}`} renkKodu={renk.tehlike} />
            <Gosterge etiket="Kontenjan doluluğu" deger={`%${rapor.doluluk ? rapor.doluluk.oran : 0}`} />
            <Gosterge etiket="Bekleme talebi" deger={rapor.bekleme ? rapor.bekleme.toplam : 0} />
          </View>
          {(sistem ? rapor.hastane_yogunluk : rapor.klinik_yogunluk || []).length ? (
            <Kart>
              <Text style={st.baslik}>{sistem ? 'En yoğun hastaneler' : 'En yoğun klinikler'}</Text>
              {(sistem ? rapor.hastane_yogunluk : rapor.klinik_yogunluk).slice(0, 5).map((s) => (
                <BilgiSatiri key={s.ad} etiket={s.ad} deger={`${s.toplam} randevu`} />
              ))}
            </Kart>
          ) : null}
        </>
      ) : null}

      <Text style={st.bolumBaslik}>YÖNETİM</Text>
      {menu.map((m) => (
        <Kart key={m.yol} onPress={() => nav.ac('web', { yol: m.yol, baslik: m.baslik })}>
          <View style={[st.satir, { justifyContent: 'space-between' }]}>
            <View style={{ flex: 1 }}>
              <Text style={st.baslik}>{m.baslik}</Text>
              <Text style={st.soluk}>{m.aciklama}</Text>
            </View>
            <Text style={{ fontSize: 24, color: renk.soluk }}>›</Text>
          </View>
        </Kart>
      ))}
    </Ekran>
  );
}
