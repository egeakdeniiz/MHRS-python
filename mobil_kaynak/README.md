# MHRS Grup 3 – Mobil uygulama kaynak kodu

Bu klasör Expo (React Native) uygulamasının kaynak kodudur. `mobil_kur.bat` bu dosyaları Expo projesine
(`../mobil/`) kopyalar; `mobil_baslat.bat` her başlatmada güncel kodu yeniden kopyalar. Kodu burada düzenleyin.

- `App.js` – oturum, rol bazlı alt menü, ekran geçişleri
- `src/api.js` – REST API istemcisi (token, sunucu adresi, hata mesajları)
- `src/ekranlar/` – giriş, kayıt, randevu al/değiştir, randevularım, bekleme, bildirimler, profil,
  hekim takvimi, yönetim paneli, hastane randevuları, web paneli (WebView)
- `src/bilesenler.js`, `src/SlotListesi.js`, `src/tema.js`, `src/tarih.js` – ortak bileşenler

Ek paketler: `@react-native-async-storage/async-storage`, `react-native-webview` (Expo Go'da hazır bulunur).
