@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist mobil\package.json (
  xcopy /E /Y /I "mobil_kaynak\src" "mobil\src" >nul
  copy /Y "mobil_kaynak\App.js" "mobil\App.js" >nul
) else (
  echo Once mobil_kur.bat dosyasini calistirin.
  pause
  exit /b 1
)
set IP=
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -match 'Wi-Fi|WLAN|Kablosuz' -and $_.IPAddress -notlike '169.*' } | Select-Object -First 1).IPAddress"`) do set IP=%%i
if defined IP set REACT_NATIVE_PACKAGER_HOSTNAME=%IP%
echo ============================================================
echo  Bilgisayarin Wi-Fi adresi: %IP%
echo  Uygulamadaki sunucu adresi: http://%IP%:8000
echo  QR kodu iPhone kamerasiyla okutun. baslat.bat de acik olmali.
echo  Acilmazsa mobil_baslat_tunel.bat dosyasini deneyin.
echo ============================================================
cd mobil
call npx expo start
pause
