# Grimorio de Cobre: La defensa de Taximaroa

**Avance 4 · Mecánicas y jugabilidad** (incluye el bloque "Integración, pruebas y correcciones")
Graficación · Instituto Tecnológico de Morelia

| Integrante | Número de control |
|---|---|
| José Roberto García Correa | 23121108 |
| Alvaro Jesus Cortes Valencia | 23121050 |
| Irving Alejandro Rodríguez Diaz | 25120251 |

Ya es un juego completo de principio a fin. Tiene menú, tutorial, 4 niveles, vidas, puntos con
combo, el gigante como jefe, y pantallas de victoria y derrota. Cada nivel enseña un hechizo nuevo.
El nivel 3 es de noche, y los hechizos alumbran el camino con luces dinámicas de OpenGL.
Se juega con el **teclado** o con la **mano frente a la cámara**, y ahora los gestos se pueden
**calibrar** con tu mano.

Está hecho en **Python + PyOpenGL** (OpenGL clásico), y la mano se detecta con **OpenCV + MediaPipe**.

---

## 1. Instalación en Windows (solo la primera vez)

### Paso 1 · Python 3.12

> Si ya lo instalaste para un avance anterior, sáltate este paso.
> Tiene que ser **3.12**: MediaPipe 0.10.21 no funciona en 3.13 ni en 3.14.

1. Abre en el navegador: <https://www.python.org/downloads/release/python-31210/>
2. Baja hasta la tabla **Files** y da clic en **Windows installer (64-bit)**.
3. Abre el archivo descargado (está en **Descargas**).
4. En la primera ventana del instalador:
   - Deja marcada la casilla **Use admin privileges when installing py.exe**.
   - Da clic en **Install Now** y, al final, en **Close**.

### Paso 2 · Copiar el proyecto

1. Descomprime el zip o baja el repositorio. Recomendado: déjalo **fuera de OneDrive**, por ejemplo en
   `C:\Users\<tu usuario>\Documents\...\Avances\Entrega 4`.
2. Abre la carpeta `GrimorioDeCobre` en el **Explorador de archivos**.

### Paso 3 · Instalar las librerías

1. Da **doble clic** en `instalar.bat`.
2. Descarga unos **250 MB**: pygame, PyOpenGL, numpy, OpenCV, MediaPipe y lo que
   MediaPipe necesita. Tarda de 3 a 8 minutos.
3. Al final deben salir las dos líneas `[OK] Graficos listos` y `[OK] Camara lista`.
   Presiona cualquier tecla para cerrar.

El instalador crea la carpeta `.venv` con las versiones exactas de
`requirements.txt`. No toca tu otro Python ni las carpetas de los otros avances. Las librerías
son las mismas del Avance 3, y pip reutiliza lo que ya descargó, así que esta vez tarda menos.

---

## 2. Cómo correrlo

| Archivo (doble clic) | Qué hace |
|---|---|
| `jugar_pantalla_completa.bat` | El juego en pantalla completa, con teclado y mano (**para presentar**). |
| `jugar.bat` | Lo mismo, pero en una ventana. |
| `jugar_sin_camara.bat` | Solo el teclado (si la cámara falla o la está usando otra app). |
| `modo_demo.bat` | El juego se juega solo: pasa las pantallas y gana los 4 niveles. Es el respaldo para la exposición. |
| `prueba_completa.bat` | **Nuevo.** Recorre el juego solo (menú → tutorial → 4 niveles → victoria → derrota) y revisa 48 reglas. Guarda `pruebas/resultado_probar.txt`. |
| `medir_fps.bat` | Mide los FPS 30 s en el **nivel 3 (de noche, el más pesado)** y los guarda en `rendimiento.txt`. Ahora mide sin MSAA, igual que como se juega. |
| `generar_capturas.bat` | Guarda 23 capturas de evidencia en `capturas/`. |
| `probar_gestos.bat` | Prueba el reconocimiento de gestos sin cámara (manos simuladas). |
| `diagnostico.bat` | Revisa la computadora: Python, librerías, tarjeta de video, cargador, cámaras y MediaPipe. Guarda `diagnostico.txt`. |
| `probar_camara.bat` | Ventana con tu mano real: puntos, gesto, franja y hechizo. Guarda `prueba_camara.txt`. |

En `evidencia/` vienen el video `avance4_demo.mp4` y las capturas. En `docs/` están la lista de
pruebas (`pruebas.md`) y las técnicas gráficas (`tecnicas_graficas.md`).

### Cómo se juega

1. **Menú.** Enter (o la palma abierta) = jugar. **K** = calibrar los gestos. Esc = salir.
   Abajo se ve el récord.
2. **Tutorial** (no quita vidas): primero cambias de carril dos veces y luego rompes un guerrero con
   fuego. Enter lo salta.
3. **Portada del nivel:** muestra el hechizo nuevo de esa página del grimorio, su tecla, su gesto y
   a qué enemigo vence.
4. **Jugar.** Rompe los enemigos que pide el nivel antes de perder las 5 vidas.

| Nivel | Nombre | Hechizo nuevo | Enemigos | Para ganar |
|---|---|---|---|---|
| 1 | El paso | Fuego (1 · índice) | guerreros | romper 8 |
| 2 | Lluvia de obsidiana | Escudo (2 · puño) | guerreros y flechas | romper 12 |
| 3 | La noche | Rayo (3 · V) | + portaescudos; **de noche, los hechizos alumbran** | romper 14 |
| 4 | El gigante | Onda (4 · palma) | todos, más el **gigante** | romper sus 3 runas **en orden: fuego → rayo → onda** |

**Reglas:**
- **Vidas:** empiezas con 5 (barra "Vida 3 / 5" arriba a la izquierda). Cada enemigo que cruza la
  línea de defensa quita 1, y el gigante quita 2. Al pasar de nivel recuperas 1 vida, hasta 5.
- **Puntos:** romper un enemigo da 100 × combo. Cada acierto seguido sube el combo, hasta x5.
- **El combo vuelve a x1** si usas el hechizo equivocado (el enemigo solo retrocede) o si un enemigo
  cruza la línea.
- **El gigante:** cada runa da 300 × combo y romperlo da 2000 más. La runa que sigue brilla en su
  pecho y en el HUD. Si usas un hechizo **fuera de orden** (por ejemplo, la onda antes que el rayo),
  las runas se reinician. Otra bola de fuego que venía en camino o el escudo solo lo empujan.
  Cuando le queda **una sola runa se enfurece** y camina 2.2 veces más rápido. Si llega a la línea,
  quita 2 vidas y regresa al portal con las runas completas.
- **Hechizos bloqueados:** los que aún no aprendes salen apagados en la barra. Si los intentas, dice
  "Aún no aprendes…".
- **Derrota:** Enter reintenta el nivel con 5 vidas y con los puntos que tenías al empezarlo.
  **Victoria:** guarda el récord en `record.txt`.

### Controles

| Teclado | Mano (frente a la cámara) | Acción |
|---|---|---|
| **←** **→** o **A** **D** | Mueve la mano a la izquierda, al centro o a la derecha de la imagen | Cambiar de carril |
| **1** | **Índice** arriba (los demás dedos doblados) | Fuego: vence al guerrero |
| **2** | **Puño** | Escudo de cobre: bloquea la flecha |
| **3** | **V** (índice y medio bien abiertos) | Rayo: vence al portaescudo |
| **4** | **Palma** abierta | Onda: limpia el enjambre |
| **Enter** / Espacio | **Palma** abierta | Aceptar en el menú y en las pantallas |
| **K** (en el menú) | — | Calibrar los gestos |
| **G** | — | Prender o apagar el control con la mano |
| **P** / **R** | — | Pausa / reiniciar el nivel |
| **C** | — | Cambiar cámara: juego → libre → vitrina |
| **O**, **N**, **T**, **M** | — | Ortogonal, niebla, texturas y malla |
| **H** / **F12** | — | Ayuda / captura |
| **Esc** | — | Volver al menú (en el menú: salir) |

### Calibrar los gestos (recomendado antes de presentar)

Sirve para que el juego no confunda el **índice** con la **V**. Mide cuánto estira **tu** dedo medio
en cada gesto y pone el límite a la mitad.

1. Abre `jugar_pantalla_completa.bat`.
2. Espera a que la vista de la cámara (abajo a la derecha) muestre tu mano.
3. En el menú presiona **K**.
4. Paso 1 de 2: muestra **solo el índice**, quieto, hasta que el contador llegue a 25 (unos 2 s).
5. Cuando diga **"¡Cambia a la V!"**, abre bien el índice y el medio. Espera a que llegue a 25 otra vez.
6. Sale el umbral nuevo. Presiona **Enter**. En el menú debe decir "gestos calibrados".

Se guarda en `calibracion.json` y se usa siempre. Para volver al valor de fábrica, borra ese archivo.
Si dice "Poca diferencia entre los dos gestos", repite la calibración separando más los dedos en la V.

**Para que la mano funcione bien:**
- Siéntate a unos **50–80 cm** de la cámara, con la **palma hacia la cámara**.
- Necesitas buena luz de frente; una ventana o una cortina iluminada detrás de ti estorba.
- Las tres franjas ahora ocupan **solo el centro de la imagen** (del 15 % al 85 %), así que ya no
  hace falta estirar el brazo hasta la orilla para llegar al carril derecho.
- Sostén el gesto un momento (unos 0.3 s). Si lo mantienes, el hechizo se repite en cuanto está listo.

---

## 3. Qué tiene este avance (lo que pide el calendario)

### Avance 4 · Mecánicas y jugabilidad

| Requisito | Dónde está |
|---|---|
| Implementar objetivos, obstáculos o enemigos | Cada nivel tiene una **meta** (romper N enemigos) y su propia mezcla de enemigos (`juego/niveles.py`). El nivel 4 trae al **gigante**, que se vence rompiendo sus runas en orden (`partida.py · _golpear_gigante`). |
| Agregar colisiones e interacciones | Hechizo contra enemigo: si es el correcto se rompe, si no, retrocede (`partida.py · golpear`). También hay choques del enemigo con la línea de defensa (`_llega`), del escudo con las flechas y de la onda con el enjambre. |
| Incorporar puntuación, vidas, niveles o condiciones de victoria | Las cuatro: puntos con combo (`_sumar`), 5 vidas (`_llega`), 4 niveles (`niveles.py`), victoria y derrota (`_terminar`), además del récord (`record.txt`). |
| Integrar la interfaz básica | Menú, tutorial, portada de cada nivel, HUD (barra de vida "3 / 5", avance del nivel, runas del gigante, puntos y combo, hechizos bloqueados), pausa y pantallas de nivel superado, derrota y victoria (`main.py · dibujar_hud` y `_pantalla_*`). |
| Evidencia: una sección jugable con mecánicas principales | El juego completo, en vivo. Además: el video `evidencia/avance4_demo.mp4` y 23 capturas. |

### Integración, pruebas y correcciones (mismo día)

| Requisito | Dónde está |
|---|---|
| Completar mecánicas pendientes | Todo lo que quedó "pendiente para el Avance 4" en el Avance 3, además de: barra "3 / 5", tutorial y gestos más confiables. |
| Corregir errores y mejorar el diseño | Ver `docs/pruebas.md`: zona dudosa índice/V, calibración, franjas en el centro de la imagen, reintento del gesto cuando el hechizo seguía en espera, y `medir_fps.bat` ahora mide sin MSAA. |
| Verificar que el juego pueda iniciarse y jugarse | `prueba_completa.bat` (`main.py --probar`): 48 de 48 revisiones pasaron en la nube. **Falta correrla en la laptop.** |
| Documentar los aspectos gráficos | `docs/tecnicas_graficas.md`. |
| Evidencia: versión casi final y lista de pruebas | Esta versión, más `docs/pruebas.md`. |

### Lo gráfico que se agregó en este avance

- **Noche con luces dinámicas (nivel 3).** Se bajan la luna, el relleno y la luz ambiente, la niebla se
  vuelve más oscura y densa, y el cielo se oscurece con un panel translúcido. Además se prenden
  hasta **4 luces puntuales** (`GL_LIGHT2` a `GL_LIGHT5`) que siguen a la llama de la mano, la bola
  de fuego, el rayo, la onda y el escudo. Tienen atenuación cuadrática: alumbran cerca y se apagan
  con la distancia. Ver `main.py · aplicar_iluminacion()` y `colocar_luces_hechizos()`, y
  `partida.py · luces()`.
- **Runas del gigante:** la que sigue late (halo aditivo con seno). Las rotas se apagan, y las
  demás quedan tenues (`enemigos.py · Gigante._extras`).
- **Fin de nivel:** los enemigos que quedan **se hunden, giran y se encogen** al huir (la misma
  transformación de cuando llegan a la línea), y el gigante estalla en 40 pedazos con rotación y gravedad.

---

## 4. Estructura

```
GrimorioDeCobre/
├── main.py              ventana, fases del juego, controles, HUD, noche, medir, capturas y --probar
├── requirements.txt     versiones exactas de las librerías (las mismas del Avance 3)
├── *.bat                instalar, jugar, sin cámara, demo, prueba completa, medir FPS, capturas…
├── docs/                pruebas.md y tecnicas_graficas.md
├── evidencia/           video y capturas del Avance 4
├── pruebas/             prueba_gestos.py (sin cámara), diagnostico.py, probar_camara.py
└── juego/
    ├── niveles.py       NUEVO: los 4 niveles (hechizos, enemigos, meta, noche, jefe)
    ├── partida.py       vidas, puntos y combo, niveles, gigante con runas, luces de noche, piloto automático
    ├── camara_mano.py   cámara + MediaPipe en otro proceso; ahora con calibración
    ├── gestos.py        gestos con zona dudosa índice/V, franjas en el centro, estabilizador con reintento
    ├── enemigos.py      modelos de obsidiana; las runas del gigante muestran cuál sigue
    ├── personaje.py     el aprendiz: carriles, inclinación y poses de los hechizos
    ├── escenario.py     cielo, cerros, camino, pinos, portal y antorchas
    ├── camaras.py       cámara de juego (sigue al aprendiz), libre y vitrina
    ├── efectos.py       llamas, halos y manchas de luz
    ├── geometria.py     mallas, primitivas y listas de visualización
    ├── texturas.py      texturas hechas con código
    ├── hud.py           texto, paneles y la vista de la cámara
    ├── vitrina.py       modelos sueltos para verlos de cerca
    ├── config.py        medidas, colores, velocidades, hechizos, vidas, puntos y la luz de noche
    └── estado.py        interruptores (niebla, texturas, malla)
```

Archivos que se crean al jugar (no se suben a git): `record.txt`, `calibracion.json`,
`rendimiento.txt`, `diagnostico.txt`, `prueba_camara.txt` y `pruebas/resultado_probar.txt`.

---

## 5. Si algo falla

| Problema | Solución |
|---|---|
| Abajo a la derecha dice **"No se encontró la cámara"** | 1) Cierra Teams, Zoom, Discord o la app Cámara: Windows solo deja que una app use la cámara. 2) Revisa el permiso: **Inicio → Configuración → Privacidad y seguridad → Cámara**. Ahí activa **Acceso a la cámara** y **Permitir que las aplicaciones de escritorio accedan a la cámara**. 3) Presiona **G** dos veces para reintentar. |
| Tienes más de una cámara y abre la que no es | En el Explorador abre la carpeta, da clic en la barra de direcciones, escribe `cmd` y presiona Enter. Luego escribe `.venv\Scripts\python.exe main.py --pantalla-completa --sin-msaa --camara 1` y presiona Enter. |
| Dice **"Falta MediaPipe"** o `instalar.bat` marcó `[!]` | Instala *Microsoft Visual C++ Redistributable* desde <https://aka.ms/vs/17/release/vc_redist.x64.exe> y vuelve a abrir `instalar.bat`. Mientras tanto usa `jugar_sin_camara.bat`. |
| Confunde el índice con la V | En el menú presiona **K** y calibra (sección 2). Si no mejora, borra `calibracion.json` y repite con más luz de frente. |
| No llega al carril izquierdo o al derecho | Quita lo que esté iluminado detrás de ti (ventana, cortina). Las franjas ya están en el centro de la imagen; no hace falta llegar a la orilla. |
| La palma pasa dos pantallas seguidas | No debería: después de cada pantalla hay que cerrar la mano y volver a abrirla. Si pasa, usa Enter y anótalo en `docs/pruebas.md`. |
| Va lento (menos de 60 FPS) | Los `.bat` de jugar usan `--sin-msaa`. Revisa que el cargador esté conectado y que esté en **Inicio → Configuración → Sistema → Energía y batería → Modo de energía → Mejor rendimiento**. El nivel 3 (noche) es el más pesado: mídelo con `medir_fps.bat`. |
| Pantalla negra o error de OpenGL | Actualiza el controlador de video: **Inicio → Configuración → Windows Update → Opciones avanzadas → Actualizaciones opcionales**. |
