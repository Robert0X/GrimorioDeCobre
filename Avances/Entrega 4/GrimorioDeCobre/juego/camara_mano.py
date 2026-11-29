"""Control con la mano usando la cámara web.

OpenCV lee la cámara y MediaPipe Hands encuentra los 21 puntos de la mano.
Todo eso corre en un PROCESO aparte (multiprocessing): MediaPipe usa mucho
procesador y, si corriera en el mismo proceso que el juego, bajaría los FPS.
El proceso manda por una cola (Queue) solo lo necesario: los puntos de la mano
y una imagen chica (160 x 120) para la vista previa del HUD.

Si no hay cámara o falta instalar MediaPipe, el juego sigue con el teclado.
"""
import multiprocessing
import os
import queue
import sys
import time

import json

from .gestos import UMBRAL, GESTO_A_HECHIZO, Estabilizador, carril_desde_x, centro_palma, clasificar, razones, x_util

ANCHO_VISTA, ALTO_VISTA = 160, 120
ANCHO_PROCESO, ALTO_PROCESO = 320, 240     # MediaPipe trabaja con una imagen chica: es más rápido
ASPECTO = ANCHO_PROCESO / ALTO_PROCESO
ARCHIVO_CALIBRACION = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calibracion.json")

MENSAJES = {
    "apagado": "Mano: apagada (G)",
    "iniciando": "Iniciando cámara…",
    "abriendo": "Abriendo cámara…",
    "sin_librerias": "Falta MediaPipe: corre instalar.bat",
    "sin_camara": "No se encontró la cámara",
    "ok": "",
}


def _abrir_camara(cv2, indice):
    # En Windows DirectShow abre la cámara mucho más rápido que el modo por defecto.
    modos = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY] if sys.platform == "win32" else [cv2.CAP_ANY]
    for modo in modos:
        cap = cv2.VideoCapture(indice, modo)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            ok, _ = cap.read()
            if ok:
                return cap
        cap.release()
    return None


def proceso_camara(salida, parar, indice):
    """Corre en el proceso de la cámara. Manda diccionarios por la cola 'salida'."""
    def enviar(datos):
        try:
            salida.put_nowait(datos)
        except queue.Full:                 # si el juego no ha leído, se tira lo viejo
            try:
                salida.get_nowait()
            except queue.Empty:
                pass
            try:
                salida.put_nowait(datos)
            except queue.Full:
                pass

    os.environ.setdefault("GLOG_minloglevel", "2")          # menos mensajes de MediaPipe en la consola
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    try:
        import cv2
        import mediapipe as mp
    except Exception as error:             # noqa: BLE001  (cualquier falla al importar = sin librerías)
        enviar({"estado": "sin_librerias", "error": str(error)})
        return
    enviar({"estado": "abriendo"})
    cap = _abrir_camara(cv2, indice)
    if cap is None:
        enviar({"estado": "sin_camara"})
        return
    manos = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=1, model_complexity=0,
                                     min_detection_confidence=0.6, min_tracking_confidence=0.5)
    aspecto = ANCHO_PROCESO / ALTO_PROCESO
    try:
        while not parar.is_set():
            ok, cuadro = cap.read()
            if not ok:
                enviar({"estado": "sin_camara"})
                break
            cuadro = cv2.flip(cuadro, 1)                    # espejo: mover la mano a la derecha = derecha
            chico = cv2.resize(cuadro, (ANCHO_PROCESO, ALTO_PROCESO), interpolation=cv2.INTER_AREA)
            rgb = cv2.cvtColor(chico, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            resultado = manos.process(rgb)
            vista = cv2.resize(rgb, (ANCHO_VISTA, ALTO_VISTA), interpolation=cv2.INTER_AREA)
            datos = {"estado": "ok", "vista": vista.tobytes()}
            if resultado.multi_hand_landmarks:
                puntos = [(p.x, p.y) for p in resultado.multi_hand_landmarks[0].landmark]
                datos["puntos"] = puntos
                datos["gesto"], datos["dedos"] = clasificar(puntos, aspecto)
                datos["x"] = centro_palma(puntos)[0]
            enviar(datos)
    finally:
        cap.release()
        manos.close()


class ControlMano:
    """Lado del juego: arranca el proceso de la cámara y traduce lo que manda en carril y hechizos."""

    def __init__(self, indice_camara=0):
        self.indice = indice_camara
        self.estado = "apagado"
        self.proceso = None
        self.vista = None            # bytes RGB 160x120 del último cuadro
        self.vista_nueva = False
        self.puntos = None           # 21 puntos (x, y) o None si no hay mano
        self.gesto = None
        self.dedos = None
        self.carril = 0
        self.estabilizador = Estabilizador()
        self.umbral_medio = UMBRAL
        self.calibrado = False
        self.cargar_calibracion()
        self.razones_nuevas = []     # razones de los dedos de cada cuadro nuevo (para calibrar)
        self.cuadros = 0
        self._t_fps, self.fps = time.perf_counter(), 0.0

    def cargar_calibracion(self):
        try:
            with open(ARCHIVO_CALIBRACION, encoding="utf-8") as f:
                self.umbral_medio = float(json.load(f)["umbral_medio"])
                self.calibrado = True
        except (OSError, ValueError, KeyError, TypeError):
            self.umbral_medio, self.calibrado = UMBRAL, False

    def guardar_calibracion(self, umbral_medio, datos):
        self.umbral_medio, self.calibrado = umbral_medio, True
        try:
            with open(ARCHIVO_CALIBRACION, "w", encoding="utf-8") as f:
                json.dump({"umbral_medio": round(umbral_medio, 3), **datos}, f, indent=2)
        except OSError:
            pass

    @property
    def activo(self):
        return self.proceso is not None

    @property
    def mensaje(self):
        if self.estado == "ok" and self.puntos is None:
            return "Pon tu mano frente a la cámara"
        return MENSAJES.get(self.estado, "")

    def iniciar(self):
        if self.proceso is not None:
            return
        ctx = multiprocessing.get_context("spawn")      # igual en Windows y Linux
        self.cola = ctx.Queue(maxsize=3)
        self.parar = ctx.Event()
        self.proceso = ctx.Process(target=proceso_camara, args=(self.cola, self.parar, self.indice), daemon=True)
        self.proceso.start()
        self.estado = "iniciando"

    def detener(self):
        if self.proceso is None:
            return
        self.parar.set()
        self.proceso.join(timeout=1.5)
        if self.proceso.is_alive():
            self.proceso.terminate()
        self.proceso = None
        self.estado = "apagado"
        self.puntos, self.gesto, self.vista = None, None, None

    def alternar(self):
        if self.activo:
            self.detener()
        else:
            self.iniciar()

    def leer(self, t):
        """Lee todo lo que llegó desde el último cuadro. Regresa (carril o None, hechizo o None)."""
        if self.proceso is None:
            return None, None
        hechizo = None
        while True:
            try:
                datos = self.cola.get_nowait()
            except queue.Empty:
                break
            except (EOFError, OSError):
                self.estado = "sin_camara"
                break
            self.estado = datos.get("estado", self.estado)
            if "vista" in datos:
                self.vista, self.vista_nueva = datos["vista"], True
                self.cuadros += 1
            self.puntos = datos.get("puntos")
            if self.puntos:             # el gesto se decide aquí, con el umbral calibrado del jugador
                self.gesto, self.dedos = clasificar(self.puntos, ASPECTO, self.umbral_medio)
                self.razones_nuevas.append(razones(self.puntos, ASPECTO))
                del self.razones_nuevas[:-60]
            else:
                self.gesto, self.dedos = None, None
            if self.estado == "ok" and "vista" in datos:
                disparo = self.estabilizador.actualizar(self.gesto, t)
                if disparo is not None:
                    hechizo = GESTO_A_HECHIZO[disparo]
                if self.puntos:
                    self.carril = carril_desde_x(x_util(centro_palma(self.puntos)[0]), self.carril)
        ahora = time.perf_counter()
        if ahora - self._t_fps >= 1.0:
            self.fps = self.cuadros / (ahora - self._t_fps)
            self._t_fps, self.cuadros = ahora, 0
        if not self.proceso.is_alive() and self.estado in ("iniciando", "abriendo", "ok"):
            self.estado = "sin_camara"
        carril = self.carril if (self.estado == "ok" and self.puntos) else None
        return carril, hechizo
