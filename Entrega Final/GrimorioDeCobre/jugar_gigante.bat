@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero abre instalar.bat
    pause
    exit /b 1
)
".venv\Scripts\python.exe" main.py --sin-msaa --pantalla-completa --nivel 4 %*
if errorlevel 1 pause
