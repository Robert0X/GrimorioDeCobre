@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero abre instalar.bat
    pause
    exit /b 1
)
echo Revisando la computadora. Cuando diga MediaPipe, pon tu mano frente a la camara unos segundos...
".venv\Scripts\python.exe" pruebas\diagnostico.py
echo.
echo El resultado quedo guardado en diagnostico.txt
pause
