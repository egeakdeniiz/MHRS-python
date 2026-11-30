@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Ilk calistirmada (ya da veritabani yoksa) kurulumu otomatik yapar.
if not exist db.sqlite3 (
  echo Ilk kurulum yapiliyor...
  call kurulum.bat otomatik
  if errorlevel 1 exit /b 1
)
if not exist db.sqlite3 (
  echo Kurulum tamamlanamadi.
  pause
  exit /b 1
)
rem --- Python secimi: once sanal ortam, olmazsa sistem Python'u ---
set "PY="
where py >nul 2>&1 && py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
  where python >nul 2>&1 && python --version >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo HATA: Python bulunamadi. https://www.python.org adresinden Python 3.10 veya ustunu kurun
  echo ve kurulumda "Add python.exe to PATH" kutusunu isaretleyin.
  pause
  exit /b 1
)

set "VPY=%PY%"
if exist .venv\Scripts\python.exe set "VPY=.venv\Scripts\python.exe"
%VPY% -c "import django" >nul 2>&1
if errorlevel 1 (
  echo Paketler eksik, kurulum yeniden yapiliyor...
  call kurulum.bat otomatik
  if errorlevel 1 exit /b 1
  set "VPY=%PY%"
  if exist .venv\Scripts\python.exe set "VPY=.venv\Scripts\python.exe"
)
rem Kod guncellendiyse (yeni tablo/alan) mevcut veritabanini da guncelle; veriler korunur
echo Veritabani kontrol ediliyor...
%VPY% manage.py makemigrations accounts merkez randevu --noinput >nul
%VPY% manage.py migrate --noinput >nul || (echo HATA: veritabani guncellenemedi. & pause & exit /b 1)
echo Site baslatiliyor... Kapatmak icin bu pencereyi kapatin.
echo.
echo Bilgisayarda: http://127.0.0.1:8000
echo Telefondaki uygulamada sunucu adresi olarak su IPv4 adreslerinden birini :8000 ile yazin:
ipconfig | findstr /i "IPv4"
echo   ornek: http://192.168.1.35:8000
echo.
echo Giris: admin / Admin123!   yonetici1 / Yonetici123!   hekim3 / Hekim123!   25881399814 / Vatandas123!
echo.
start "" http://127.0.0.1:8000
rem Site acikken bilgisayar uyumasin; pencere kapaninca normale doner (kalici ayar degismez).
rem PowerShell yoksa ya da engelliyse site her zamanki gibi baslar.
where powershell >nul 2>&1 || goto NORMAL_BASLAT
if not exist uyku_engelle.ps1 goto NORMAL_BASLAT
powershell -NoProfile -ExecutionPolicy Bypass -File uyku_engelle.ps1 --kontrol >nul 2>&1 || goto NORMAL_BASLAT
powershell -NoProfile -ExecutionPolicy Bypass -File uyku_engelle.ps1 %VPY% manage.py runserver 0.0.0.0:8000
goto BITTI
:NORMAL_BASLAT
%VPY% manage.py runserver 0.0.0.0:8000
:BITTI
pause
