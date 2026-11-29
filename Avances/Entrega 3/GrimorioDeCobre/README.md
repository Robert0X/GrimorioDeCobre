# Grimorio de Cobre: La defensa de Taximaroa

**Avance 3 · Movimiento y transformaciones**
Graficación · Instituto Tecnológico de Morelia

| Integrante | Número de control |
|---|---|
| José Roberto García Correa | 23121108 |
| Alvaro Jesus Cortes Valencia | 23121050 |
| Irving Alejandro Rodríguez Diaz | 25120251 |

El prototipo ya se juega. El aprendiz cambia de carril y lanza sus cuatro
hechizos, con el **teclado** o con la **mano frente a la cámara**. Mientras
tanto, los enemigos de obsidiana salen del portal y avanzan hacia la línea de
defensa. Está hecho en **Python + PyOpenGL** (OpenGL clásico) y la mano se
detecta con **OpenCV + MediaPipe**.

---

## 1. Instalación en Windows (solo la primera vez)

### Paso 1 · Python 3.12

> Si ya lo instalaste para el Avance 2, sáltate este paso.
> Tiene que ser **3.12**: MediaPipe 0.10.21 no funciona en 3.13 ni en 3.14.

1. Abre en el navegador: <https://www.python.org/downloads/release/python-31210/>
2. Baja hasta la tabla **Files** y da clic en **Windows installer (64-bit)**.
3. Abre el archivo descargado (está en **Descargas**).
4. En la primera ventana del instalador:
   - Deja marcada la casilla **Use admin privileges when installing py.exe**.
   - Da clic en **Install Now** y, al final, en **Close**.

### Paso 2 · Copiar el proyecto

1. Descomprime el zip. Recomendado: déjalo **fuera de OneDrive**, por ejemplo en
   `C:\Users\<tu usuario>\Documents\...\Avances\Entrega 3`.
2. Abre la carpeta `GrimorioDeCobre` en el **Explorador de archivos**.

### Paso 3 · Instalar las librerías

1. Da **doble clic** en `instalar.bat`.
2. Descarga unos **250 MB**: pygame, PyOpenGL, numpy, OpenCV, MediaPipe y lo que
   MediaPipe necesita. Tarda de 3 a 8 minutos.
3. Al final deben salir las dos líneas `[OK] Graficos listos` y `[OK] Camara lista`.
   Presiona cualquier tecla para cerrar.

El instalador crea la carpeta `.venv` con las versiones exactas de
`requirements.txt`. No toca tu otro Python ni la carpeta del Avance 2.

---

## 2. Cómo correrlo

| Archivo (doble clic) | Qué hace |
|---|---|
| `jugar_pantalla_completa.bat` | El juego en pantalla completa, con teclado y mano (**para presentar**). |
| `jugar.bat` | Lo mismo, pero en una ventana. |
| `jugar_sin_camara.bat` | Solo el teclado (si la cámara falla o la está usando otra app). |
| `modo_demo.bat` | El juego se juega solo (piloto automático). Es el respaldo para la exposición. |
| `medir_fps.bat` | Mide los FPS durante 30 s con todo en movimiento y los guarda en `rendimiento.txt`. |
| `generar_capturas.bat` | Guarda 11 capturas de evidencia en `capturas/`. |
| `probar_gestos.bat` | Prueba el reconocimiento de gestos sin cámara (manos simuladas). |
| `diagnostico.bat` | Revisa la computadora: Python, librerías, tarjeta de video, cargador, cámaras y MediaPipe. Guarda `diagnostico.txt`. |
| `probar_camara.bat` | Ventana con tu mano real: puntos, gesto, franja y hechizo. Guarda `prueba_camara.txt`. |

En `evidencia/` vienen el video `avance3_demo.mp4` (45 s, el juego jugándose solo) y las capturas.
En `docs/` está la lista de pruebas (`pruebas.md`).

### Controles

| Teclado | Mano (frente a la cámara) | Acción |
|---|---|---|
| **←** **→** o **A** **D** | Mueve la mano a la izquierda, al centro o a la derecha de la imagen | Cambiar de carril |
| **1** | **Índice** arriba (los demás dedos doblados) | Fuego: vence al guerrero |
| **2** | **Puño** | Escudo de cobre: bloquea la flecha |
| **3** | **V** (índice y medio) | Rayo: vence al portaescudo |
| **4** | **Palma** abierta | Onda: limpia el enjambre |
| **G** | — | Prender o apagar el control con la mano |
| **P** / **R** | — | Pausa / reiniciar la oleada |
| **C** | — | Cambiar cámara: juego → libre → vitrina |
| **O**, **N**, **T**, **M** | — | Ortogonal, niebla, texturas y malla (los del Avance 2) |
| **H** / **F12** / **Esc** | — | Ayuda / captura / salir |

**Para que la mano funcione bien:**
- Siéntate a unos **50–80 cm** de la cámara, con la **palma hacia la cámara**.
- Necesitas buena luz de frente; una ventana detrás de ti estorba.
- Abajo a la derecha del juego está la vista de la cámara, con los 21 puntos de la
  mano y las tres franjas que corresponden a los carriles.
- Sostén el gesto un momento (unos 0.2 s). Si lo mantienes, el hechizo se repite.

---

## 3. Qué tiene este avance (lo que pide el calendario)

| Requisito del Avance 3 | Dónde está |
|---|---|
| Implementar movimiento del personaje u objetos | `juego/personaje.py · actualizar()`: el aprendiz cambia de carril. `juego/partida.py`: los enemigos avanzan y los hechizos viajan. |
| Aplicar traslación, rotación o escalamiento | Las tres; ver la tabla siguiente. |
| Incorporar controles básicos | Teclado (`main.py · manejar_evento`). Mano: `juego/camara_mano.py` (cámara + MediaPipe en otro proceso) y `juego/gestos.py` (gestos y franjas). |
| Probar la interacción con el escenario | Ver la lista de abajo. |
| Evidencia: prototipo funcional con controles | `jugar_pantalla_completa.bat` en vivo, más el video y las capturas. |

### Transformaciones, una por una

| Qué se mueve | Transformación | Código |
|---|---|---|
| El aprendiz cambia de carril | **Traslación** en X con suavizado exponencial (frena al llegar) | `personaje.py · actualizar()`, `glTranslatef` |
| El aprendiz se ladea al moverse | **Rotación** en Z y en Y | `personaje.py · dibujar()` |
| Los brazos al lanzar | **Rotación** jerárquica: hombro → codo → mano | `personaje.py · POSES`, `_brazo()` |
| El grimorio al lanzar | **Escalamiento** (crece 45 %) + una vuelta completa | `personaje.py · dibujar()` |
| Enemigos que avanzan | **Traslación** en Z hacia la línea de defensa | `partida.py · actualizar()` |
| Piernas de los guerreros | **Rotación** desde la cadera (modelo jerárquico) | `enemigos.py · _piernas()` |
| Un enemigo sale del portal | **Escalamiento** de 0.12 a 1 con rebote, y sube desde el piso | `partida.py · Rival.transformacion()` |
| El gigante | **Escalamiento** ×2.4 del guerrero, además de crecer al salir | `enemigos.py · Gigante` |
| Bola de fuego | **Traslación** por el carril + **rotación** sobre su eje | `partida.py · Fuego` |
| Escudo de cobre | **Escalamiento** con rebote + **rotación** | `partida.py · Escudo` |
| Rayo | Crece desde el cielo hasta el enemigo más cercano del carril | `partida.py · Rayo` |
| Onda | **Escalamiento**: un anillo de radio 1 que `glScalef` agranda hasta 16 m | `partida.py · Onda` |
| Pedazos de obsidiana | Traslación con gravedad + rotación en un eje al azar | `partida.py · Fragmento` |
| Cámara de juego | Sigue al aprendiz de lado a lado y tiembla con el rayo | `camaras.py · CamaraJuego` |

### Interacción con el escenario

- El aprendiz solo puede estar en los 3 carriles del camino.
- La bola de fuego ilumina la cantera al pasar y **aviva las antorchas** cercanas.
- La onda también aviva las antorchas que toca.
- El rayo deja una **marca de luz** en la cantera que se apaga en 3 s.
- Los pedazos de obsidiana **rebotan en el camino**.
- Los enemigos proyectan su brillo morado sobre el piso.
- Cuando un enemigo llega a la línea de defensa, la línea **se enciende en rojo** y el
  enemigo se hunde y regresa al portal.
- **Hechizo correcto** = el enemigo se rompe. **Hechizo equivocado** = el enemigo
  solo retrocede. El escudo empuja todo lo que llega a él.

**Pendiente para el Avance 4** (mecánicas y jugabilidad): vidas, puntuación,
niveles, las runas del jefe en orden, menú e interfaz completa.

---

## 4. Estructura

```
GrimorioDeCobre/
├── main.py              ventana, ciclo principal, controles, HUD, medición y capturas
├── requirements.txt     versiones exactas de las librerías
├── *.bat                instalar, jugar, sin cámara, demo, medir FPS, capturas, probar gestos
├── docs/                pruebas.md
├── evidencia/           video y capturas del Avance 3
├── pruebas/             prueba_gestos.py (sin cámara), diagnostico.py, probar_camara.py
└── juego/
    ├── partida.py       NUEVO: enemigos en movimiento, hechizos, choques, piloto automático
    ├── camara_mano.py   NUEVO: cámara + MediaPipe en un proceso aparte
    ├── gestos.py        NUEVO: gestos (índice, puño, V, palma) y franjas → carril
    ├── personaje.py     el aprendiz: carriles, inclinación y poses de los hechizos
    ├── enemigos.py      modelos de obsidiana; los guerreros caminan (piernas jerárquicas)
    ├── escenario.py     cielo, cerros, camino, pinos, portal y antorchas
    ├── camaras.py       cámara de juego (sigue al aprendiz), libre y vitrina
    ├── efectos.py       llamas, halos y manchas de luz
    ├── geometria.py     mallas, primitivas y listas de visualización
    ├── texturas.py      texturas hechas con código
    ├── hud.py           texto, paneles y la vista de la cámara
    ├── vitrina.py       modelos sueltos para verlos de cerca
    ├── config.py        medidas, colores, velocidades y hechizos
    └── estado.py        interruptores (niebla, texturas, malla)
```

---

## 5. Si algo falla

| Problema | Solución |
|---|---|
| Abajo a la derecha dice **"No se encontró la cámara"** | 1) Cierra Teams, Zoom, Discord o la app Cámara: Windows solo deja que una app use la cámara. 2) Revisa el permiso: **Inicio → Configuración → Privacidad y seguridad → Cámara**. Ahí activa **Acceso a la cámara** y **Permitir que las aplicaciones de escritorio accedan a la cámara**. 3) Presiona **G** dos veces para reintentar. |
| Tienes más de una cámara y abre la que no es | En el Explorador abre la carpeta, da clic en la barra de direcciones, escribe `cmd` y presiona Enter. Luego escribe `.venv\Scripts\python.exe main.py --pantalla-completa --camara 1` y presiona Enter. |
| Dice **"Falta MediaPipe"** o `instalar.bat` marcó `[!]` | Instala *Microsoft Visual C++ Redistributable* desde <https://aka.ms/vs/17/release/vc_redist.x64.exe> y vuelve a abrir `instalar.bat`. Mientras tanto usa `jugar_sin_camara.bat`. |
| La mano no detecta bien los gestos | Más luz de frente, la palma hacia la cámara y los dedos bien separados. Sostén el gesto un momento. |
| Va lento (menos de 60 FPS) | Los `.bat` de jugar ya usan `--sin-msaa` (sin antialiasing): en la laptop con Intel UHD, el MSAA 4x bajaba la cámara de juego a 62 FPS. Revisa que el cargador esté conectado y que esté en **Inicio → Configuración → Sistema → Energía y batería → Modo de energía → Mejor rendimiento**. |
| Pantalla negra o error de OpenGL | Actualiza el controlador de video: **Inicio → Configuración → Windows Update → Opciones avanzadas → Actualizaciones opcionales**. |
