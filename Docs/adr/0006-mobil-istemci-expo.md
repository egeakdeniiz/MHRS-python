# ADR-0006: Mobil uygulamanın Expo (React Native) ile yazılması

- **Durum:** Kabul edildi

## Bağlam
Sistemin web sitesine ek olarak telefonda uygulama gibi kullanılabilmesi isteniyor. Ekipte yerel (Swift/Kotlin) geliştirme deneyimi yok ve süre kısa.

## Karar
- Mobil istemci **Expo** ile JavaScript/React Native olarak yazılır (`mobil_kaynak/`). Expo Go ile kurulum gerektirmeden telefonda çalışır.
- Vatandaş ekranları (randevu alma, randevularım, bekleme listesi, bildirimler, profil) ve hekim takvimi yerel ekranlardır. Mevcut REST API'yi kullanırlar.
- Yönetim panelleri, yeniden yazılmak yerine WebView içinde güvenli web koduyla açılır (bkz. ADR-0004).

## Sonuçlar
- ➕ Tek kod tabanıyla iOS ve Android desteklenir. Sunucuda ayrı mobil kural yazılmaz.
- ➖ Telefon ile bilgisayar aynı ağda olmalıdır (veya tünel modu kullanılır). Güvenlik duvarında 8000 ve 8081 portlarına özel ağda izin gerekir.
