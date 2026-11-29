"""Pruebas del control con la mano SIN cámara (se pueden correr en cualquier computadora).

Uso, desde la carpeta GrimorioDeCobre:
    .venv\\Scripts\\python.exe pruebas\\prueba_gestos.py

Revisa:
1) que los gestos se reconozcan con manos sintéticas (21 puntos inventados),
2) que la posición de la mano dé el carril correcto, con margen en las orillas,
3) que el estabilizador no dispare por error y que reintente si el hechizo seguía en espera,
4) la zona dudosa del dedo medio (índice contra V), el umbral calibrado y la zona útil de la imagen,
5) el ciclo completo del proceso de la cámara con una cámara falsa y MediaPipe simulado.
No prueba la cámara real: para eso hay que jugar con jugar.bat.
"""
import os
import queue
import sys
import threading
import time
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def mano(estirados, cx=0.5):
    """21 puntos con la muñeca abajo y los dedos hacia arriba. estirados = [índice, medio, anular, meñique]."""
    from juego import gestos
    p = [(cx, 0.8)] * 21
    p[1], p[2], p[3], p[4] = (cx - 0.08, 0.72), (cx - 0.12, 0.65), (cx - 0.14, 0.6), (cx - 0.15, 0.55)
    for i, (base, nudillo, punta) in enumerate(gestos.DEDOS):
        x = cx - 0.06 + i * 0.04
        p[base] = (x, 0.6)
        p[nudillo] = (x, 0.5)
        p[base + 2] = (x, 0.42 if estirados[i] else 0.56)
        p[punta] = (x, 0.35 if estirados[i] else 0.62)
    return p


def principal():
    from juego import gestos
    casos = {"indice": [1, 0, 0, 0], "V": [1, 1, 0, 0], "palma": [1, 1, 1, 1], "puno": [0, 0, 0, 0], None: [1, 0, 0, 1]}
    for esperado, dedos in casos.items():
        g, _ = gestos.clasificar(mano(dedos))
        assert g == esperado, (esperado, g)
    print("1) Gestos: OK")

    c = 0
    for x, esperado in ((0.5, 0), (0.31, 0), (0.28, -1), (0.36, -1), (0.38, 0), (0.70, 0), (0.72, 1), (0.64, 1), (0.6, 0)):
        c = gestos.carril_desde_x(x, c)
        assert c == esperado, (x, c, esperado)
    print("2) Franjas -> carril (con margen): OK")

    e = gestos.Estabilizador(cuadros=4, repetir=0.8)
    salidas = [e.actualizar(g, i * 0.05) for i, g in enumerate(["V", "V", "palma", "V", "V", "V", "V", "V", None, "V", "V", "V", "V"])]
    assert salidas.count("V") == 2 and salidas[6] == "V", salidas
    e = gestos.Estabilizador(cuadros=4, repetir=0.4)
    salidas = [e.actualizar("indice", i * 0.05) for i in range(5)]
    assert salidas == [None, None, None, "indice", None], salidas
    e.fallo()                                   # el juego avisa: el fuego seguía en espera
    assert e.actualizar("indice", 0.25) == "indice"
    print("3) Estabilizador (y reintento cuando el hechizo seguía en espera): OK")

    v, indice = mano([1, 1, 0, 0]), mano([1, 0, 0, 0])
    medio_v, medio_i = gestos.razones(v)[1], gestos.razones(indice)[1]
    assert gestos.clasificar(v, umbral_medio=medio_v)[0] is None          # justo en el umbral: no se adivina
    assert gestos.clasificar(v, umbral_medio=medio_v - 0.1)[0] == "V"
    assert gestos.clasificar(indice, umbral_medio=medio_i + 0.1)[0] == "indice"
    assert gestos.clasificar(v, umbral_medio=(medio_v + medio_i) / 2)[0] == "V"
    assert gestos.clasificar(indice, umbral_medio=(medio_v + medio_i) / 2)[0] == "indice"
    for x, esperado in ((0.0, 0.0), (0.15, 0.0), (0.5, 0.5), (0.85, 1.0), (1.0, 1.0)):
        assert abs(gestos.x_util(x) - esperado) < 1e-9, (x, gestos.x_util(x))
    print("4) Zona dudosa índice/V, umbral calibrado y zona útil de la imagen: OK")

    try:
        import numpy as np
        import mediapipe
    except ImportError:
        print("5) Se salta: falta MediaPipe (corre instalar.bat)")
        return
    from juego import camara_mano

    class CamaraFalsa:
        def read(self):
            time.sleep(0.01)
            return True, np.zeros((480, 640, 3), np.uint8)

        def release(self):
            pass

    secuencia = [mano([1, 0, 0, 0], 0.2)] * 6 + [mano([1, 1, 1, 1], 0.85)] * 6 + [None] * 3

    class ManosFalsas:
        def __init__(self, **_):
            self.i = 0

        def process(self, _img):
            pts = secuencia[min(self.i, len(secuencia) - 1)]
            self.i += 1
            if pts is None:
                return types.SimpleNamespace(multi_hand_landmarks=None)
            lm = [types.SimpleNamespace(x=x, y=y) for x, y in pts]
            return types.SimpleNamespace(multi_hand_landmarks=[types.SimpleNamespace(landmark=lm)])

        def close(self):
            pass

    mediapipe.solutions.hands.Hands = ManosFalsas
    camara_mano._abrir_camara = lambda cv2, i: CamaraFalsa()
    cola = queue.Queue(maxsize=50)
    hilo = threading.Thread(target=camara_mano.proceso_camara, args=(cola, threading.Event(), 0), daemon=True)
    control = camara_mano.ControlMano()
    control.proceso = types.SimpleNamespace(is_alive=lambda: True)
    control.cola = cola
    hilo.start()
    carriles, hechizos = set(), []
    t0 = time.time()
    while cola.empty() and time.time() - t0 < 20:   # el hilo tarda en arrancar (carga OpenCV); en una laptop lenta, más
        time.sleep(0.01)
    t0 = time.time()
    while time.time() - t0 < 1.0:
        carril, hechizo = control.leer(time.time() - t0)
        if carril is not None:
            carriles.add(carril)
        if hechizo is not None:
            hechizos.append(hechizo)
        time.sleep(0.005)
    assert -1 in carriles and 1 in carriles and 0 in hechizos and 3 in hechizos, (carriles, hechizos)
    print("5) Proceso de la cámara (simulado): OK · carriles", sorted(carriles), "· hechizos", hechizos)
    print("\nTodo bien. Falta probar con la cámara real: abre jugar.bat.")


if __name__ == "__main__":
    principal()
