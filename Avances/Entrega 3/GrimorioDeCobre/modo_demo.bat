@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero abre instalar.bat
    pause
    exit /b 1
)
rem El juego se juega solo (piloto automatico). Sirve de respaldo si falla la camara al presentar.
".venv\Scripts\python.exe" main.py --sin-msaa --pantalla-completa --sin-camara --demo %*
if errorlevel 1 pause
