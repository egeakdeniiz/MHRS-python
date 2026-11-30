// Web sitesiyle aynı renk kimliği (static/css/site.css: --mhrs #0b5f8a).
import { Platform, StatusBar } from 'react-native';

export const renk = {
  ana: '#0b5f8a',
  anaKoyu: '#094c6e',
  anaAcik: '#e8f3f9',
  vurgu: '#1b8bbf',
  zemin: '#f3f6f9',
  kart: '#ffffff',
  metin: '#1d2a35',
  soluk: '#6b7a87',
  cizgi: '#dde4ea',
  basari: '#198754',
  uyari: '#b7791f',
  tehlike: '#c0392b',
  beyaz: '#ffffff',
};

export const durumRenk = {
  OLUSTURULDU: { zemin: '#fff3cd', metin: '#7a5b00' },
  ONAYLANDI: { zemin: '#d1e7dd', metin: '#0f5132' },
  TAMAMLANDI: { zemin: '#cfe2ff', metin: '#084298' },
  IPTAL: { zemin: '#e2e3e5', metin: '#41464b' },
  GELMEDI: { zemin: '#f8d7da', metin: '#842029' },
  AKTIF: { zemin: '#cfe2ff', metin: '#084298' },
  BILDIRILDI: { zemin: '#fff3cd', metin: '#7a5b00' },
  KARSILANDI: { zemin: '#d1e7dd', metin: '#0f5132' },
  SURESI_DOLDU: { zemin: '#e2e3e5', metin: '#41464b' },
};

export const ustBosluk = Platform.OS === 'android' ? (StatusBar.currentHeight || 24) : 50;

export const golge = Platform.select({
  ios: { shadowColor: '#000', shadowOpacity: 0.07, shadowRadius: 8, shadowOffset: { width: 0, height: 2 } },
  android: { elevation: 2 },
  default: {},
});
