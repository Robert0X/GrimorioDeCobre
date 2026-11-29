# Grimorio de Cobre · Técnicas de graficación

Graficación · Instituto Tecnológico de Morelia

| Integrante | Número de control |
|---|---|
| José Roberto García Correa | 23121108 |
| Alvaro Jesus Cortes Valencia | 23121050 |
| Irving Alejandro Rodríguez Diaz | 25120251 |

Este documento explica qué técnicas de graficación usa el juego y en qué archivo está cada una.
Todo está hecho con **OpenGL clásico** (pipeline fijo) desde Python con PyOpenGL. No se usa ningún
motor, para que cada paso de la graficación quede a la vista en el código.

---

## 1. Ciclo de un cuadro

`main.py · Juego.dibujar()` hace esto en cada cuadro:

1. Limpia el color y la profundidad (`glClear`).
2. **Proyección:**
   - `gluPerspective`, con 60° de campo de visión vertical;
   - o `glOrtho` si se presiona **O**.
3. **Vista:** `gluLookAt` de la cámara activa (`camaras.py`).
4. **Cielo.** Es un domo centrado en la cámara que no escribe profundidad.
   - En el nivel de noche, encima se pone un panel negro translúcido.
5. **Luces.** Se colocan después de la cámara para que queden fijas en el mundo.
6. **Escenario, aprendiz, enemigos y hechizos.** Cada uno usa sus transformaciones y sus listas de
   visualización.
7. **Efectos.** Llamas, halos y manchas de luz, con mezcla aditiva.
8. **HUD 2D.** Se dibuja encima, con `glOrtho` en píxeles.

---

## 2. Modelado

- **Mallas propias** (`geometria.py · Malla`). Cada malla guarda triángulos con posición, normal,
  coordenadas de textura y color por vértice.
  - Se dibujan con **arreglos de vértices** (`glDrawArrays`): una sola llamada por malla.
- **Primitivas low-poly** hechas con código: `prisma`, `bipiramide`, `cristal`, `roca`, `caja`,
  `losa` y `cupula`. Algunas partes redondas del aprendiz son `gluSphere`.
- **Listas de visualización** (`compilar()` → `glNewList` / `glEndList`). Cada modelo se manda a la
  tarjeta una sola vez y después se dibuja con `glCallList`.
  - Es la optimización más importante, porque en Python cada llamada a OpenGL cuesta.
- **Terreno** con una función de altura `altura(x, z)` (`escenario.py`). Los cerros, los pinos y las
  antorchas se colocan sobre esa altura.

## 3. Transformaciones geométricas

| Transformación | Ejemplos en el juego | Dónde |
|---|---|---|
| **Traslación** (`glTranslatef`) | El aprendiz cambia de carril, los enemigos avanzan, la bola de fuego viaja, los pedazos caen | `personaje.py`, `partida.py` |
| **Rotación** (`glRotatef`) | Inclinación del aprendiz, piernas que caminan, bola de fuego girando, el escudo, los pedazos | `personaje.py`, `enemigos.py`, `partida.py` |
| **Escalamiento** (`glScalef`) | El escudo crece con rebote. La onda es un anillo de radio 1 escalado hasta 16 m. Los enemigos salen del portal creciendo. El gigante es el guerrero ×2.4. Al huir se encogen. | `partida.py`, `enemigos.py` |
| **Modelos jerárquicos** (`glPushMatrix` / `glPopMatrix`) | Aprendiz: cuerpo → hombro → codo → mano → grimorio. Guerreros: cadera → pierna. | `personaje.py · _brazo()`, `enemigos.py · _piernas()` |

- `glEnable(GL_NORMALIZE)` mantiene bien las normales aunque se use `glScalef`.
- Las animaciones usan curvas, no saltos:
  - **suavizado exponencial** al cambiar de carril;
  - **rebote** (`_rebote`) cuando algo aparece;
  - **suave** (`_suave`) cuando el gigante crece o cuando los enemigos se hunden al huir.

## 4. Cámaras y proyección

- Tres cámaras, cada una con `gluLookAt` (`camaras.py`):
  - **De juego.** Va detrás del aprendiz, lo sigue de lado a lado y tiembla con el rayo o cuando un
    enemigo llega a la línea.
  - **Libre.** Se gira con el mouse o las flechas, se acerca con la rueda y recorre el camino con A y D.
  - **Vitrina.** Gira alrededor de un modelo suelto para verlo de cerca.
- **Perspectiva contra ortogonal:** la tecla **O** cambia entre `gluPerspective` y `glOrtho`. En
  ortogonal la escena se ve como maqueta.
- **HUD:** otra proyección ortogonal en píxeles, con (0, 0) arriba a la izquierda (`hud.py · comenzar()`).

## 5. Iluminación y materiales

**Modelo de luz de OpenGL** (ambiente + difusa + especular), calculado en los vértices y con
sombreado de **Gouraud** (`glShadeModel(GL_SMOOTH)`).

| Luz | Tipo | Para qué |
|---|---|---|
| `GL_LIGHT0` | Direccional (w = 0) | La luna: luz principal, fría, de frente |
| `GL_LIGHT1` | Direccional | Relleno cálido desde atrás, como las antorchas |
| Ambiente global | `GL_LIGHT_MODEL_AMBIENT` | Que las sombras no queden negras |
| `GL_LIGHT2` a `GL_LIGHT5` | **Puntuales** (w = 1), **nivel 3** | La llama de la mano, la bola de fuego, el rayo, la onda y el escudo alumbran lo que tienen cerca |

**La noche (nuevo en el Avance 4).** `main.py · aplicar_iluminacion()` cambia la luz cuando empieza o
termina el nivel 3:
- baja la luna, el relleno y la luz ambiente;
- vuelve la niebla más oscura y más densa;
- prepara las cuatro luces puntuales con **atenuación cuadrática** (`GL_QUADRATIC_ATTENUATION = 0.07`),
  para que la luz se apague con la distancia al cuadrado.

En cada cuadro, `colocar_luces_hechizos()` pone esas luces donde están los hechizos
(`partida.py · luces()`). Así la bola de fuego va pintando de naranja la cantera por donde pasa, y el
rayo da un destello azul.
La tecla **L** las apaga y las prende para comparar (`estado.luces`). Las capturas
`35_noche_con_luces` y `36_noche_sin_luces` muestran el mismo instante con y sin ellas.

**Materiales:**
- `GL_COLOR_MATERIAL`: el color de cada vértice hace de material ambiente y difuso.
- La obsidiana y el cobre tienen brillo especular con `GL_SHININESS`.
- `GL_SEPARATE_SPECULAR_COLOR`: el brillo especular se suma después de la textura, para que no se
  oscurezca.
- `GL_LIGHT_MODEL_TWO_SIDE`: ilumina las dos caras de los polígonos, para que las piezas delgadas no
  se vean negras por detrás.

## 6. Texturas

- **7 texturas procedurales** (`texturas.py`): cantera, tierra, obsidiana, cobre, manta, corteza y pino.
  - Se calculan con **ruido fractal** en numpy (varias octavas de ruido suavizado), así que no se
    carga ninguna imagen.
- **Mipmaps** (`gluBuild2DMipmaps`) con filtro **trilineal** (`GL_LINEAR_MIPMAP_LINEAR`).
- Filtro **anisotrópico** de hasta 8x si la tarjeta lo soporta. Así el camino no se ve borroso a lo
  lejos.
- `GL_REPEAT` para las texturas que se repiten (la cantera del camino) y `GL_MODULATE` para mezclar
  textura con luz.
- **Texto como textura.** pygame dibuja el texto, se sube con `glTexImage2D` y se guarda para no
  repetirlo.
  - La vista de la cámara web se actualiza con `glTexSubImage2D` (`hud.py`).
- La tecla **T** apaga las texturas para comparar.

## 7. Niebla y perspectiva atmosférica

- **Niebla exponencial cuadrática** (`GL_EXP2`), del color del horizonte (`main.py · iniciar_opengl`).
  Lo lejano se funde con el cielo y da profundidad.
- Los cerros lejanos son más claros abajo y más oscuros arriba: imitan la perspectiva atmosférica
  (`escenario.py · _montanas`).
- De noche, la niebla es más oscura y densa (`NOCHE_NIEBLA`).
- La tecla **N** apaga la niebla.

## 8. Transparencia y mezcla de colores (blending)

- **Mezcla aditiva** (`glBlendFunc(GL_SRC_ALPHA, GL_ONE)`). La luz se suma a lo que ya está dibujado.
  La usan:
  - las **llamas** de las antorchas;
  - los **halos**: *billboards*, cuadros que siempre miran a la cámara (se calculan en coordenadas
    de cámara);
  - las **manchas de luz** en el piso.
- Las manchas usan `glPolygonOffset` para no parpadear con el piso (*z-fighting*).
- Las llamas bajan su brillo con la distancia usando `glBlendColor` (`efectos.py`).
- Los efectos no escriben profundidad (`glDepthMask(GL_FALSE)`), para que no se tapen entre ellos.
- **Mezcla normal** (`GL_ONE_MINUS_SRC_ALPHA`) para el HUD: paneles translúcidos y texto con sombra.

## 9. Profundidad, antialiasing y modo malla

- **Z-buffer** con `GL_DEPTH_TEST` y `GL_LEQUAL`.
- **MSAA** opcional (`GL_MULTISAMPLE`, 4x).
  - En la laptop (Intel UHD) se juega **sin MSAA**, porque con él no llegaba a 60 FPS
    (ver `docs/pruebas.md`).
- La tecla **M** dibuja la malla con `glPolygonMode(GL_LINE)`, para ver los polígonos.

## 10. Partículas y efectos de juego

- **Pedazos de obsidiana** (`partida.py · Fragmento`). Cada uno tiene posición, velocidad, gravedad,
  rebote en el camino y giro en un eje al azar.
  - Un enemigo suelta 9 a 14 pedazos; el gigante suelta 40.
- **Runas del gigante** (`enemigos.py · Gigante._extras`):
  - la que sigue late con un halo que cambia con un seno;
  - las rotas ya no se dibujan;
  - las demás quedan tenues.
- La **línea de defensa** se enciende en rojo cuando llega un enemigo.
- El **rayo** deja una quemadura de luz en el piso que dura 3 s.

## 11. Comparaciones para la presentación

`generar_capturas.bat` guarda el mismo instante con cada interruptor (capturas 24 a 36):

| Captura | Qué muestra |
|---|---|
| `24_tecnica_normal` | La escena normal |
| `25_tecnica_malla` | Tecla M: la malla |
| `26_tecnica_sin_texturas` | Tecla T: sin texturas |
| `27_tecnica_sin_niebla` | Tecla N: sin niebla |
| `28_tecnica_ortogonal` | Tecla O: proyección ortogonal |
| `29_camara_libre_vista_general` | Cámara libre |
| `30` a `34` | Vitrina: aprendiz, grimorio, portaescudo, gigante y gigante en malla |
| `35_noche_con_luces` / `36_noche_sin_luces` | Tecla L: la noche con y sin las luces de los hechizos |

## 12. Rendimiento

- Meta: **60 FPS en la laptop** (i3-1005G1, Intel UHD, 1366×768).
- Lo que lo hace posible:
  - listas de visualización y arreglos de vértices: pocas llamadas desde Python;
  - la cámara web y MediaPipe en **otro proceso** (`multiprocessing`), para que no le quiten
    tiempo al dibujo;
  - texturas de texto reutilizadas.
- Se mide con `medir_fps.bat`. Recorre las tres cámaras y guarda el promedio y el 1 % más lento en
  `rendimiento.txt`. Desde el Avance 4 mide en el nivel 3, porque tiene 4 luces más.
- Resultados reales: `docs/pruebas.md`.
