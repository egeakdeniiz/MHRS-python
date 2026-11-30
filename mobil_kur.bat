@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo  MHRS mobil uygulama kurulumu (tek seferlik)
echo ============================================
where node >nul 2>&1
if errorlevel 1 (
  echo HATA: Node.js bulunamadi. https://nodejs.org adresinden LTS surumunu kurun.
  pause
  exit /b 1
)
if exist mobil\package.json (
  echo Mevcut Expo projesinin paketleri yukleniyor...
  cd mobil
  call npm install
) else (
  echo Expo projesi olusturuluyor, birkac dakika surebilir...
  call npx --yes create-expo-app@latest mobil --template blank
  if not exist mobil\package.json (
    echo HATA: Expo projesi olusturulamadi.
    pause
    exit /b 1
  )
  cd mobil
  call npx expo install @react-native-async-storage/async-storage react-native-webview
)
echo Uygulama kodlari kopyalaniyor...
xcopy /E /Y /I "..\mobil_kaynak\src" "src" >nul
copy /Y "..\mobil_kaynak\App.js" "App.js" >nul
echo.
echo Kurulum tamam. Once baslat.bat, sonra mobil_baslat.bat dosyasini calistirin.
echo Telefon baglanamazsa guvenlik_duvari_ayarla.bat dosyasini bir kez calistirin.
pause
