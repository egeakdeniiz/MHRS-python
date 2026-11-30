@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist mobil\package.json (
  echo Once mobil_kur.bat dosyasini calistirin.
  pause
  exit /b 1
)
xcopy /E /Y /I "mobil_kaynak\src" "mobil\src" >nul
copy /Y "mobil_kaynak\App.js" "mobil\App.js" >nul
echo Tunel modu: "Tunnel ready" yazinca QR kodu okutun. Adres her baslatmada degisir;
echo Expo Go icindeki eski kayit yerine her seferinde yeni QR kodu okutun.
cd mobil
call npx expo start --tunnel
pause
