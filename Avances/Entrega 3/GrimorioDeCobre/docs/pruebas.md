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
