// Ortak arayüz bileşenleri.
import React, { useMemo, useState } from 'react';
import {
  ActivityIndicator, FlatList, Modal, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View,
} from 'react-native';
import { durumRenk, golge, renk, ustBosluk } from './tema';

export function UstBar({ baslik, altBaslik, geri, sag }) {
  return (
    <View style={st.ustBar}>
      {geri ? (
        <Pressable onPress={geri} hitSlop={12} style={st.geriDugme}>
          <Text style={st.geriYazi}>‹</Text>
        </Pressable>
      ) : null}
      <View style={{ flex: 1 }}>
        <Text style={st.ustBaslik} numberOfLines={1}>{baslik}</Text>
        {altBaslik ? <Text style={st.ustAlt} numberOfLines={1}>{altBaslik}</Text> : null}
      </View>
      {sag}
    </View>
  );
}

export function Ekran({ baslik, altBaslik, geri, sag, children, yenile, yenileniyor, kaydir = true }) {
  return (
    <View style={st.ekran}>
      <UstBar baslik={baslik} altBaslik={altBaslik} geri={geri} sag={sag} />
      {kaydir ? (
        <ScrollView
          contentContainerStyle={st.icerik}
          keyboardShouldPersistTaps="handled"
          refreshControl={yenile ? (
            <RefreshControl refreshing={!!yenileniyor} onRefresh={yenile} colors={[renk.ana]} />
          ) : undefined}
        >
          {children}
        </ScrollView>
      ) : <View style={{ flex: 1 }}>{children}</View>}
    </View>
  );
}

export function Kart({ children, style, onPress }) {
  if (onPress) {
    return (
      <Pressable onPress={onPress} style={({ pressed }) => [st.kart, pressed && { opacity: 0.85 }, style]}>
        {children}
      </Pressable>
    );
  }
  return <View style={[st.kart, style]}>{children}</View>;
}

export function Buton({ baslik, onPress, tur = 'ana', yukleniyor, devreDisi, kucuk, style }) {
  const t = {
    ana: { zemin: renk.ana, metin: renk.beyaz, cizgi: renk.ana },
    cizgi: { zemin: 'transparent', metin: renk.ana, cizgi: renk.ana },
    tehlike: { zemin: 'transparent', metin: renk.tehlike, cizgi: renk.tehlike },
    basari: { zemin: renk.basari, metin: renk.beyaz, cizgi: renk.basari },
    sade: { zemin: renk.anaAcik, metin: renk.ana, cizgi: renk.anaAcik },
  }[tur];
  const kapali = devreDisi || yukleniyor;
  return (
    <Pressable
      onPress={onPress}
      disabled={kapali}
      style={({ pressed }) => [
        st.buton, kucuk && st.butonKucuk,
        { backgroundColor: t.zemin, borderColor: t.cizgi, opacity: kapali ? 0.55 : pressed ? 0.8 : 1 },
        style,
      ]}
    >
      {yukleniyor ? <ActivityIndicator color={t.metin} /> : (
        <Text style={[st.butonYazi, kucuk && { fontSize: 13 }, { color: t.metin }]}>{baslik}</Text>
      )}
    </Pressable>
  );
}

export function Alan({ etiket, ipucu, style, ...props }) {
  return (
    <View style={{ marginBottom: 12 }}>
      {etiket ? <Text style={st.etiket}>{etiket}</Text> : null}
      <TextInput placeholderTextColor={renk.soluk} style={[st.girdi, style]} {...props} />
      {ipucu ? <Text style={st.ipucu}>{ipucu}</Text> : null}
    </View>
  );
}

export function Rozet({ durum, metin }) {
  const r = durumRenk[durum] || { zemin: renk.anaAcik, metin: renk.ana };
  return (
    <View style={[st.rozet, { backgroundColor: r.zemin }]}>
      <Text style={[st.rozetYazi, { color: r.metin }]}>{metin || durum}</Text>
    </View>
  );
}

export function Yukleniyor({ metin = 'Yükleniyor…' }) {
  return (
    <View style={st.ortala}>
      <ActivityIndicator size="large" color={renk.ana} />
      <Text style={[st.soluk, { marginTop: 10 }]}>{metin}</Text>
    </View>
  );
}

export function BosDurum({ baslik, metin, children }) {
  return (
    <View style={[st.ortala, { paddingVertical: 36 }]}>
      <Text style={st.bosBaslik}>{baslik}</Text>
      {metin ? <Text style={[st.soluk, { textAlign: 'center', marginTop: 6 }]}>{metin}</Text> : null}
      {children ? <View style={{ marginTop: 14, alignSelf: 'stretch' }}>{children}</View> : null}
    </View>
  );
}

export function HataKutusu({ mesaj }) {
  if (!mesaj) return null;
  return (
    <View style={st.hata}>
      <Text style={{ color: renk.tehlike }}>{mesaj}</Text>
    </View>
  );
}

export function BilgiSatiri({ etiket, deger }) {
  return (
    <View style={st.bilgiSatiri}>
      <Text style={st.soluk}>{etiket}</Text>
      <Text style={st.bilgiDeger}>{deger}</Text>
    </View>
  );
}

export function Sekmeler({ secenekler, deger, onSec }) {
  return (
    <View style={st.sekmeKutu}>
      {secenekler.map((s) => (
        <Pressable key={s.deger} onPress={() => onSec(s.deger)}
          style={[st.sekme, deger === s.deger && st.sekmeAktif]}>
          <Text style={[st.sekmeYazi, deger === s.deger && { color: renk.beyaz }]}>{s.etiket}</Text>
        </Pressable>
      ))}
    </View>
  );
}

// Arama kutulu açılır liste (web'deki <select> karşılığı)
export function SecimAlani({ etiket, bosMetin, secenekler, deger, onSec, devreDisi, temizlenebilir = true }) {
  const [acik, setAcik] = useState(false);
  const [ara, setAra] = useState('');
  const secili = secenekler.find((s) => s.id === deger);
  const liste = useMemo(() => {
    const a = ara.trim().toLocaleLowerCase('tr');
    return a ? secenekler.filter((s) => s.ad.toLocaleLowerCase('tr').includes(a)) : secenekler;
  }, [ara, secenekler]);
  const sec = (id) => { setAcik(false); setAra(''); onSec(id); };
  return (
    <View style={{ marginBottom: 12 }}>
      {etiket ? <Text style={st.etiket}>{etiket}</Text> : null}
      <Pressable disabled={devreDisi} onPress={() => setAcik(true)}
        style={[st.girdi, st.secimKutu, devreDisi && { opacity: 0.5 }]}>
        <Text style={{ flex: 1, color: secili ? renk.metin : renk.soluk }} numberOfLines={1}>
          {secili ? secili.ad : bosMetin}
        </Text>
        <Text style={{ color: renk.soluk }}>▾</Text>
      </Pressable>
      <Modal visible={acik} animationType="slide" onRequestClose={() => setAcik(false)}>
        <View style={st.ekran}>
          <UstBar baslik={etiket || bosMetin} geri={() => setAcik(false)} />
          <View style={{ padding: 12 }}>
            <TextInput placeholder="Ara…" value={ara} onChangeText={setAra} style={st.girdi}
              placeholderTextColor={renk.soluk} autoCorrect={false} />
          </View>
          <FlatList
            data={temizlenebilir ? [{ id: null, ad: bosMetin }, ...liste] : liste}
            keyExtractor={(s) => String(s.id)}
            keyboardShouldPersistTaps="handled"
            renderItem={({ item }) => (
              <Pressable onPress={() => sec(item.id)} style={st.secimSatir}>
                <Text style={[{ flex: 1, fontSize: 15, color: renk.metin }, item.id === null && { color: renk.soluk },
                  item.id === deger && { color: renk.ana, fontWeight: '700' }]}>{item.ad}</Text>
                {item.alt ? <Text style={st.soluk}>{item.alt}</Text> : null}
              </Pressable>
            )}
          />
        </View>
      </Modal>
    </View>
  );
}

export const st = StyleSheet.create({
  ekran: { flex: 1, backgroundColor: renk.zemin },
  icerik: { padding: 14, paddingBottom: 40 },
  ustBar: {
    backgroundColor: renk.ana, paddingTop: ustBosluk + 10, paddingBottom: 14, paddingHorizontal: 16,
    flexDirection: 'row', alignItems: 'center',
  },
  ustBaslik: { color: renk.beyaz, fontSize: 19, fontWeight: '700' },
  ustAlt: { color: '#cfe6f3', fontSize: 13, marginTop: 2 },
  geriDugme: { marginRight: 12, paddingRight: 4 },
  geriYazi: { color: renk.beyaz, fontSize: 34, lineHeight: 34, marginTop: -4 },
  kart: { backgroundColor: renk.kart, borderRadius: 14, padding: 14, marginBottom: 12, ...golge },
  buton: {
    borderRadius: 12, paddingVertical: 13, paddingHorizontal: 16, alignItems: 'center', justifyContent: 'center',
    borderWidth: 1.5,
  },
  butonKucuk: { paddingVertical: 8, paddingHorizontal: 12, borderRadius: 10 },
  butonYazi: { fontSize: 15, fontWeight: '700' },
  etiket: { fontSize: 13, fontWeight: '600', color: renk.soluk, marginBottom: 6 },
  ipucu: { fontSize: 12, color: renk.soluk, marginTop: 4 },
  girdi: {
    backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi, borderRadius: 12, paddingHorizontal: 14,
    paddingVertical: 12, fontSize: 15, color: renk.metin,
  },
  secimKutu: { flexDirection: 'row', alignItems: 'center' },
  secimSatir: {
    paddingHorizontal: 18, paddingVertical: 15, borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: renk.cizgi, backgroundColor: renk.beyaz, flexDirection: 'row', alignItems: 'center',
  },
  rozet: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 20, alignSelf: 'flex-start' },
  rozetYazi: { fontSize: 12, fontWeight: '700' },
  ortala: { alignItems: 'center', justifyContent: 'center', padding: 24 },
  soluk: { color: renk.soluk, fontSize: 13 },
  bosBaslik: { fontSize: 17, fontWeight: '700', color: renk.metin, textAlign: 'center' },
  hata: { backgroundColor: '#fdecea', borderRadius: 10, padding: 12, marginBottom: 12 },
  bilgiSatiri: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 6 },
  bilgiDeger: { color: renk.metin, fontWeight: '600', flexShrink: 1, textAlign: 'right', marginLeft: 12 },
  sekmeKutu: { flexDirection: 'row', backgroundColor: renk.anaAcik, borderRadius: 12, padding: 4, marginBottom: 12 },
  sekme: { flex: 1, paddingVertical: 9, borderRadius: 9, alignItems: 'center' },
  sekmeAktif: { backgroundColor: renk.ana },
  sekmeYazi: { fontWeight: '700', color: renk.ana },
  baslik: { fontSize: 16, fontWeight: '700', color: renk.metin, marginBottom: 4 },
  metin: { fontSize: 14, color: renk.metin },
  satir: { flexDirection: 'row', alignItems: 'center' },
  bolumBaslik: { fontSize: 13, fontWeight: '700', color: renk.soluk, marginTop: 8, marginBottom: 8, letterSpacing: 0.5 },
});
