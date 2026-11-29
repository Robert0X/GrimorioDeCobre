@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero abre instalar.bat
    pause
    exit /b 1
)
echo Haz los gestos frente a la camara: indice, puno, V y palma. Q o Esc para salir.
".venv\Scripts\python.exe" pruebas\probar_camara.py %*
pause
