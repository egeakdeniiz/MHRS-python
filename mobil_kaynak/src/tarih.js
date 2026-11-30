// Tarih yardımcıları. API 'YYYY-MM-DD' kullanır; saat dilimi kaymasını önlemek için yerel tarihle çalışılır.
const AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim',
  'Kasım', 'Aralık'];
const GUNLER = ['Pazar', 'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi'];

const iki = (n) => String(n).padStart(2, '0');

export function isoYap(d) {
  return `${d.getFullYear()}-${iki(d.getMonth() + 1)}-${iki(d.getDate())}`;
}

export function isoCoz(iso) {
  const [y, m, g] = String(iso).slice(0, 10).split('-').map(Number);
  return new Date(y, m - 1, g);
}

export const bugunIso = () => isoYap(new Date());

export function gunEkle(iso, gun) {
  const d = isoCoz(iso);
  d.setDate(d.getDate() + gun);
  return isoYap(d);
}

export function uzunTarih(iso) {
  const d = isoCoz(iso);
  return `${d.getDate()} ${AYLAR[d.getMonth()]} ${d.getFullYear()} ${GUNLER[d.getDay()]}`;
}

export function kisaTarih(iso) {
  const d = isoCoz(iso);
  return `${d.getDate()} ${AYLAR[d.getMonth()].slice(0, 3)} ${GUNLER[d.getDay()].slice(0, 3)}`;
}

export function noktaliTarih(iso) {
  const d = isoCoz(iso);
  return `${iki(d.getDate())}.${iki(d.getMonth() + 1)}.${d.getFullYear()}`;
}

export const saat = (s) => (s ? String(s).slice(0, 5) : '');

export function zamanOnce(isoZaman) {
  const fark = (Date.now() - new Date(isoZaman).getTime()) / 1000;
  if (fark < 60) return 'az önce';
  if (fark < 3600) return `${Math.floor(fark / 60)} dk önce`;
  if (fark < 86400) return `${Math.floor(fark / 3600)} sa önce`;
  const d = new Date(isoZaman);
  return `${iki(d.getDate())}.${iki(d.getMonth() + 1)}.${d.getFullYear()}`;
}
