# Grimorio de Cobre · Lista de pruebas realizadas

**Equipo:** José Roberto García Correa (23121108) · Alvaro Jesus Cortes Valencia (23121050) · Irving Alejandro Rodríguez Diaz (25120251)

Resultados reales; nada redondeado. Los archivos `diagnostico.txt`, `rendimiento.txt` y
`prueba_camara.txt` se generan de nuevo en cada computadora (no se suben a git).

## 17 nov · Laptop de la exposición (día del Avance 3)

Equipo: Intel Core i3-1005G1, Intel UHD Graphics (OpenGL 4.6.0, controlador 31.0.101.2140),
16 GB, pantalla 1366×768, Windows 11. Cargador conectado, plan "Alto rendimiento" y modo
"Mejor rendimiento". Python 3.12.10.

| # | Prueba | Comando | Resultado |
|---|---|---|---|
| 1 | Instalación | `py -3.12 -m venv .venv` + `pip install -r requirements.txt` | OK. `.venv` no existía; todas las versiones quedaron exactas. MediaPipe carga (no falta Visual C++). |
| 2 | Gestos sin cámara | `pruebas/prueba_gestos.py` | 4 de 4 OK |
| 3 | Revisión del código | `pyflakes main.py juego/*.py pruebas/*.py` | Sin errores |
| 4 | Diagnóstico | `pruebas/diagnostico.py` | Todo OK. Cámara 0: 640×480 a 15 cuadros/s. MediaPipe: 7.1 ms por cuadro (peor 5 %: 7.8 ms), mano en 91 de 91 cuadros. El proceso de la cámara arrancó en 3.7 s. |
| 5 | FPS con MSAA 4x | `main.py --medir --pantalla-completa` | Cámara de juego 62.1 FPS, 1 % más lento 42.5 → **no cumple** (meta ≥ 55) |
| 6 | FPS sin MSAA | `... --sin-msaa` | Cámara de juego 90.2 FPS, 1 % más lento 53.2 (casi) |
| 7 | FPS sin MSAA con la cámara prendida | `--medir` con el proceso de MediaPipe corriendo (script temporal) | Cámara de juego 91.0 FPS, 1 % más lento 63.3 → **cumple**. La cámara no baja los FPS. |
| 8 | Gestos con la mano real (60 s) | `pruebas/probar_camara.py` | 15 cuadros/s; MediaPipe 7.4 ms (peor 5 %: 11.6 ms); mano en el 80 % de los cuadros. Disparos: fuego 15, escudo 13, rayo 26, onda 7. Cuadros por franja: izquierda 216, centro 466, derecha 38. |
| 9 | Juego completo (teclado + mano) | `main.py --sin-msaa --pantalla-completa` | Abre y cierra sin errores; 1366×768, VSync activo, escena lista en 2.4 s. Funcionó sin problemas. |
| 10 | Modo demo (respaldo) | `main.py --sin-msaa --pantalla-completa --sin-camara --demo` | Abre, juega solo y cierra sin errores |

Lo que se notó al jugar con la mano:
- A veces confunde **índice (fuego) con V (rayo)**.
- La franja **izquierda** falla más (había una cortina detrás, a contraluz).
- Los hechizos con la mano salen lento.

Cambios que salieron de estas pruebas:
- `jugar.bat`, `jugar_pantalla_completa.bat`, `jugar_sin_camara.bat` y `modo_demo.bat` usan
  `--sin-msaa`: con MSAA 4x la Intel UHD quedaba casi pegada a los 60 del VSync (pruebas 5 a 7).
- `juego/gestos.py`: un gesto sostenido se repite cada 0.4 s (antes 0.8). Si el hechizo seguía en
  espera, el intento se perdía y había que esperar otros 0.8 s: con la palma sostenida la onda salía
  cada 1.6 s, contra 1.1 s con el teclado. Ahora sale cada 1.2 s. **Aún no se prueba con la mano real.**
- `main.py --medir`: ya no sugiere "probar con --sin-msaa" cuando ya se midió sin MSAA.

Sin probar todavía: los FPS del Avance 3 en la PC (RX 7600). El 421 FPS es del Avance 2.

## 24 nov · En la nube, sin tarjeta de video (día del Avance 4)

Equipo: un servidor Linux sin tarjeta de video. OpenGL lo dibuja el procesador (llvmpipe, Mesa 25.2)
en una pantalla virtual (Xvfb). Sirve para revisar que el juego **funcione**, no para medir FPS:
llvmpipe es entre 5 y 10 veces más lento que la Intel UHD de la laptop. **Nada de esto se ha corrido
todavía en la laptop.**

| # | Prueba | Comando | Resultado |
|---|---|---|---|
| 1 | Revisión del código | `pyflakes main.py juego/*.py` | Sin errores |
| 2 | Gestos sin cámara | `pruebas/prueba_gestos.py` | 5 de 5 OK (se agregaron 2: zona dudosa índice/V con el umbral calibrado, y el reintento del estabilizador) |
| 3 | Juego completo, automático | `main.py --probar --resolucion 1366x768 --sin-msaa` | **48 de 48** revisiones OK. Recorre menú → tutorial → niveles 1 a 4 → victoria → derrota → reintento, más pausa, R, Esc, calibración (con datos inventados) y la mano simulada. Detalle en `pruebas/resultado_probar.txt` cuando lo corras. |
| 4 | Duración de los niveles con el piloto automático (95 % de puntería) | la misma prueba | Nivel 1: 33 s · nivel 2: 40 s · nivel 3: 40 s · nivel 4: 74 s. **El piloto no perdió ninguna vida por su cuenta** (las 2 del nivel 4 las quitó la prueba al llevar al gigante a la línea a propósito), así que esto no dice qué tan difícil es para una persona. Sin defenderse se pierden las 5 vidas en 58 s. |
| 5 | Capturas | `main.py --capturas --resolucion 3840x2160` | 23 capturas; se llegó a todas las situaciones buscadas |
| 6 | Modo demo | `main.py --demo --sin-camara` | Corre 25 s sin errores y pasa las pantallas solo |
| 7 | Costo de las luces de noche | `--medir` en el nivel 1 contra el nivel 3, misma máquina | 15.8 contra 15.2 FPS (−4 %) en llvmpipe. Es poco, pero **no sustituye medir en la laptop**. |
| 8 | Video de evidencia | script aparte con el piloto automático | `evidencia/avance4_demo.mp4`, 70 s, 1280×720 |

Errores que encontraron estas pruebas y se corrigieron el mismo día:

1. **Gigante: las runas se reiniciaban solas.** La segunda bola de fuego que ya venía en camino
   llegaba después del rayo, contaba como "orden equivocado" y reiniciaba las runas. El piloto
   automático tardaba hasta 111 s en vencerlo, con decenas de reinicios. Ahora un hechizo de una
   runa ya rota, o el escudo, solo empujan al gigante. Solo reinicia un hechizo que se adelanta
   al orden (por ejemplo, la onda antes que el rayo).
2. **Gigante: espera aburrida.** Después de la segunda runa había que esperar unos 30 s a que llegara
   al alcance de la onda (16 m). Ahora, con la última runa, se enfurece y camina 2.2 veces más rápido.
   El nivel 4 bajó de unos 88 s a 69–74 s con el piloto.
3. **Mensajes encima de las pantallas.** El "+500 combo x5" del último enemigo salía encima del
   letrero de "Nivel superado". Ahora los mensajes solo se ven mientras se juega.
4. **La palma no empezaba la partida desde el tutorial**, aunque el letrero lo decía. Corregido.
5. **Calibración:** entre el índice y la V no había tiempo para cambiar de gesto, y los primeros
   cuadros de la V se medían todavía con el índice. Ahora espera unos 20 cuadros (≈ 1.3 s) y
   dice "¡Cambia a la V!".
6. `medir_fps.bat` medía con MSAA 4x, pero se juega sin MSAA. Ahora mide sin MSAA, en el nivel 3
   (de noche, el más pesado).
7. Los puntos se mostraban con espacio como separador de miles ("3 000"); ahora usan coma ("3,000").

Cambios por lo que se vio el 17 nov:
- Barra de vida con "3 / 5".
- Tutorial de controles y gestos.
- Gestos:
  - **Zona dudosa índice/V:** si el dedo medio está a medio doblar (±0.06 del umbral), no se adivina
    el gesto.
  - **Calibración con K:** mide tu dedo medio en los dos gestos y pone el umbral a la mitad.
  - **Franjas solo en el centro de la imagen** (15 % a 85 %), para llegar al carril derecho sin
    estirar el brazo.
  - **Reintento:** si el hechizo seguía en espera, el gesto se vuelve a intentar en el siguiente
    cuadro en lugar de perder 0.4 s.
  - Nada de esto se ha probado con la mano real.

## 24 nov (noche) · Versión de la entrega final, en la nube

El mismo servidor sin tarjeta de video (llvmpipe). **Sigue sin correrse nada en la laptop.**

| # | Prueba | Resultado |
|---|---|---|
| 1 | `pyflakes main.py juego/*.py pruebas/*.py` | Sin errores |
| 2 | `pruebas/prueba_gestos.py` | 5 de 5 OK |
| 3 | `main.py --probar --resolucion 1366x768 --sin-msaa` | **50 de 50**. Dos revisiones nuevas: la tecla L apaga y prende las luces de los hechizos, y `--nivel 3` entra directo a la noche. |
| 4 | `main.py --capturas --resolucion 3840x2160` | 36 capturas; se llegó a todas las situaciones buscadas |
| 5 | `main.py --nivel 3 --sin-camara` | Abre en la portada del nivel 3 y corre 12 s sin errores |
| 6 | Video de evidencia | `evidencia/demo_final.mp4`, 70 s, termina en la victoria |
| 7 | `pruebas/probar_camara.py` con cámara y mano simuladas | Corre, usa el umbral de fábrica sin `calibracion.json` y cuenta los cuadros dudosos |

Errores encontrados y corregidos:
- `--probar` fallaba en "La victoria actualiza el récord" si ya había un `record.txt` con más puntos
  (lo había dejado la grabación del video). Ahora la prueba empieza con el récord en 0 y no lo guarda.
- `prueba_gestos.py`, prueba 5: una vez falló porque solo esperaba 1 s y el hilo de la cámara
  simulada tardó más en arrancar (carga OpenCV). En la laptop, que es más lenta, podía pasar seguido.
  Ahora espera a que llegue el primer cuadro (hasta 20 s) y luego mide 1 s. Pasó 2 de 2 veces.

## 28 nov · Laptop de la exposición, versión de la entrega final

La misma laptop del 17 nov: Intel UHD Graphics (OpenGL 4.6.0, controlador 31.0.101.2140),
1366×768, Python 3.12.10. Con el entorno ya instalado y teclas simuladas.

| # | Prueba | Comando | Resultado |
|---|---|---|---|
| 1 | Prueba completa (L1) | `main.py --probar --sin-msaa` | **50 de 50** |
| 2 | Gestos sin cámara (L2) | `pruebas/prueba_gestos.py` | 5 de 5 OK |
| 3 | Abrir en pantalla completa | `main.py --sin-msaa --pantalla-completa --sin-camara` | Abre en el menú, Enter pasa al tutorial, Esc regresa y cierra sin errores |

Siguen sin probarse en la laptop con esta versión: los FPS del nivel 3, la calibración y los gestos
con la mano real, una partida completa jugada por una persona y el modo demo.
