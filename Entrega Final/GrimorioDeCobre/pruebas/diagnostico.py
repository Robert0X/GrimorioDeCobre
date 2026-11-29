"""Diagnóstico de la computadora: revisa que todo esté listo para jugar y presentar.

Uso, desde la carpeta GrimorioDeCobre:
    .venv\\Scripts\\python.exe pruebas\\diagnostico.py          (cmd o PowerShell)
    .venv/Scripts/python.exe pruebas/diagnostico.py          (Git Bash)

Escribe el resultado en diagnostico.txt (en la carpeta del juego) y en la consola.
Revisa: Python, librerías, pantalla, OpenGL (tarjeta de video y MSAA), cargador y plan de energía,
cámaras, velocidad de MediaPipe con la cámara real, y el proceso de la cámara del juego.
Durante la prueba de MediaPipe (unos 6 s) conviene poner la mano frente a la cámara.
"""
import os
import platform
import subprocess
import sys
import time

CARPETA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, CARPETA)
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("GLOG_minloglevel", "2")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

lineas = []
problemas = []


def decir(texto=""):
    print(texto, flush=True)
    lineas.append(texto)


def ok(texto):
    decir("  [OK] " + texto)


def mal(texto, arreglo=""):
    decir("  [X]  " + texto)
    problemas.append(texto + (f" -> {arreglo}" if arreglo else ""))


def aviso(texto):
    decir("  [!]  " + texto)


def seccion(titulo):
    decir("")
    decir("== " + titulo)


def python_y_librerias():
    seccion("Python y librerías")
    v = sys.version_info
    decir(f"  Python {platform.python_version()} en {sys.executable}")
    if (v.major, v.minor) == (3, 12):
        ok("Python 3.12")
    else:
        mal(f"Python {v.major}.{v.minor}: tiene que ser 3.12", "instala Python 3.12.10 y vuelve a crear .venv")
    if ".venv" not in sys.executable:
        aviso("No se está usando el Python de .venv (usa .venv\\Scripts\\python.exe)")
    from importlib import metadata
    ruta = os.path.join(CARPETA, "requirements.txt")
    faltan, distintas = [], []
    for linea in open(ruta, encoding="utf-8"):
        linea = linea.strip()
        if not linea or linea.startswith("#") or "==" not in linea:
            continue
        nombre, version = linea.split("==")
        try:
            instalada = metadata.version(nombre)
            if instalada != version:
                distintas.append(f"{nombre} {instalada} (se pidió {version})")
        except metadata.PackageNotFoundError:
            faltan.append(nombre)
    if faltan:
        mal("Faltan librerías: " + ", ".join(faltan), "corre: .venv\\Scripts\\python.exe -m pip install -r requirements.txt")
    else:
        ok("Están todas las librerías de requirements.txt")
    for d in distintas:
        aviso("Versión distinta: " + d)
    for modulo in ("pygame", "OpenGL", "numpy", "cv2", "mediapipe"):
        try:
            __import__(modulo)
            ok(f"import {modulo}")
        except Exception as error:      # noqa: BLE001
            mal(f"import {modulo} falló: {error}",
                "si es mediapipe o cv2 en Windows: instala https://aka.ms/vs/17/release/vc_redist.x64.exe")


def pantalla_y_opengl():
    seccion("Pantalla y OpenGL")
    try:
        import pygame
        pygame.init()
        info = pygame.display.Info()
        decir(f"  Pantalla: {info.current_w} x {info.current_h}")
        resultado = None
        for muestras in (4, 2, 0):
            pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1 if muestras else 0)
            pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, muestras)
            try:
                pygame.display.set_mode((320, 180), pygame.OPENGL | pygame.DOUBLEBUF | pygame.HIDDEN)
                resultado = muestras
                break
            except pygame.error:
                continue
        if resultado is None:
            mal("No se pudo crear una ventana OpenGL", "actualiza el controlador de video")
            return
        from OpenGL.GL import GL_RENDERER, GL_VENDOR, GL_VERSION, glGetString
        decir(f"  Tarjeta: {glGetString(GL_RENDERER).decode(errors='ignore')}")
        decir(f"  Fabricante: {glGetString(GL_VENDOR).decode(errors='ignore')}")
        decir(f"  OpenGL: {glGetString(GL_VERSION).decode(errors='ignore')}")
        ok(f"Ventana OpenGL con MSAA {resultado}x")
        if resultado < 4:
            aviso("No acepta MSAA 4x: el juego usará menos antialiasing (está bien)")
        pygame.quit()
    except Exception as error:          # noqa: BLE001
        mal(f"Prueba de OpenGL falló: {error}")


def energia():
    seccion("Energía (Windows)")
    if sys.platform != "win32":
        decir("  (no es Windows: se salta)")
        return
    try:
        import ctypes

        class Estado(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_byte), ("BatteryFlag", ctypes.c_byte),
                        ("BatteryLifePercent", ctypes.c_byte), ("SystemStatusFlag", ctypes.c_byte),
                        ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
        e = Estado()
        ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(e))
        if e.ACLineStatus == 1:
            ok("Conectada al cargador")
        else:
            aviso("NO está conectada al cargador: con batería la Intel baja su velocidad")
        if e.SystemStatusFlag == 1:
            aviso("El ahorro de batería está activado")
        plan = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True, errors="ignore")
        decir("  Plan de energía: " + plan.stdout.strip())
        decir("  (Revisa también: Inicio > Configuración > Sistema > Energía y batería > Modo de energía > Mejor rendimiento)")
    except Exception as error:          # noqa: BLE001
        aviso(f"No se pudo leer la energía: {error}")


def camaras_y_mediapipe():
    seccion("Cámaras")
    try:
        import cv2
    except Exception as error:          # noqa: BLE001
        mal(f"OpenCV no carga: {error}")
        return
    from juego.camara_mano import _abrir_camara
    encontradas = []
    for indice in range(4):
        cap = _abrir_camara(cv2, indice)
        if cap is None:
            continue
        t0, cuadros = time.perf_counter(), 0
        ancho = alto = 0
        while cuadros < 30 and time.perf_counter() - t0 < 5:
            leido, cuadro = cap.read()
            if leido:
                cuadros += 1
                alto, ancho = cuadro.shape[:2]
        fps = cuadros / max(1e-6, time.perf_counter() - t0)
        cap.release()
        encontradas.append(indice)
        ok(f"Cámara {indice}: {ancho}x{alto}, {fps:.0f} cuadros por segundo")
    if not encontradas:
        mal("No se encontró ninguna cámara",
            "cierra Teams/Zoom/Discord/Cámara y revisa: Inicio > Configuración > Privacidad y seguridad > Cámara "
            "(Acceso a la cámara y Permitir que las aplicaciones de escritorio accedan a la cámara)")
        return
    if encontradas[0] != 0:
        aviso(f"La primera cámara es la {encontradas[0]}: juega con --camara {encontradas[0]}")

    seccion("MediaPipe con la cámara real (pon la mano frente a la cámara)")
    try:
        import mediapipe as mp
        from juego.gestos import clasificar
    except Exception as error:          # noqa: BLE001
        mal(f"MediaPipe no carga: {error}", "instala https://aka.ms/vs/17/release/vc_redist.x64.exe")
        return
    cap = _abrir_camara(cv2, encontradas[0])
    if cap is None:
        mal("La cámara ya no abrió para la prueba de MediaPipe")
        return
    manos = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=1, model_complexity=0,
                                     min_detection_confidence=0.6, min_tracking_confidence=0.5)
    tiempos, con_mano, gestos = [], 0, {}
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 6.0:
        leido, cuadro = cap.read()
        if not leido:
            continue
        chico = cv2.cvtColor(cv2.resize(cv2.flip(cuadro, 1), (320, 240)), cv2.COLOR_BGR2RGB)
        a = time.perf_counter()
        r = manos.process(chico)
        tiempos.append((time.perf_counter() - a) * 1000)
        if r.multi_hand_landmarks:
            con_mano += 1
            g, _ = clasificar([(p.x, p.y) for p in r.multi_hand_landmarks[0].landmark], 320 / 240)
            gestos[g] = gestos.get(g, 0) + 1
    cap.release()
    manos.close()
    if tiempos:
        tiempos.sort()
        promedio = sum(tiempos) / len(tiempos)
        decir(f"  MediaPipe: {promedio:.1f} ms por cuadro (peor 5 %: {tiempos[int(len(tiempos) * 0.95)]:.1f} ms), "
              f"{len(tiempos)} cuadros en 6 s")
        decir(f"  Cuadros con mano: {con_mano} de {len(tiempos)} · gestos vistos: {gestos}")
        if promedio < 40:
            ok("MediaPipe es lo bastante rápido (menos de 40 ms por cuadro)")
        else:
            aviso("MediaPipe va lento: la mano va a responder con retraso")
        if con_mano == 0:
            aviso("No se vio ninguna mano: repite con la mano frente a la cámara y buena luz")


def proceso_del_juego():
    seccion("Proceso de la cámara del juego (multiprocessing)")
    try:
        from juego.camara_mano import ControlMano
        control = ControlMano()
        control.iniciar()
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 25 and control.estado in ("iniciando", "abriendo"):
            control.leer(0.0)
            time.sleep(0.1)
        t_ok = time.perf_counter() - t0
        estado = control.estado
        cuadros = 0
        if estado == "ok":
            t1 = time.perf_counter()
            while time.perf_counter() - t1 < 3:
                control.leer(0.0)
                time.sleep(0.02)
            cuadros = control.fps
        control.detener()
        if estado == "ok":
            ok(f"El proceso de la cámara arrancó en {t_ok:.1f} s y manda ~{cuadros:.0f} cuadros por segundo")
        else:
            mal(f"El proceso de la cámara terminó en estado '{estado}' ({t_ok:.1f} s)")
    except Exception as error:          # noqa: BLE001
        mal(f"El proceso de la cámara falló: {error}")


def principal():
    decir("Grimorio de Cobre · diagnóstico")
    decir(f"{time.strftime('%d/%m/%Y %H:%M')} · {platform.system()} {platform.release()} ({platform.version()}) · "
          f"{platform.processor() or platform.machine()}")
    python_y_librerias()
    pantalla_y_opengl()
    energia()
    camaras_y_mediapipe()
    proceso_del_juego()
    seccion("Resumen")
    if problemas:
        for p in problemas:
            decir("  [X] " + p)
    else:
        decir("  Todo listo. Siguiente: medir FPS (main.py --medir --pantalla-completa) y jugar con la mano.")
    with open(os.path.join(CARPETA, "diagnostico.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print(f"\nGuardado en {os.path.join(CARPETA, 'diagnostico.txt')}")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(principal())
