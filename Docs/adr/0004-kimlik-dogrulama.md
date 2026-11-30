# ADR-0004: Web için oturum, mobil/REST için token tabanlı kimlik doğrulama

- **Durum:** Kabul edildi

## Bağlam
Aynı sunucuyu hem tarayıcı (web arayüzü) hem Expo mobil uygulaması kullanıyor. Tarayıcıda çerez + CSRF korumalı oturum uygundur. Mobil uygulamada ise çerez yönetimi zahmetlidir ve CSRF gerekmez.

## Karar
- DRF'te kimlik doğrulama sırası `TokenAuthentication`, ardından `SessionAuthentication` olacak şekilde ayarlanır.
- Mobil uygulama `POST /api/auth/token/` ile token alır, `Authorization: Token …` başlığıyla istek yapar ve çerez göndermez.
- Token alma ve kayıt uçlarında kimlik doğrulama sınıfı boştur, istek hız sınırına (throttle) tabidir.
- Mobilde yönetim panelleri WebView içinde gösterilir. Bunun için şifre WebView'e verilmez. Bunun yerine **60 saniyelik, tek kullanımlık, imzalı bir web kodu** (`/api/auth/web-kodu/` → `/mobil-giris/`) kullanılır. Yönlendirme adresi yalnızca site içi olabilir (açık yönlendirme engeli).

## Sonuçlar
- ➕ Web ve mobil aynı yetki kurallarını ve aynı API'yi kullanır.
- ➕ Mobil isteklerde CSRF sorunu oluşmaz. Web formları CSRF korumalı kalır.
- ➖ Token'lar sunucuda saklanır. Çıkışta (`/api/auth/cikis/`) silinir.
