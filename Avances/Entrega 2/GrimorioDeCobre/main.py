"""Grimorio de Cobre: La defensa de Taximaroa
Avance 2 · Escenario y elementos gráficos
José Roberto García Correa · 23121108
Alvaro Jesus Cortes Valencia · 23121050
Irving Alejandro Rodríguez Diaz · 25120251
Graficación · Instituto Tecnológico de Morelia

Ejecutar:   python main.py                 (ventana)
            python main.py --pantalla-completa
            python main.py --medir         (mide los FPS 30 s y guarda rendimiento.txt)
            python main.py --capturas      (guarda capturas en la carpeta capturas/)
"""
import argparse
import datetime
import math
import os
import platform
import sys
import time
import warnings

CARPETA = os.path.dirname(os.path.abspath(__file__))


def leer_argumentos():
    p = argparse.ArgumentParser(description="Grimorio de Cobre · Avance 2")
    p.add_argument("--pantalla-completa", action="store_true", help="usar toda la pantalla")
    p.add_argument("--resolucion", default="", help="forzar tamaño, por ejemplo 1366x768")
    p.add_argument("--sin-msaa", action="store_true", help="apagar el antialiasing")
    p.add_argument("--medir", action="store_true", help="medir FPS durante 30 s y guardar rendimiento.txt")
    p.add_argument("--capturas", action="store_true", help="guardar capturas de la escena y salir")
    p.add_argument("--depurar", action="store_true", help="revisar errores de OpenGL (más lento)")
    return p.parse_args()


ARGS = leer_argumentos()

# PyOpenGL revisa errores en cada llamada; apagarlo hace el juego mucho más rápido.
import OpenGL  # noqa: E402
OpenGL.ERROR_CHECKING = ARGS.depurar
OpenGL.ERROR_LOGGING = ARGS.depurar

import pygame  # noqa: E402
from OpenGL.GL import (GL_AMBIENT, GL_AMBIENT_AND_DIFFUSE, GL_COLOR_BUFFER_BIT, GL_COLOR_MATERIAL,  # noqa: E402
                       GL_CULL_FACE, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_DIFFUSE, GL_EXP2, GL_FILL,
                       GL_FOG_COLOR, GL_FOG_DENSITY, GL_FOG_HINT, GL_FOG_MODE, GL_FRONT_AND_BACK, GL_LEQUAL,
                       GL_LIGHT0, GL_LIGHT1, GL_LIGHT_MODEL_AMBIENT, GL_LIGHT_MODEL_COLOR_CONTROL,
                       GL_LIGHT_MODEL_TWO_SIDE, GL_MODELVIEW, GL_MODULATE, GL_MULTISAMPLE, GL_NICEST,
                       GL_NORMALIZE, GL_PACK_ALIGNMENT, GL_PERSPECTIVE_CORRECTION_HINT, GL_PROJECTION,
                       GL_RENDERER, GL_RGB, GL_SEPARATE_SPECULAR_COLOR, GL_SMOOTH, GL_SPECULAR, GL_TEXTURE_2D,
                       GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_TRUE, GL_UNSIGNED_BYTE, GL_VERSION, glClear,
                       glClearColor, glColorMaterial, glDepthFunc, glDisable, glEnable, glFogf, glFogfv, glFogi,
                       glGetString, glHint, glLightModelfv, glLightModeli, glLightfv, glLoadIdentity,
                       glMatrixMode, glOrtho, glPixelStorei, glPolygonMode, glReadPixels, glShadeModel,
                       glTexEnvi, glViewport)
from OpenGL.GLU import gluPerspective  # noqa: E402

from juego import config as C  # noqa: E402
from juego import estado  # noqa: E402
from juego.camaras import CamaraJuego, CamaraLibre, CamaraVitrina  # noqa: E402
from juego.efectos import Efectos  # noqa: E402
from juego.enemigos import Enjambre, Flecha, Gigante, Guerrero, Oleada, Portaescudo  # noqa: E402
from juego.escenario import Escenario  # noqa: E402
from juego.hud import COBRE, GRIS, TEXTO, Hud  # noqa: E402
from juego.personaje import Aprendiz  # noqa: E402
from juego.vitrina import Vitrina  # noqa: E402

AYUDA = [
    ("C", "cambiar cámara (juego, libre, vitrina)"),
    ("Arrastrar mouse / flechas", "girar la cámara"),
    ("Rueda / W S", "acercar y alejar"),
    ("A D", "cámara libre: avanzar por el camino"),
    ("← →", "vitrina: modelo anterior / siguiente"),
    ("O", "proyección perspectiva / ortogonal"),
    ("N", "niebla sí / no"),
    ("T", "texturas sí / no"),
    ("M", "malla (ver los polígonos)"),
    ("F12", "guardar captura"),
    ("H", "ayuda / solo FPS / nada"),
    ("Esc", "salir"),
]


# ====================================================================== ventana y OpenGL

def crear_ventana():
    if sys.platform == "win32":
        try:                                    # evita que Windows estire la ventana (se vería borrosa)
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
    pygame.init()
    info = pygame.display.Info()
    banderas = pygame.OPENGL | pygame.DOUBLEBUF
    if ARGS.resolucion:
        tam = tuple(int(v) for v in ARGS.resolucion.lower().split("x"))
    elif ARGS.pantalla_completa:
        tam = (0, 0)
    else:
        ancho = min(C.ANCHO_MAXIMO, int(info.current_w * 0.92))
        alto = int(ancho * 9 / 16)
        if alto > info.current_h * 0.86:
            alto = int(info.current_h * 0.86)
            ancho = int(alto * 16 / 9)
        tam = (ancho, alto)
    if ARGS.pantalla_completa:
        banderas |= pygame.FULLSCREEN

    intentos = [0] if ARGS.sin_msaa else [C.MSAA, 2, 0]
    for muestras in intentos:
        pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1 if muestras else 0)
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, muestras)
        for vsync in ((0,) if ARGS.medir else (1, 0)):
            try:
                with warnings.catch_warnings(record=True) as avisos:
                    warnings.simplefilter("always")
                    pantalla = pygame.display.set_mode(tam, banderas, vsync=vsync)
                if vsync and any("vsync" in str(a.message).lower() for a in avisos):
                    vsync = 0                      # el controlador no aceptó VSync; se limita a 60 con el reloj
                pygame.display.set_caption("Grimorio de Cobre · Avance 2")
                return pantalla.get_size(), muestras, vsync
            except pygame.error:
                continue
    raise SystemExit("No se pudo crear la ventana de OpenGL. Actualiza el controlador de video.")


def iniciar_opengl(muestras):
    glEnable(GL_DEPTH_TEST)
    glDepthFunc(GL_LEQUAL)
    glShadeModel(GL_SMOOTH)
    glEnable(GL_NORMALIZE)                      # normales correctas aunque se use glScalef
    glDisable(GL_CULL_FACE)
    glHint(GL_PERSPECTIVE_CORRECTION_HINT, GL_NICEST)
    glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
    if muestras:
        glEnable(GL_MULTISAMPLE)
    # Iluminación: luna (fría, de frente) + relleno cálido (desde atrás de la cámara) + luz ambiente
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)
    glLightModeli(GL_LIGHT_MODEL_COLOR_CONTROL, GL_SEPARATE_SPECULAR_COLOR)
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (*C.LUZ_AMBIENTE, 1.0))
    glEnable(GL_LIGHT0)
    glLightfv(GL_LIGHT0, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
    glLightfv(GL_LIGHT0, GL_DIFFUSE, (*C.LUZ_LUNA, 1.0))
    glLightfv(GL_LIGHT0, GL_SPECULAR, (0.85, 0.85, 1.0, 1.0))
    glEnable(GL_LIGHT1)
    glLightfv(GL_LIGHT1, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
    glLightfv(GL_LIGHT1, GL_DIFFUSE, (*C.LUZ_RELLENO, 1.0))
    glLightfv(GL_LIGHT1, GL_SPECULAR, (0.0, 0.0, 0.0, 1.0))
    # Niebla exponencial del color del horizonte
    glFogi(GL_FOG_MODE, GL_EXP2)
    glFogfv(GL_FOG_COLOR, (*C.HORIZONTE, 1.0))
    glFogf(GL_FOG_DENSITY, C.NIEBLA_DENSIDAD)
    glHint(GL_FOG_HINT, GL_NICEST)


def proyeccion(ancho, alto, camara, ortogonal):
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    aspecto = ancho / alto
    if ortogonal:
        h = camara.distancia() * math.tan(math.radians(C.FOV / 2))   # mismo tamaño que en perspectiva
        # en ortogonal el plano cercano va "detrás" de la cámara para no cortar los cerros
        glOrtho(-h * aspecto, h * aspecto, -h, h, -300.0, C.LEJOS)
    else:
        gluPerspective(C.FOV, aspecto, C.CERCA, C.LEJOS)
    glMatrixMode(GL_MODELVIEW)


def guardar_captura(ancho, alto, nombre=None):
    carpeta = os.path.join(CARPETA, "capturas")
    os.makedirs(carpeta, exist_ok=True)
    nombre = nombre or datetime.datetime.now().strftime("captura_%Y%m%d_%H%M%S")
    glPixelStorei(GL_PACK_ALIGNMENT, 1)
    datos = glReadPixels(0, 0, ancho, alto, GL_RGB, GL_UNSIGNED_BYTE)
    if not isinstance(datos, (bytes, bytearray)):
        datos = datos.tobytes()
    imagen = pygame.image.frombytes(datos, (ancho, alto), "RGB", True)
    ruta = os.path.join(carpeta, nombre + ".png")
    pygame.image.save(imagen, ruta)
    return ruta


# ====================================================================== juego

class Juego:
    def __init__(self):
        (self.ancho, self.alto), self.msaa, self.vsync = crear_ventana()
        iniciar_opengl(self.msaa)
        self.renderer = glGetString(GL_RENDERER).decode(errors="ignore")
        self.version_gl = glGetString(GL_VERSION).decode(errors="ignore")
        print(f"OpenGL: {self.renderer} | {self.version_gl}")
        print(f"Ventana: {self.ancho}x{self.alto} | MSAA: {self.msaa}x | VSync: {'sí' if self.vsync else 'no'}")

        self.hud = Hud(self.ancho, self.alto)
        self._pantalla_carga()
        inicio = time.perf_counter()
        from juego.texturas import crear_texturas
        tex = crear_texturas()
        self.efectos = Efectos(tex)
        self.escenario = Escenario(tex)
        self.aprendiz = Aprendiz(tex)
        self.modelos = {"guerrero": Guerrero(tex), "flecha": Flecha(tex), "portaescudo": Portaescudo(tex),
                        "enjambre": Enjambre(tex), "gigante": Gigante(tex)}
        self.oleada = Oleada(self.modelos)
        self.vitrina = Vitrina(self.escenario, self.aprendiz, self.modelos)
        print(f"Escena lista en {time.perf_counter() - inicio:.1f} s")

        self.camaras = [CamaraJuego(), CamaraLibre(), CamaraVitrina()]
        self.modo = 0
        self.ortogonal = False
        self.capturar = False
        self.mensaje, self.mensaje_hasta = "", 0.0
        self.t0 = time.perf_counter()

    @property
    def camara(self):
        return self.camaras[self.modo]

    def _pantalla_carga(self):
        glClearColor(*C.CIELO_MEDIO, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.hud.comenzar()
        self.hud.texto("GRIMORIO DE COBRE", self.ancho / 2, self.alto * 0.42, self.hud.f_titulo, COBRE, "centro")
        self.hud.texto("Forjando el escenario...", self.ancho / 2, self.alto * 0.56, self.hud.f_sub, GRIS, "centro")
        self.hud.terminar()
        pygame.display.flip()

    # ------------------------------------------------------------ modos
    def cambiar_modo(self, modo):
        self.modo = modo % len(self.camaras)
        if self.modo == 2:
            self.camara.encuadrar(self.vitrina.actual[3])

    def avisar(self, texto, t):
        self.mensaje, self.mensaje_hasta = texto, t + 1.8

    def manejar_evento(self, e, t):
        if e.type == pygame.QUIT:
            return False
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                return False
            if e.key == pygame.K_c:
                self.cambiar_modo(self.modo + 1)
            elif e.key == pygame.K_o:
                self.ortogonal = not self.ortogonal
                self.avisar("Proyección ortogonal" if self.ortogonal else "Proyección en perspectiva", t)
            elif e.key == pygame.K_n:
                estado.niebla = not estado.niebla
                self.avisar("Niebla: " + ("sí" if estado.niebla else "no"), t)
            elif e.key == pygame.K_t:
                estado.texturas = not estado.texturas
                self.avisar("Texturas: " + ("sí" if estado.texturas else "no"), t)
            elif e.key == pygame.K_m:
                estado.malla = not estado.malla
                self.avisar("Malla: " + ("sí" if estado.malla else "no"), t)
            elif e.key == pygame.K_h:
                self.hud.nivel = (self.hud.nivel + 1) % 3
            elif e.key == pygame.K_F12:
                self.capturar = True
            elif self.modo == 2 and e.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.vitrina.cambiar(1 if e.key == pygame.K_RIGHT else -1)
                self.camara.encuadrar(self.vitrina.actual[3])
        self.camara.evento(e)
        return True

    def actualizar(self, dt, t):
        teclas = pygame.key.get_pressed()
        self.camara.actualizar(dt, t, teclas)
        if self.modo == 2:
            self.vitrina.actualizar(dt, girando=not self.camara.arrastrando)

    # ------------------------------------------------------------ dibujo
    def dibujar(self, t, titulo=True):
        glViewport(0, 0, self.ancho, self.alto)
        glClearColor(*C.HORIZONTE, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        proyeccion(self.ancho, self.alto, self.camara, self.ortogonal)
        glLoadIdentity()
        self.camara.aplicar()                      # gluLookAt
        self.efectos.iniciar_cuadro(self.camara.ojo)

        if not self.ortogonal:                     # en ortogonal se ve como maqueta, sin cielo
            self.escenario.dibujar_cielo(self.camara.ojo)
        self.escenario.colocar_luces()
        if estado.texturas:
            glEnable(GL_TEXTURE_2D)
        else:
            glDisable(GL_TEXTURE_2D)
        estado.modo_poligonos()
        if self.modo == 2:
            self.vitrina.dibujar(t, self.efectos)
        else:
            self.escenario.dibujar(t, self.efectos)
            self.aprendiz.dibujar(t, self.efectos)
            self.oleada.dibujar(t, self.efectos)
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
        self.efectos.dibujar(estado.niebla)
        self.dibujar_hud(t, titulo)

    def dibujar_hud(self, t, titulo):
        h = self.hud
        h.comenzar()
        margen = 16
        if h.nivel >= 1:
            y = margen
            if h.fps_texto:                       # en las capturas automáticas no se inventa un número de FPS
                y += h.texto(h.fps_texto, margen, y, h.f_media)
            proy = "ortogonal" if self.ortogonal else "perspectiva"
            h.texto(f"{self.camara.nombre} · {proy}", margen, y + 2, h.f_chica, GRIS)
            if h.nivel == 1:
                h.texto("H: ayuda", self.ancho - margen, margen, h.f_chica, GRIS, "der")
        if h.nivel == 2:
            alto_linea = h.f_chica.get_linesize() + 2
            col_tecla = max(h.f_chica.size(tecla)[0] for tecla, _ in AYUDA) + 22   # se mide el texto más largo
            col_accion = max(h.f_chica.size(accion)[0] for _, accion in AYUDA)
            w, alto_panel = 14 + col_tecla + col_accion + 18, alto_linea * (len(AYUDA) + 1) + 20
            x0, y0 = self.ancho - w - margen, margen
            h.panel(x0, y0, w, alto_panel)
            y = y0 + 10
            h.texto("Controles", x0 + 14, y, h.f_media, COBRE, sombra=False)
            y += alto_linea + 2
            for tecla, accion in AYUDA:
                h.texto(tecla, x0 + 14, y, h.f_chica, TEXTO, sombra=False)
                h.texto(accion, x0 + 14 + col_tecla, y, h.f_chica, GRIS, sombra=False)
                y += alto_linea
        if self.modo == 2 and h.nivel >= 1:
            nombre, descripcion = self.vitrina.actual[0], self.vitrina.actual[1]
            base = self.alto - margen * 2
            h.texto(descripcion, self.ancho / 2, base - h.f_sub.get_linesize(), h.f_sub, GRIS, "centro")
            h.texto(f"‹  {nombre}  ›", self.ancho / 2, base - h.f_sub.get_linesize() - h.f_nombre.get_linesize(),
                    h.f_nombre, COBRE, "centro")
        if t < self.mensaje_hasta:
            h.texto(self.mensaje, self.ancho / 2, self.alto * 0.12, h.f_media, TEXTO, "centro",
                    alfa=min(1.0, (self.mensaje_hasta - t) * 2))
        if titulo and t < 5.5:
            alfa = min(1.0, t * 2.0, (5.5 - t) / 1.2)
            h.texto("GRIMORIO DE COBRE", self.ancho / 2, self.alto * 0.30, h.f_titulo, COBRE, "centro", alfa)
            h.texto("La defensa de Taximaroa", self.ancho / 2, self.alto * 0.30 + h.f_titulo.get_linesize(),
                    h.f_sub, TEXTO, "centro", alfa)
            h.texto(C.SUBTITULO, self.ancho / 2, self.alto * 0.30 + h.f_titulo.get_linesize() + h.f_sub.get_linesize() * 1.4,
                    h.f_chica, GRIS, "centro", alfa)
        h.terminar()

    # ------------------------------------------------------------ ciclo principal
    def correr(self):
        reloj = pygame.time.Clock()
        corriendo = True
        while corriendo:
            dt = min(reloj.tick(C.FPS_MAXIMO) / 1000.0, 0.1)
            t = time.perf_counter() - self.t0
            for e in pygame.event.get():
                corriendo = self.manejar_evento(e, t) and corriendo
            self.actualizar(dt, t)
            self.hud.registrar(dt)
            self.dibujar(t)
            if self.capturar:
                ruta = guardar_captura(self.ancho, self.alto)
                self.avisar("Captura guardada: " + os.path.relpath(ruta, CARPETA), t)
                self.capturar = False
            pygame.display.flip()
        pygame.quit()

    # ------------------------------------------------------------ medición de rendimiento
    def medir(self, duracion=30.0):
        """Recorre las tres cámaras sin límite de FPS y guarda los resultados en rendimiento.txt."""
        reloj = pygame.time.Clock()
        tiempos = {0: [], 1: [], 2: []}
        inicio = time.perf_counter()
        ultimo = inicio
        self.hud.nivel = 1
        while True:
            ahora = time.perf_counter()
            dt, ultimo = ahora - ultimo, ahora
            t = ahora - inicio
            if t >= duracion:
                break
            for e in pygame.event.get():
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                    return
            modo = min(int(t / (duracion / 3)), 2)
            if modo != self.modo:
                self.cambiar_modo(modo)
            if modo == 1:
                self.camara.girar(25 * dt, 0)
            if modo == 2 and int(t * 0.8) != int((t - dt) * 0.8):
                self.vitrina.cambiar(1)
                self.camara.encuadrar(self.vitrina.actual[3])
            self.actualizar(dt, t)
            self.hud.registrar(dt)
            self.dibujar(t, titulo=False)
            pygame.display.flip()
            if t > 1.0:                               # el primer segundo no cuenta (calentamiento)
                tiempos[modo].append(dt)
            reloj.tick(0)

        todos = sorted(tiempos[0] + tiempos[1] + tiempos[2])
        if not todos:
            return
        promedio = len(todos) / sum(todos)
        bajos = todos[int(len(todos) * 0.99):] or todos[-1:]
        fps_bajos = len(bajos) / sum(bajos)
        nombres = ["Cámara de juego", "Cámara libre", "Vitrina"]
        lineas = [
            "Grimorio de Cobre · Avance 2 · Medición de rendimiento",
            f"Fecha: {datetime.datetime.now():%d/%m/%Y %H:%M}",
            f"Tarjeta de video: {self.renderer}",
            f"OpenGL: {self.version_gl}",
            f"Python {platform.python_version()} · pygame {pygame.version.ver} · {platform.system()} {platform.release()}",
            f"Resolución: {self.ancho} x {self.alto} · MSAA {self.msaa}x · sin límite de FPS (VSync apagado)",
            f"Duración: {duracion:.0f} s · cuadros medidos: {len(todos)}",
            "",
            f"FPS promedio:          {promedio:7.1f}",
            f"FPS del 1% más lento:  {fps_bajos:7.1f}",
            f"FPS mínimo:            {1.0 / todos[-1]:7.1f}",
            f"Tiempo por cuadro:     {1000.0 / promedio:7.2f} ms",
            "",
        ]
        for modo in range(3):
            if tiempos[modo]:
                lineas.append(f"{nombres[modo]:<17} {len(tiempos[modo]) / sum(tiempos[modo]):7.1f} FPS")
        lineas += ["", "Meta: 60 FPS en la laptop de la presentación.",
                   "Resultado: " + ("CUMPLE" if fps_bajos >= 55 else "NO CUMPLE: probar con --sin-msaa")]
        ruta = os.path.join(CARPETA, "rendimiento.txt")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas) + "\n")
        print("\n".join(lineas))
        print(f"\nGuardado en {ruta}")

    # ------------------------------------------------------------ capturas automáticas
    def capturas(self):
        """Toma las mismas capturas siempre (para la evidencia del avance)."""
        self.hud.nivel = 0
        libre, vitrina = self.camaras[1], self.camaras[2]

        def juego():
            self.cambiar_modo(0)

        def libre_en(objetivo, giro, inclinacion, distancia):
            def ajustar():
                self.cambiar_modo(1)
                libre.objetivo, libre.giro, libre.inclinacion, libre.dist = list(objetivo), giro, inclinacion, distancia
                libre._calcular()
            return ajustar

        def modelo(indice, giro=None, dist=None):
            def ajustar():
                self.cambiar_modo(2)
                self.vitrina.indice = indice
                self.vitrina.giro = self.vitrina.actual[4] if giro is None else giro
                vitrina.encuadrar(self.vitrina.actual[3])
                if dist:
                    vitrina.dist = dist
                    vitrina._calcular()
            return ajustar

        tomas = [
            ("01_escena_camara_de_juego", juego, {}),
            ("02_escena_vista_lateral", libre_en((0, 1.5, -14), 18, 20, 24), {}),
            ("03_escena_vista_aerea", libre_en((0, 0, -55), 18, 42, 78), {}),
            ("04_portal_de_obsidiana", libre_en((0, 6, -112), 12, 8, 34), {}),
            ("05_linea_de_defensa", libre_en((0, 1.2, -2.5), 145, 18, 9), {}),
            ("06_aprendiz_frente", modelo(0, 200), {}),
            ("07_aprendiz_espalda", modelo(0, 25), {}),
            ("08_grimorio", modelo(1, 15), {}),
            ("09_guerrero", modelo(2, 25), {}),
            ("10_flecha", modelo(3, 60), {}),
            ("11_portaescudo", modelo(4, 25), {}),
            ("12_enjambre", modelo(5, 0), {}),
            ("13_gigante", modelo(6, 20), {}),
            ("14_antorcha", modelo(7, 0), {}),
            ("15_malla_poligonos", juego, {"malla": True}),
            ("16_sin_niebla", juego, {"niebla": False}),
            ("17_sin_texturas", juego, {"texturas": False}),
            ("18_proyeccion_ortogonal", libre_en((0, 0, -36), 35, 35, 40), {"ortogonal": True}),
            ("19_con_ayuda", juego, {"hud": 2}),
        ]
        guardadas = []
        for nombre, ajustar, extra in tomas:
            ajustar()
            estado.malla = extra.get("malla", False)
            estado.niebla = extra.get("niebla", True)
            estado.texturas = extra.get("texturas", True)
            self.ortogonal = extra.get("ortogonal", False)
            self.hud.nivel = extra.get("hud", 0)
            self.hud.fps_texto = ""                 # los FPS reales se ven al jugar o con medir_fps.bat
            t = 6.3
            self.actualizar(0.0, t)
            for _ in range(2):                     # dos veces: la primera calienta las texturas del texto
                self.dibujar(t, titulo=False)
            guardadas.append(guardar_captura(self.ancho, self.alto, nombre))
            pygame.display.flip()
            pygame.event.pump()
        print(f"{len(guardadas)} capturas guardadas en {os.path.join(CARPETA, 'capturas')}")


def main():
    juego = Juego()
    if ARGS.medir:
        juego.medir()
    elif ARGS.capturas:
        juego.capturas()
    else:
        juego.correr()
        return
    pygame.quit()


if __name__ == "__main__":
    main()
