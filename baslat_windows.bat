@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "PY_CMD="
py -3 --version >nul 2>&1
if errorlevel 1 goto check_python
set "PY_CMD=py -3"
goto python_found

:check_python
python --version >nul 2>&1
if errorlevel 1 goto no_python
set "PY_CMD=python"
goto python_found

:no_python
echo [HATA] Python 3 bulunamadi!
echo Lutfen https://www.python.org/downloads/ adresinden Python 3.10+ indirip
echo kurulumda "Add Python to PATH" secenegini isaretleyin.
pause
exit /b 1

:python_found
if exist ".venv\Scripts\python.exe" goto check_deps
echo Sanal ortam (.venv) olusturuluyor...
%PY_CMD% -m venv .venv
if errorlevel 1 goto venv_error

:check_deps
".venv\Scripts\python.exe" -c "import customtkinter, matplotlib, PIL" >nul 2>&1
if not errorlevel 1 goto launch_app
echo Gerekli paketler yukleniyor (customtkinter, matplotlib, Pillow)...
".venv\Scripts\python.exe" -m pip install --upgrade pip -q
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto pip_error

:launch_app
echo AI Pazarlik Arenasi baslatiliyor...
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto run_error
exit /b 0

:venv_error
echo [HATA] Sanal ortam olusturulamadi!
pause
exit /b 1

:pip_error
echo [HATA] Paket kurulumu basarisiz oldu! Internet baglantinizi kontrol edin.
pause
exit /b 1

:run_error
echo.
echo Uygulama bir hata ile kapandi.
pause
exit /b 1
