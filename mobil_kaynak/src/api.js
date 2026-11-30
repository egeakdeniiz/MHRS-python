// Django REST API istemcisi: sunucu adresi + token saklama, hata mesajlarını Türkçe sadeleştirme.
import AsyncStorage from '@react-native-async-storage/async-storage';

const ANAHTAR = { sunucu: 'mhrs.sunucu', token: 'mhrs.token', kullanici: 'mhrs.kullanici' };
const ZAMAN_ASIMI_MS = 20000;

let sunucu = '';
let token = null;
let oturumDustuDinleyici = null;

export class ApiHatasi extends Error {
  constructor(mesaj, durum) {
    super(mesaj);
    this.durum = durum;
  }
}

export function adresDuzenle(adres) {
  let a = (adres || '').trim().replace(/\/+$/, '');
  if (a && !/^https?:\/\//i.test(a)) a = 'http://' + a;
  return a;
}

export async function ayarlariYukle() {
  const [s, t, k] = await Promise.all([
    AsyncStorage.getItem(ANAHTAR.sunucu),
    AsyncStorage.getItem(ANAHTAR.token),
    AsyncStorage.getItem(ANAHTAR.kullanici),
  ]);
  sunucu = s || '';
  token = t || null;
  let kullanici = null;
  try { kullanici = k ? JSON.parse(k) : null; } catch (e) { kullanici = null; }
  return { sunucu, token, kullanici };
}

export function sunucuAdresi() { return sunucu; }

export async function sunucuAyarla(adres) {
  sunucu = adresDuzenle(adres);
  await AsyncStorage.setItem(ANAHTAR.sunucu, sunucu);
}

export async function oturumKaydet(yeniToken, kullanici) {
  token = yeniToken;
  await AsyncStorage.multiSet([[ANAHTAR.token, yeniToken], [ANAHTAR.kullanici, JSON.stringify(kullanici)]]);
}

export async function kullaniciKaydet(kullanici) {
  await AsyncStorage.setItem(ANAHTAR.kullanici, JSON.stringify(kullanici));
}

export async function oturumTemizle() {
  token = null;
  await AsyncStorage.multiRemove([ANAHTAR.token, ANAHTAR.kullanici]);
}

export function oturumDustugundeCagir(fn) { oturumDustuDinleyici = fn; }

function hataMesaji(veri, durum) {
  if (veri && typeof veri === 'object') {
    if (typeof veri.hata === 'string') return veri.hata;
    if (typeof veri.detail === 'string') return veri.detail;
    if (Array.isArray(veri.non_field_errors)) return veri.non_field_errors[0];
    const alan = Object.keys(veri)[0];
    if (alan) {
      const m = Array.isArray(veri[alan]) ? veri[alan][0] : veri[alan];
      if (typeof m === 'string') return m;
    }
  }
  if (durum === 401 || durum === 403) return 'Bu işlem için yetkiniz yok veya oturumunuz sona erdi.';
  if (durum === 404) return 'Kayıt bulunamadı.';
  if (durum === 429) return 'Çok fazla istek gönderildi. Lütfen biraz bekleyin.';
  if (durum >= 500) return 'Sunucuda bir hata oluştu.';
  return 'Beklenmeyen bir yanıt alındı. Sunucu adresini kontrol edin.';
}

export async function istek(yol, { method = 'GET', govde, parametreler, kimlikli = true } = {}) {
  if (!sunucu) throw new ApiHatasi('Sunucu adresi ayarlanmamış.');
  let url = `${sunucu}/api/${yol}`;
  if (parametreler) {
    const qs = Object.entries(parametreler)
      .filter(([, v]) => v !== null && v !== undefined && v !== '')
      .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
      .join('&');
    if (qs) url += (url.includes('?') ? '&' : '?') + qs;
  }
  const basliklar = { Accept: 'application/json' };
  if (govde !== undefined) basliklar['Content-Type'] = 'application/json';
  if (kimlikli && token) basliklar.Authorization = `Token ${token}`;

  const kontrol = new AbortController();
  const zamanlayici = setTimeout(() => kontrol.abort(), ZAMAN_ASIMI_MS);
  let yanit;
  try {
    yanit = await fetch(url, {
      method, headers: basliklar, signal: kontrol.signal,
      // Web paneli (WebView) çerezleri API isteklerine karışmasın; kimlik yalnızca token ile gönderilir
      credentials: 'omit',
      body: govde !== undefined ? JSON.stringify(govde) : undefined,
    });
  } catch (e) {
    throw new ApiHatasi('Sunucuya ulaşılamadı. Bilgisayarda sunucunun 0.0.0.0:8000 ile çalıştığını, '
      + 'adresin doğru olduğunu ve telefonla aynı Wi-Fi ağında olduğunuzu kontrol edin.');
  } finally {
    clearTimeout(zamanlayici);
  }
  if (yanit.status === 204) return null;
  let veri = null;
  try { veri = await yanit.json(); } catch (e) { veri = null; }
  if (!yanit.ok) {
    if (yanit.status === 401 && kimlikli && token && oturumDustuDinleyici) oturumDustuDinleyici();
    throw new ApiHatasi(hataMesaji(veri, yanit.status), yanit.status);
  }
  return veri;
}

const post = (yol, govde = {}) => istek(yol, { method: 'POST', govde });

export const api = {
  // Kimlik
  giris: (kullaniciAdi, sifre) => istek('auth/token/', {
    method: 'POST', govde: { username: kullaniciAdi.trim(), password: sifre }, kimlikli: false,
  }),
  kayit: (bilgi) => istek('auth/kayit/', { method: 'POST', govde: bilgi, kimlikli: false }),
  cikis: () => post('auth/cikis/'),
  ben: () => istek('auth/ben/'),
  benGuncelle: (bilgi) => istek('auth/ben/', { method: 'PATCH', govde: bilgi }),
  webKodu: () => post('auth/web-kodu/'),

  // Merkezi yapı
  iller: () => istek('iller/', { kimlikli: false }),
  ilceler: (il) => istek('ilceler/', { parametreler: { il }, kimlikli: false }),
  hastaneler: (p) => istek('hastaneler/', { parametreler: p, kimlikli: false }),
  klinikler: (hastane) => istek('klinikler/', { parametreler: { hastane }, kimlikli: false }),
  hekimler: (p) => istek('hekimler/', { parametreler: p, kimlikli: false }),
  slotlar: (p) => istek('slotlar/', { parametreler: p }),

  // Vatandaş
  randevular: (tur) => istek('randevular/', { parametreler: { tur } }),
  randevuAl: (bilgi) => post('randevular/', bilgi),
  // İki adımlı alma: saat önce kısa süreliğine tutulur, süre içinde onaylanırsa randevu oluşur
  saatTut: (bilgi) => post('gecici-tutmalar/', bilgi),
  tutmaOnayla: (id) => post(`gecici-tutmalar/${id}/onayla/`),
  tutmaBirak: (id) => istek(`gecici-tutmalar/${id}/`, { method: 'DELETE' }),
  randevuIptal: (id, neden = '') => post(`randevular/${id}/iptal/`, { neden }),
  randevuDegistir: (id, bilgi) => post(`randevular/${id}/degistir/`, bilgi),
  beklemeTalepleri: () => istek('bekleme-talepleri/'),
  beklemeTalebiAc: (bilgi) => post('bekleme-talepleri/', bilgi),
  beklemeTalebiIptal: (id) => post(`bekleme-talepleri/${id}/iptal/`),
  beklemeUygunSlotlar: (id) => istek(`bekleme-talepleri/${id}/uygun_slotlar/`),
  bildirimler: (okunmamis) => istek('bildirimler/', { parametreler: { okunmamis: okunmamis ? 1 : null } }),
  bildirimOkundu: (id) => post(`bildirimler/${id}/okundu/`),
  tumBildirimlerOkundu: () => post('bildirimler/tumunu_okundu/'),

  // Hekim
  hekimRandevulari: (baslangic, bitis) => istek('hekim/randevular/', { parametreler: { baslangic, bitis } }),
  muayeneDurumu: (id, durum) => post(`hekim/randevular/${id}/durum/`, { durum }),

  // Yönetim
  hastaneRandevulari: (p) => istek('yonetim/randevular/', { parametreler: p }),
  hastaneRandevuIptal: (id, neden) => post(`yonetim/randevular/${id}/iptal/`, { neden }),
  rapor: (p) => istek('yonetim/rapor/', { parametreler: p }),
};
