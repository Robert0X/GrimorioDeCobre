# Grimorio de Cobre: La defensa de Taximaroa

**Avance 2 · Escenario y elementos gráficos**
Graficación · Instituto Tecnológico de Morelia

| Integrante | Número de control |
|---|---|
| José Roberto García Correa | 23121108 |
| Alvaro Jesus Cortes Valencia | 23121050 |
| Irving Alejandro Rodríguez Diaz | 25120251 |

Primera escena del juego: el paso de Taximaroa de noche, con el aprendiz,
su grimorio de cobre y la primera oleada de enemigos de obsidiana.
Hecho en **Python + PyOpenGL** (pipeline clásico de OpenGL: listas de
visualización, `glTranslatef`/`glRotatef`/`glScalef`, `gluPerspective`,
`gluLookAt`, luces, niebla y texturas).

---

## 1. Instalación en Windows (solo la primera vez)

### Paso 1 · Instalar Python 3.12

> Tiene que ser **3.12**: MediaPipe (la cámara del Avance 3) no funciona en
> 3.13 ni en 3.14, y pygame 2.6.1 no tiene versión para 3.14.
> Puede convivir con otra versión de Python que ya tengas.

1. Abre en el navegador: <https://www.python.org/downloads/release/python-31210/>
2. Baja hasta la tabla **Files** y da clic en **Windows installer (64-bit)**
   (archivo `python-3.12.10-amd64.exe`).
3. Abre el archivo descargado (en **Descargas**).
4. En la primera ventana del instalador:
   - Deja marcada la casilla **Use admin privileges when installing py.exe**.
   - **No** hace falta marcar *Add python.exe to PATH*.
   - Da clic en **Install Now** y espera a que diga *Setup was successful*.
   - Da clic en **Close**.

> Si ya usas el nuevo **Python install manager** (el comando `py install`),
> también puedes abrir **Terminal** y escribir `py install 3.12`.

### Paso 2 · Copiar el proyecto

1. Descomprime `GrimorioDeCobre.zip`.
2. Recomendado: déjalo **fuera de OneDrive**, por ejemplo en
   `C:\Proyectos\GrimorioDeCobre` (OneDrive se pone lento sincronizando
   la carpeta `.venv`, que tiene miles de archivos).

### Paso 3 · Instalar las librerías

1. Abre la carpeta `GrimorioDeCobre` en el **Explorador de archivos**.
2. Da **doble clic** en `instalar.bat`.
3. Espera a que diga **Librerías listas** y presiona cualquier tecla.

Esto crea la carpeta `.venv` (entorno virtual) con las versiones exactas de
`requirements.txt`. No toca tu otro Python.

---

## 2. Cómo correrlo

| Archivo (doble clic)           | Qué hace |
|--------------------------------|----------|
| `jugar.bat`                    | Abre la escena en una ventana. |
| `jugar_pantalla_completa.bat`  | Pantalla completa (**para presentar**). |
| `medir_fps.bat`                | Mide los FPS 30 s y guarda `rendimiento.txt`. |
| `generar_capturas.bat`         | Guarda 19 capturas en `capturas/` (evidencia). |

Desde una terminal también funciona: `.venv\Scripts\python.exe main.py --help`
muestra todas las opciones (`--pantalla-completa`, `--sin-msaa`, `--resolucion 1366x768`…).

### Controles de la demostración

| Tecla | Acción |
|-------|--------|
| **C** | Cambiar cámara: de juego → libre → vitrina de modelos |
| Arrastrar el mouse / flechas | Girar la cámara |
| Rueda / **W** **S** | Acercar y alejar |
| **A** **D** | Cámara libre: avanzar o regresar por el camino |
| **← →** | Vitrina: modelo anterior / siguiente |
| **O** | Proyección perspectiva ↔ ortogonal |
| **N** | Niebla sí / no |
| **T** | Texturas sí / no |
| **M** | Malla: ver los polígonos (alambre) |
| **F12** | Guardar captura en `capturas/` |
| **H** | Ayuda completa / solo FPS / nada |
| **Esc** | Salir |

---

## 3. Qué tiene este avance (lo que pide el calendario)

| Requisito del Avance 2 | Dónde está |
|---|---|
| Crear el escenario o nivel inicial | `juego/escenario.py`: paso de Taximaroa, camino de cantera de 3 carriles, cerros con pinos, portal de obsidiana, cielo con luna y montañas. |
| Diseñar el personaje y objetos | `juego/personaje.py` (aprendiz y grimorio), `juego/enemigos.py` (guerrero, flecha, portaescudo, enjambre, gigante), antorchas y estelas. |
| Colores, texturas y composición | `juego/config.py` (paleta), `juego/texturas.py` (7 texturas hechas con código). |
| Primera escena del juego | `main.py`: cámara de juego en tercera persona con la primera oleada en los carriles. |
| Evidencia | Capturas en `evidencia/capturas/`, `generar_capturas.bat` y la demostración en vivo. |

### Técnicas de graficación usadas

| Técnica | Dónde | Cómo se demuestra |
|---|---|---|
| Proyección en perspectiva (`gluPerspective`) y ortogonal (`glOrtho`) | `main.py · proyeccion()` | Tecla **O** |
| Cámara virtual (`gluLookAt`) en tercera persona, libre y orbital | `juego/camaras.py` | Tecla **C** |
| Transformaciones y modelo jerárquico (`glPushMatrix`/`glPopMatrix`) | `juego/personaje.py · _brazo()` | Hombro → codo → mano → llama |
| Escalamiento (`glScalef`) | `juego/enemigos.py · Gigante` | El jefe es el guerrero ×2.4 |
| Modelado con primitivas (GLU y mallas propias) | `juego/geometria.py` | Tecla **M** (malla) |
| Normales planas (estilo low-poly) | `geometria.py · Malla.triangulo()` | Caras con un solo tono |
| Iluminación: luz de luna + luz de relleno + ambiente, brillo especular | `main.py · iniciar_opengl()` | La obsidiana brilla como vidrio |
| Texturas procedurales con mipmaps y filtro anisotrópico | `juego/texturas.py` | Tecla **T** |
| Niebla exponencial (`GL_EXP2`) y perspectiva atmosférica | `main.py`, `escenario.py · _montanas()` | Tecla **N** |
| Mezcla aditiva y billboards (halos que miran a la cámara) | `juego/efectos.py` | Antorchas, ojos, portal |
| Listas de visualización y arreglos de vértices | `geometria.py · compilar()` | FPS en pantalla; `medir_fps.bat` (meta: 60) |

### Estructura

```
GrimorioDeCobre/
├── main.py              ventana, ciclo principal, controles, capturas y medición
├── requirements.txt     versiones exactas de las librerías
├── instalar.bat, jugar.bat, jugar_pantalla_completa.bat, medir_fps.bat, generar_capturas.bat
├── evidencia/           capturas del Avance 2
└── juego/
    ├── config.py        medidas del mundo y paleta de colores
    ├── geometria.py     mallas, primitivas (prismas, cristales, rocas…) y listas
    ├── texturas.py      texturas procedurales (cantera, obsidiana, cobre, manta…)
    ├── escenario.py     cielo, montañas, terreno, camino, pinos, portal, antorchas
    ├── personaje.py     el aprendiz (modelo jerárquico) y el grimorio
    ├── enemigos.py      enemigos de obsidiana y la primera oleada
    ├── efectos.py       llamas, halos y manchas de luz
    ├── camaras.py       cámara de juego, libre y de vitrina
    ├── vitrina.py       modelos sueltos para verlos de cerca
    ├── hud.py           texto en pantalla (FPS, ayuda)
    └── estado.py        interruptores (niebla, texturas, malla)
```

---

## 4. Si algo falla

| Problema | Solución |
|---|---|
| `instalar.bat` dice que no encuentra Python 3.12 | Haz el **Paso 1** y vuelve a abrirlo. |
| Pantalla negra o error de OpenGL al abrir | Actualiza el controlador de video: **Inicio → Configuración → Windows Update → Opciones avanzadas → Actualizaciones opcionales**, o instala *Intel Driver & Support Assistant*. |
| Va lento (menos de 60 FPS) | En el **Explorador de archivos** abre la carpeta `GrimorioDeCobre`, da clic en la **barra de direcciones** (arriba), escribe `cmd` y presiona **Enter**. En la ventana negra pega `.venv\Scripts\python.exe main.py --pantalla-completa --sin-msaa` y presiona **Enter**. |
| La ventana no cabe en la pantalla | Usa `jugar_pantalla_completa.bat`. |
