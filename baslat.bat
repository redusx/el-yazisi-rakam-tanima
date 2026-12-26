@echo off
rem Puan okuyucuyu acar. Windows'ta bu dosyaya cift tiklamak yeterli.
rem Ilk acilista gereken paketleri .ortam klasorune kurar.
rem Bu dosya Windows'lu bir bilgisayarda henuz denenmedi.
rem (Eski komut penceresi Turkce harfleri bozabildigi icin yazilar Turkce harfsizdir.)

cd /d "%~dp0"
set TF_CPP_MIN_LOG_LEVEL=2
set PYTHON=.ortam\Scripts\python.exe

rem Kurulum yarim kaldiysa ya da requirements.txt degistiyse yeniden kur
fc /b requirements.txt .ortam\kurulan.txt >nul 2>nul
if not errorlevel 1 goto ac

set SURUM=
for %%s in (3.13 3.12 3.11 3.10) do (
    py -%%s -c "import venv" >nul 2>nul
    if not errorlevel 1 set SURUM=%%s
)
if "%SURUM%"=="" (
    echo Python bulunamadi. python.org adresinden Python 3.12'yi kur, sonra bu dosyayi yeniden ac.
    pause
    exit /b 1
)

echo Ilk kurulum yapiliyor. Internet gerekir ve birkac dakika surebilir, pencereyi kapatma.
py -%SURUM% -m venv --clear .ortam
if errorlevel 1 goto kurulamadi
%PYTHON% -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto kurulamadi
copy /y requirements.txt .ortam\kurulan.txt >nul

:ac
echo Puan okuyucu tarayicida aciliyor. Isin bitince bu pencereyi kapat.
%PYTHON% -m streamlit run arayuz\uygulama.py
if errorlevel 1 pause
exit /b

:kurulamadi
echo Kurulum tamamlanamadi. Internet baglantini kontrol edip bu dosyayi yeniden ac.
pause
exit /b 1
