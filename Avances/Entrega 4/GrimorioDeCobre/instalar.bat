@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Grimorio de Cobre - instalacion
echo.
echo  ==============================================
echo   Grimorio de Cobre - instalacion (solo 1 vez)
echo  ==============================================
echo.

rem --- 1. Buscar Python 3.12 ---------------------------------------------
set "PYEXE="
for /f "delims=" %%i in ('py -3.12 -c "import sys; print(sys.executable)" 2^>nul') do set "PYEXE=%%i"
if not defined PYEXE if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYEXE=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PYEXE if exist "%ProgramFiles%\Python312\python.exe" set "PYEXE=%ProgramFiles%\Python312\python.exe"
if not defined PYEXE if exist "%LocalAppData%\Python\pythoncore-3.12-64\python.exe" set "PYEXE=%LocalAppData%\Python\pythoncore-3.12-64\python.exe"

if not defined PYEXE (
    echo  [X] No encontre Python 3.12 en esta computadora.
    echo.
    echo      Se va a abrir la pagina de descarga. Baja el archivo
    echo      "Windows installer 64-bit", instalalo y vuelve a abrir instalar.bat
    echo.
    start "" "https://www.python.org/downloads/release/python-31210/"
    pause
    exit /b 1
)
echo  [OK] Python 3.12 encontrado:
echo       %PYEXE%
echo.

rem --- 2. Crear el entorno virtual (.venv) --------------------------------
if not exist ".venv\Scripts\python.exe" (
    echo  Creando el entorno virtual .venv ...
    "%PYEXE%" -m venv .venv
    if errorlevel 1 (
        echo  [X] No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
)

rem --- 3. Instalar librerias ---------------------------------------------
echo  Instalando pygame, PyOpenGL, numpy, OpenCV y MediaPipe.
echo  Son unos 250 MB: puede tardar de 3 a 8 minutos segun tu internet...
echo.
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo  [X] Fallo la instalacion de librerias. Revisa tu conexion a internet y vuelve a abrir instalar.bat
    pause
    exit /b 1
)

echo.
".venv\Scripts\python.exe" -c "import pygame, OpenGL, numpy; print('  [OK] Graficos listos: pygame, PyOpenGL, numpy')"
".venv\Scripts\python.exe" -c "import cv2, mediapipe; print('  [OK] Camara lista: OpenCV', cv2.__version__, '+ MediaPipe', mediapipe.__version__)"
if errorlevel 1 (
    echo.
    echo  [!] MediaPipe no pudo cargar. El juego SI funciona con el teclado.
    echo      Para usar la mano instala "Microsoft Visual C++ Redistributable" desde
    echo      https://aka.ms/vs/17/release/vc_redist.x64.exe  y vuelve a abrir instalar.bat
)
echo.
echo  Listo. Ahora abre jugar.bat
echo.
pause
