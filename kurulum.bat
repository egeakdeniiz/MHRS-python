@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo  MHRS Grup 3 - ilk kurulum (bir kez yapilir)
echo ============================================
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

rem Yarim kalmis / bozuk sanal ortam varsa silip yeniden olustur
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -c "import sys" >nul 2>&1 || rmdir /s /q .venv
) else (
  if exist .venv rmdir /s /q .venv
)
if not exist .venv\Scripts\python.exe (
  echo Sanal ortam olusturuluyor...
  %PY% -m venv .venv >nul 2>&1
)
rem Sanal ortamda pip yoksa kur; yine olmazsa sanal ortami birak
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -m pip --version >nul 2>&1 || .venv\Scripts\python.exe -m ensurepip --upgrade >nul 2>&1
)
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -m pip --version >nul 2>&1 || rmdir /s /q .venv
)
if exist .venv\Scripts\python.exe (
  set "VPY=.venv\Scripts\python.exe"
) else (
  echo Not: Sanal ortam olusturulamadi, paketler sistem Python'una kurulacak.
  if exist .venv rmdir /s /q .venv
  set "VPY=%PY%"
)
echo Kullanilan Python:
%VPY% --version
echo Paketler yukleniyor...
%VPY% -m pip install --upgrade pip --disable-pip-version-check -q
%VPY% -m pip install -r requirements.txt --disable-pip-version-check --no-warn-script-location || (echo HATA: paketler yuklenemedi. & pause & exit /b 1)
%VPY% -c "import django" || (echo HATA: Django yuklenemedi. & pause & exit /b 1)
%VPY% manage.py makemigrations accounts merkez randevu --noinput
%VPY% manage.py migrate || (echo HATA: veritabani olusturulamadi. & pause & exit /b 1)
echo Ornek veri yukleniyor (birkac dakika surebilir)...
%VPY% manage.py ornek_veri_yukle || (echo HATA: ornek veri yuklenemedi. & pause & exit /b 1)
echo.
echo Kurulum tamam. Siteyi baslatmak icin baslat.bat dosyasini calistirin.
echo (Testleri calistirmak isterseniz: %VPY% manage.py test)
if "%~1"=="" pause
exit /b 0
