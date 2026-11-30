// Randevu arama ve alma (Senaryo 1). Boş saat yoksa bekleme listesine katılma (Senaryo 2).
// "degistir" verilirse aynı klinikte yeni saat seçilerek mevcut randevu değiştirilir.
// Saat seçilince sunucu o saati kısa süre (varsayılan 5 dk) bu kullanıcıya ayırır; süre içinde
// onaylanmazsa saat otomatik serbest kalır.
import React, { useEffect, useRef, useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { api } from '../api';
import { BilgiSatiri, BosDurum, Buton, Ekran, HataKutusu, Kart, SecimAlani, Yukleniyor, st } from '../bilesenler';
import { renk } from '../tema';
import SlotListesi from '../SlotListesi';
import { bugunIso, gunEkle, saat, uzunTarih } from '../tarih';

const sureMetni = (sn) => `${Math.floor(sn / 60)}:${String(sn % 60).padStart(2, '0')}`;

const ad = (dizi, adAlani = 'ad', alt) => dizi.map((x) => ({ id: x.id, ad: x[adAlani], alt: alt ? alt(x) : undefined }));

export default function RandevuAlEkrani({ nav, degistir, geri }) {
  const [iller, setIller] = useState([]);
  const [ilceler, setIlceler] = useState([]);
  const [hastaneler, setHastaneler] = useState([]);
  const [klinikler, setKlinikler] = useState([]);
  const [hekimler, setHekimler] = useState([]);
  const [s, setS] = useState({ il: null, ilce: null, hastane: null, klinik: degistir ? degistir.klinik : null,
    hekim: null });
  const [slotlar, setSlotlar] = useState(null);
  const [araniyor, setAraniyor] = useState(false);
  const [isleniyor, setIsleniyor] = useState(false);
  const [hata, setHata] = useState('');
  const [tutma, setTutma] = useState(null); // onay bekleyen geçici tutma
  const [kalan, setKalan] = useState(0);
  const tutmaRef = useRef(null);
  tutmaRef.current = tutma;

  // Ekrandan çıkılırsa onaylanmamış saat hemen serbest bırakılsın
  useEffect(() => () => {
    if (tutmaRef.current) api.tutmaBirak(tutmaRef.current.id).catch(() => {});
  }, []);

  // Geri sayım
  useEffect(() => {
    if (!tutma) return undefined;
    const yaz = () => {
      const sn = Math.max(0, Math.round((tutma.bitisMs - Date.now()) / 1000));
      setKalan(sn);
      if (sn <= 0) {
        setTutma(null);
        Alert.alert('Onay süresi doldu', 'Saat serbest bırakıldı. Lütfen saati yeniden seçin.');
        ara();
      }
    };
    yaz();
    const z = setInterval(yaz, 1000);
    return () => clearInterval(z);
  }, [tutma]);

  const yakala = (p) => p.catch((e) => setHata(e.message));

  useEffect(() => { yakala(api.iller().then(setIller)); }, []);
  useEffect(() => {
    setIlceler([]);
    if (s.il) yakala(api.ilceler(s.il).then(setIlceler));
  }, [s.il]);
  useEffect(() => {
    yakala(api.hastaneler({ il: s.il, ilce: s.ilce, klinik: s.klinik }).then(setHastaneler));
  }, [s.il, s.ilce, s.klinik]);
  useEffect(() => { yakala(api.klinikler(s.hastane).then(setKlinikler)); }, [s.hastane]);
  useEffect(() => {
    setHekimler([]);
    if (s.klinik) yakala(api.hekimler({ klinik: s.klinik, hastane: s.hastane }).then(setHekimler));
  }, [s.klinik, s.hastane]);

  const degis = (alan) => (deger) => {
    setSlotlar(null);
    setS((o) => {
      const y = { ...o, [alan]: deger };
      if (alan === 'il') Object.assign(y, { ilce: null, hastane: null, hekim: null });
      if (alan === 'ilce') Object.assign(y, { hastane: null, hekim: null });
      if (alan === 'hastane' || alan === 'klinik') y.hekim = null;
      return y;
    });
  };

  const ara = async () => {
    setHata('');
    if (!s.klinik) { setHata('Lütfen klinik seçiniz.'); return; }
    if (!s.il && !s.hastane && !s.hekim) { setHata('Lütfen en az il seçiniz.'); return; }
    setAraniyor(true);
    try {
      setSlotlar(await api.slotlar({ il: s.il, ilce: s.ilce, hastane: s.hastane, klinik: s.klinik, hekim: s.hekim }));
    } catch (e) { setHata(e.message); } finally { setAraniyor(false); }
  };

  const slotSec = async (slot) => {
    setIsleniyor(true);
    try {
      const yeni = await api.saatTut({
        hekim: slot.hekim_id, hastane: slot.hastane_id, klinik: slot.klinik_id, tarih: slot.tarih,
        baslangic: slot.baslangic, degistir: degistir ? degistir.id : null,
      });
      setTutma({ ...yeni, bitisMs: Date.now() + yeni.kalan_saniye * 1000 });
    } catch (e) {
      Alert.alert('Saat seçilemedi', e.message);
      ara();
    } finally { setIsleniyor(false); }
  };

  const vazgec = () => {
    if (tutma) api.tutmaBirak(tutma.id).catch(() => {});
    setTutma(null);
    ara();
  };

  const onayla = async () => {
    if (!tutma) return;
    setIsleniyor(true);
    try {
      const r = await api.tutmaOnayla(tutma.id);
      setTutma(null);
      Alert.alert(degistir ? 'Randevu değiştirildi' : 'Randevunuz alındı',
        `${uzunTarih(r.tarih)} ${saat(r.baslangic_saati)} — ${r.hekim_adi}`);
      setSlotlar(null);
      if (degistir) geri(); else nav.sekmeyeGit('randevular');
    } catch (e) {
      Alert.alert('Randevu alınamadı', e.message);
      setTutma(null);
      ara();
    } finally { setIsleniyor(false); }
  };

  if (tutma) {
    return (
      <Ekran baslik={degistir ? 'Değişikliği onayla' : 'Randevuyu onayla'} geri={vazgec}
        altBaslik="Seçtiğiniz saat sizin için ayrıldı">
        <Kart style={{ borderColor: renk.uyari, borderWidth: 1 }}>
          <Text style={{ color: renk.uyari, fontWeight: '700' }}>Kalan süre</Text>
          <Text style={{ fontSize: 34, fontWeight: '800', color: kalan <= 60 ? renk.tehlike : renk.metin }}>
            {sureMetni(kalan)}
          </Text>
          <Text style={st.soluk}>
            Bu sürede saat başkasına verilmez. Onaylamazsanız saat otomatik olarak serbest bırakılır.
          </Text>
        </Kart>
        <Kart>
          {degistir ? (
            <BilgiSatiri etiket="Eski randevu" deger={`${uzunTarih(degistir.tarih)} ${saat(degistir.baslangic_saati)}`} />
          ) : null}
          <BilgiSatiri etiket="Tarih" deger={uzunTarih(tutma.tarih)} />
          <BilgiSatiri etiket="Saat" deger={saat(tutma.baslangic_saati)} />
          <BilgiSatiri etiket="Hastane" deger={tutma.hastane_adi} />
          <BilgiSatiri etiket="Klinik" deger={tutma.klinik_adi} />
          <BilgiSatiri etiket="Hekim" deger={tutma.hekim_adi} />
          <View style={{ height: 12 }} />
          <Buton baslik={degistir ? 'Değişikliği onayla' : 'Randevuyu onayla'} tur="basari" onPress={onayla}
            yukleniyor={isleniyor} />
          <View style={{ height: 8 }} />
          <Buton baslik="Vazgeç" tur="cizgi" onPress={vazgec} devreDisi={isleniyor} />
        </Kart>
      </Ekran>
    );
  }

  const beklemeyeKatil = async () => {
    setIsleniyor(true);
    try {
      const bugun = bugunIso();
      await api.beklemeTalebiAc({ klinik: s.klinik, il: s.il, ilce: s.ilce, hastane: s.hastane, hekim: s.hekim,
        baslangic_tarihi: bugun, bitis_tarihi: gunEkle(bugun, 29) });
      Alert.alert('Bekleme listesine eklendiniz',
        'Uygun bir saat açıldığında bildirim alacaksınız. Bildirimden sonra randevuyu siz onaylarsınız.');
      nav.sekmeyeGit('bekleme');
    } catch (e) { Alert.alert('Talep açılamadı', e.message); } finally { setIsleniyor(false); }
  };

  return (
    <Ekran baslik={degistir ? 'Randevu değiştir' : 'Randevu al'} geri={geri}
      altBaslik={degistir ? `${degistir.klinik_adi} · mevcut: ${uzunTarih(degistir.tarih)}` : 'İl, hastane ve klinik seçin'}>
      <Kart>
        <HataKutusu mesaj={hata} />
        <SecimAlani etiket="İl" bosMetin="İl seçiniz" secenekler={ad(iller)} deger={s.il} onSec={degis('il')} />
        <SecimAlani etiket="İlçe" bosMetin="Tüm ilçeler" secenekler={ad(ilceler)} deger={s.ilce}
          onSec={degis('ilce')} devreDisi={!s.il} />
        <SecimAlani etiket="Klinik" bosMetin="Klinik seçiniz" secenekler={ad(klinikler)} deger={s.klinik}
          onSec={degis('klinik')} devreDisi={!!degistir} />
        <SecimAlani etiket="Hastane" bosMetin="Hastane seçiniz (tümü)" deger={s.hastane} onSec={degis('hastane')}
          secenekler={ad(hastaneler, 'ad', (h) => h.ilce_adi)} />
        <SecimAlani etiket="Hekim" bosMetin="Hekim seçiniz (tümü)" deger={s.hekim} onSec={degis('hekim')}
          secenekler={ad(hekimler, 'ad_soyad')} devreDisi={!s.klinik} />
        <Buton baslik="Uygun saatleri ara" onPress={ara} yukleniyor={araniyor} />
      </Kart>

      {isleniyor ? <Yukleniyor metin="İşleniyor…" /> : null}
      {slotlar && slotlar.length > 0 ? (
        <>
          <Text style={st.bolumBaslik}>{slotlar.length} UYGUN SAAT BULUNDU</Text>
          <SlotListesi slotlar={slotlar} onSec={slotSec} />
        </>
      ) : null}
      {slotlar && slotlar.length === 0 ? (
        <BosDurum baslik="Uygun saat bulunamadı"
          metin="Seçtiğiniz kriterlerde önümüzdeki günlerde boş randevu yok.">
          {!degistir ? (
            <Buton baslik="Bekleme listesine katıl" onPress={beklemeyeKatil} yukleniyor={isleniyor} />
          ) : null}
        </BosDurum>
      ) : null}
    </Ekran>
  );
}
