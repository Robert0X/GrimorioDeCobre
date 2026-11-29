@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero abre instalar.bat
    pause
    exit /b 1
)
echo Midiendo FPS 30 segundos en pantalla completa, sin MSAA como al jugar. Nivel 3 de noche. No toques nada...
".venv\Scripts\python.exe" main.py --medir --pantalla-completa --sin-msaa %*
echo.
echo El resultado quedo guardado en rendimiento.txt
pause
