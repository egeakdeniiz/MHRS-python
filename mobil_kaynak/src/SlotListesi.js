// Boş randevu saatleri: önce gün seçilir, sonra hekim bazında saatler gösterilir.
import React, { useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Kart, st } from './bilesenler';
import { kisaTarih, saat } from './tarih';
import { renk } from './tema';

export default function SlotListesi({ slotlar, onSec }) {
  const gunler = useMemo(() => {
    const m = new Map();
    slotlar.forEach((s) => m.set(s.tarih, (m.get(s.tarih) || 0) + 1));
    return [...m.entries()].sort(([a], [b]) => (a < b ? -1 : 1));
  }, [slotlar]);
  const [gun, setGun] = useState(gunler[0] ? gunler[0][0] : null);
  useEffect(() => {
    if (!gunler.find(([g]) => g === gun)) setGun(gunler[0] ? gunler[0][0] : null);
  }, [gunler]);

  const gruplar = useMemo(() => {
    const m = new Map();
    slotlar.filter((s) => s.tarih === gun).forEach((s) => {
      const k = `${s.hekim_id}-${s.hastane_id}`;
      if (!m.has(k)) m.set(k, { hekim: s.hekim_adi, hastane: s.hastane_adi, klinik: s.klinik_adi, saatler: [] });
      m.get(k).saatler.push(s);
    });
    return [...m.values()];
  }, [slotlar, gun]);

  return (
    <View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginBottom: 12 }}>
        {gunler.map(([g, adet]) => (
          <Pressable key={g} onPress={() => setGun(g)} style={[y.gun, g === gun && y.gunAktif]}>
            <Text style={[y.gunYazi, g === gun && { color: renk.beyaz }]}>{kisaTarih(g)}</Text>
            <Text style={[y.gunAdet, g === gun && { color: '#d6ecf7' }]}>{adet} boş</Text>
          </Pressable>
        ))}
      </ScrollView>
      {gruplar.map((g) => (
        <Kart key={`${g.hekim}-${g.hastane}`}>
          <Text style={st.baslik}>{g.hekim}</Text>
          <Text style={[st.soluk, { marginBottom: 10 }]}>{g.hastane} · {g.klinik}</Text>
          <View style={y.saatler}>
            {g.saatler.map((s) => (
              <Pressable key={`${s.hekim_id}-${s.baslangic}`} onPress={() => onSec(s)}
                style={({ pressed }) => [y.saat, pressed && { backgroundColor: renk.ana }]}>
                {({ pressed }) => (
                  <Text style={[y.saatYazi, pressed && { color: renk.beyaz }]}>{saat(s.baslangic)}</Text>
                )}
              </Pressable>
            ))}
          </View>
        </Kart>
      ))}
    </View>
  );
}

const y = StyleSheet.create({
  gun: {
    paddingVertical: 10, paddingHorizontal: 14, borderRadius: 12, backgroundColor: renk.beyaz, marginRight: 8,
    borderWidth: 1, borderColor: renk.cizgi, alignItems: 'center',
  },
  gunAktif: { backgroundColor: renk.ana, borderColor: renk.ana },
  gunYazi: { fontWeight: '700', color: renk.metin },
  gunAdet: { fontSize: 12, color: renk.soluk, marginTop: 2 },
  saatler: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -4 },
  saat: {
    borderWidth: 1.5, borderColor: renk.ana, borderRadius: 10, paddingVertical: 8, width: '22%', margin: '1.5%',
    alignItems: 'center',
  },
  saatYazi: { color: renk.ana, fontWeight: '700' },
});
