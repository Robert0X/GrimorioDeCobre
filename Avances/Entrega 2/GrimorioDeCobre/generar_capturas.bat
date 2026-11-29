@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero abre instalar.bat
    pause
    exit /b 1
)
echo Generando capturas de la escena...
".venv\Scripts\python.exe" main.py --capturas --pantalla-completa %*
start "" "%~dp0capturas"
