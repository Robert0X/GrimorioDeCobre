"""Prueba de la cámara y los gestos con la mano real, sin el juego.

Uso, desde la carpeta GrimorioDeCobre:
    .venv\\Scripts\\python.exe pruebas\\probar_camara.py            (cámara 0)
    .venv\\Scripts\\python.exe pruebas\\probar_camara.py 1          (otra cámara)

Abre una ventana con lo que ve la cámara (en espejo), los 21 puntos de la mano, las tres franjas
(carriles), el gesto detectado y el hechizo que se lanzaría. Haz cada gesto varias veces:
índice (fuego), puño (escudo), V (rayo) y palma (onda), y mueve la mano a las tres franjas.
Se cierra con Q o Esc, o sola a los 60 segundos.

Usa lo mismo que el juego: el umbral calibrado con K (calibracion.json, si existe) y las franjas
solo en el centro de la imagen (ZONA_MANO). Arriba se ve la razón del dedo medio: sirve para ver
si el índice y la V quedan bien separados del umbral.

Al cerrar escribe prueba_camara.txt con el resumen: cuadros por segundo, cuánto tarda MediaPipe,
cuántas veces se vio la mano, cuántas veces se disparó cada hechizo y cuántos cuadros cayeron en
la zona dudosa (índice contra V).
"""
import json
import os
import sys
import time

CARPETA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, CARPETA)
os.environ.setdefault("GLOG_minloglevel", "2")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")


def principal():
    import cv2
    import mediapipe as mp
    from juego.camara_mano import ARCHIVO_CALIBRACION, _abrir_camara
    from juego.gestos import (CONEXIONES, GESTO_A_HECHIZO, NOMBRE_GESTO, UMBRAL, ZONA_MANO, Estabilizador,
                              carril_desde_x, centro_palma, clasificar, razones, x_util)
    try:
        with open(ARCHIVO_CALIBRACION, encoding="utf-8") as f:
            umbral, origen = float(json.load(f)["umbral_medio"]), "calibrado"
    except (OSError, ValueError, KeyError, TypeError):
        umbral, origen = UMBRAL, "de fábrica, sin calibrar"
    print(f"Umbral del dedo medio: {umbral:.2f} ({origen})")
    nombres = ["Fuego", "Escudo", "Rayo", "Onda"]
    indice = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    cap = _abrir_camara(cv2, indice)
    if cap is None:
        print(f"No se pudo abrir la cámara {indice}.")
        return 1
    manos = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=1, model_complexity=0,
                                     min_detection_confidence=0.6, min_tracking_confidence=0.5)
    estab = Estabilizador()
    carril = 0
    cuadros = con_mano = dudosos = 0
    tiempos = []
    disparos = {n: 0 for n in nombres}
    carriles = {-1: 0, 0: 0, 1: 0}
    t0 = time.perf_counter()
    ultimo = ""
    print("Ventana abierta. Haz los gestos. Q o Esc para salir.")
    while time.perf_counter() - t0 < 60:
        leido, cuadro = cap.read()
        if not leido:
            break
        cuadro = cv2.flip(cuadro, 1)
        chico = cv2.resize(cuadro, (320, 240), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(chico, cv2.COLOR_BGR2RGB)
        a = time.perf_counter()
        r = manos.process(rgb)
        tiempos.append((time.perf_counter() - a) * 1000)
        cuadros += 1
        alto, ancho = cuadro.shape[:2]
        a_zona, b_zona = int(ZONA_MANO[0] * ancho), int(ZONA_MANO[1] * ancho)
        cv2.rectangle(cuadro, (0, 0), (a_zona, alto), (40, 40, 40), -1)     # fuera de la zona útil
        cv2.rectangle(cuadro, (b_zona, 0), (ancho, alto), (40, 40, 40), -1)
        franja = (b_zona - a_zona) // 3
        for k in (1, 2):
            cv2.line(cuadro, (a_zona + franja * k, 0), (a_zona + franja * k, alto), (200, 200, 200), 1)
        gesto = None
        medio = None
        if r.multi_hand_landmarks:
            con_mano += 1
            pts = [(p.x, p.y) for p in r.multi_hand_landmarks[0].landmark]
            gesto, _ = clasificar(pts, 320 / 240, umbral)
            rz = razones(pts, 320 / 240)
            medio = rz[1]
            if gesto is None and rz[0] > UMBRAL and rz[2] <= UMBRAL and rz[3] <= UMBRAL:
                dudosos += 1                              # índice arriba y el medio a medio doblar
            carril = carril_desde_x(x_util(centro_palma(pts)[0]), carril)
            carriles[carril] += 1
            px = [(int(x * ancho), int(y * alto)) for x, y in pts]
            for i, j in CONEXIONES:
                cv2.line(cuadro, px[i], px[j], (62, 122, 208), 3)
            for p in px:
                cv2.circle(cuadro, p, 4, (214, 228, 237), -1)
        x0 = a_zona + (carril + 1) * franja
        cv2.rectangle(cuadro, (x0, 0), (x0 + franja, alto), (62, 122, 208), 3)
        disparo = estab.actualizar(gesto, time.perf_counter() - t0)
        if disparo is not None:
            nombre = nombres[GESTO_A_HECHIZO[disparo]]
            disparos[nombre] += 1
            ultimo = nombre
            print(f"{time.perf_counter() - t0:5.1f} s  ->  {nombre} ({NOMBRE_GESTO[disparo]})")
        texto = f"gesto: {NOMBRE_GESTO[gesto]}   carril: {['izquierda', 'centro', 'derecha'][carril + 1]}"
        cv2.putText(cuadro, texto, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        cv2.putText(cuadro, f"ultimo hechizo: {ultimo}", (12, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (90, 200, 255), 2)
        if medio is not None:
            cv2.putText(cuadro, f"dedo medio: {medio:.2f}  (umbral {umbral:.2f})", (12, 94),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
        cv2.imshow("Grimorio de Cobre - prueba de camara (Q para salir)", cuadro)
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            break
    duracion = time.perf_counter() - t0
    cap.release()
    manos.close()
    cv2.destroyAllWindows()
    tiempos.sort()
    resumen = [
        "Grimorio de Cobre · prueba de cámara",
        time.strftime("%d/%m/%Y %H:%M"),
        f"Cámara {indice} · {cuadros} cuadros en {duracion:.1f} s = {cuadros / max(duracion, 1e-6):.1f} cuadros por segundo",
        f"MediaPipe: {sum(tiempos) / max(len(tiempos), 1):.1f} ms promedio, peor 5 %: "
        f"{tiempos[int(len(tiempos) * 0.95)] if tiempos else 0:.1f} ms",
        f"Cuadros con mano: {con_mano} de {cuadros} ({100 * con_mano / max(cuadros, 1):.0f} %)",
        f"Cuadros por carril (con mano): izquierda {carriles[-1]}, centro {carriles[0]}, derecha {carriles[1]}",
        "Hechizos disparados: " + ", ".join(f"{k} {v}" for k, v in disparos.items()),
        f"Umbral del dedo medio: {umbral:.2f} ({origen}) · cuadros en la zona dudosa índice/V: {dudosos}",
    ]
    with open(os.path.join(CARPETA, "prueba_camara.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(resumen) + "\n")
    print("\n" + "\n".join(resumen))
    print(f"\nGuardado en {os.path.join(CARPETA, 'prueba_camara.txt')}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
