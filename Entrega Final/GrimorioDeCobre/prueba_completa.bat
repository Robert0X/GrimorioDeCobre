@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero abre instalar.bat
    pause
    exit /b 1
)
echo Prueba automatica: el juego se recorre solo, del menu a la victoria, y revisa cada regla.
echo Tarda 1 o 2 minutos. No toques nada...
".venv\Scripts\python.exe" main.py --probar --sin-msaa %*
echo.
echo El resultado quedo guardado en pruebas\resultado_probar.txt
pause
