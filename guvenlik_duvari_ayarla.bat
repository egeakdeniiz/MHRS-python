@echo off
chcp 65001 >nul
net session >nul 2>&1
if %errorlevel% neq 0 (
  echo Yonetici izni isteniyor. Acilan pencerede EVET deyin.
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
echo Guvenlik duvari ayarlaniyor...
netsh advfirewall firewall delete rule name="MHRS Expo 8081" >nul 2>&1
netsh advfirewall firewall add rule name="MHRS Expo 8081" dir=in action=allow protocol=TCP localport=8081 profile=any
netsh advfirewall firewall delete rule name="MHRS Django 8000" >nul 2>&1
netsh advfirewall firewall add rule name="MHRS Django 8000" dir=in action=allow protocol=TCP localport=8000 profile=any
echo.
echo Tamam: Telefonun 8000 (site) ve 8081 (Expo) portlarina erismesine izin verildi.
echo Bu islem bir kez yapilir. Simdi mobil_baslat.bat dosyasini calistirin.
pause
