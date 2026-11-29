"""Grimorio de Cobre: La defensa de Taximaroa
Entrega final
José Roberto García Correa · 23121108
Alvaro Jesus Cortes Valencia · 23121050
Irving Alejandro Rodríguez Diaz · 25120251
Graficación · Instituto Tecnológico de Morelia

Ejecutar:   python main.py                 (ventana)
            python main.py --pantalla-completa
            python main.py --sin-camara    (solo teclado)
            python main.py --demo          (juega solo: piloto automático)
            python main.py --medir         (mide los FPS 30 s y guarda rendimiento.txt)
            python main.py --capturas      (guarda capturas en la carpeta capturas/)
            python main.py --probar        (recorre todo el juego solo y revisa que funcione)
            python main.py --nivel 3       (para presentar: empieza directo en la noche)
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
    p = argparse.ArgumentParser(description="Grimorio de Cobre · Entrega final")
    p.add_argument("--pantalla-completa", action="store_true", help="usar toda la pantalla")
    p.add_argument("--resolucion", default="", help="forzar tamaño, por ejemplo 1366x768")
    p.add_argument("--sin-msaa", action="store_true", help="apagar el antialiasing")
    p.add_argument("--medir", action="store_true", help="medir FPS durante 30 s y guardar rendimiento.txt")
    p.add_argument("--capturas", action="store_true", help="guardar capturas de la escena y salir")
    p.add_argument("--sin-camara", action="store_true", help="no usar la cámara (solo teclado)")
    p.add_argument("--camara", type=int, default=0, help="número de cámara si hay más de una (0, 1, ...)")
    p.add_argument("--demo", action="store_true", help="el juego se juega solo (piloto automático)")
    p.add_argument("--nivel", type=int, choices=(1, 2, 3, 4), default=None,
                   help="para presentar: empieza directo en un nivel (3 = la noche, 4 = el gigante)")
    p.add_argument("--probar", action="store_true",
                   help="prueba automática: recorre menú, tutorial, los 4 niveles, una derrota y la victoria")
    p.add_argument("--depurar", action="store_true", help="revisar errores de OpenGL (más lento)")
    return p.parse_args()


ARGS = leer_argumentos()
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

# PyOpenGL revisa errores en cada llamada; apagarlo hace el juego mucho más rápido.
import OpenGL  # noqa: E402
OpenGL.ERROR_CHECKING = ARGS.depurar
OpenGL.ERROR_LOGGING = ARGS.depurar

import pygame  # noqa: E402
from OpenGL.GL import (GL_AMBIENT, GL_AMBIENT_AND_DIFFUSE, GL_COLOR_BUFFER_BIT, GL_COLOR_MATERIAL,  # noqa: E402
                       GL_CULL_FACE, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_DIFFUSE, GL_EXP2, GL_FILL,
                       GL_FOG_COLOR, GL_FOG_DENSITY, GL_FOG_HINT, GL_FOG_MODE, GL_FRONT_AND_BACK, GL_LEQUAL,
                       GL_LIGHT0, GL_LIGHT1, GL_LIGHT2, GL_LIGHT_MODEL_AMBIENT, GL_LIGHT_MODEL_COLOR_CONTROL,
                       GL_CONSTANT_ATTENUATION, GL_LINEAR_ATTENUATION, GL_POSITION, GL_QUADRATIC_ATTENUATION,
                       GL_LIGHT_MODEL_TWO_SIDE, GL_MODELVIEW, GL_MODULATE, GL_MULTISAMPLE, GL_NICEST,
                       GL_NORMALIZE, GL_PACK_ALIGNMENT, GL_PERSPECTIVE_CORRECTION_HINT, GL_PROJECTION,
                       GL_RENDERER, GL_RGB, GL_SEPARATE_SPECULAR_COLOR, GL_SMOOTH, GL_SPECULAR, GL_TEXTURE_2D,
                       GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_TRUE, GL_UNSIGNED_BYTE, GL_VERSION, glClear,
                       glClearColor, glColorMaterial, glDepthFunc, glDisable, glEnable, glFogf, glFogfv, glFogi,
                       glGetString, glHint, glIsEnabled, glLightModelfv, glLightModeli, glLightf, glLightfv, glLoadIdentity,
                       glMatrixMode, glOrtho, glPixelStorei, glPolygonMode, glReadPixels, glShadeModel,
                       glTexEnvi, glViewport)
from OpenGL.GLU import gluPerspective  # noqa: E402

from juego import config as C  # noqa: E402
from juego import estado  # noqa: E402
from juego.camaras import CamaraJuego, CamaraLibre, CamaraVitrina  # noqa: E402
from juego.efectos import Efectos  # noqa: E402
from juego.camara_mano import ANCHO_VISTA, ALTO_VISTA, ControlMano  # noqa: E402
from juego.enemigos import Enjambre, Flecha, Gigante, Guerrero, Portaescudo  # noqa: E402
from juego.gestos import CONEXIONES, NOMBRE_GESTO, UMBRAL  # noqa: E402
from juego.niveles import USO_HECHIZO  # noqa: E402
from juego.partida import Autopiloto, Escudo, Fuego, Partida, Rayo  # noqa: E402
from juego.escenario import Escenario  # noqa: E402
from juego.hud import COBRE, GRIS, TEXTO, Hud  # noqa: E402
from juego.personaje import Aprendiz  # noqa: E402
from juego.vitrina import Vitrina  # noqa: E402

TECLAS_HECHIZO = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3,
                  pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2, pygame.K_KP4: 3}

AYUDA = [
    ("← → / A D", "cambiar de carril"),
    ("1 2 3 4", "fuego, escudo, rayo, onda"),
    ("Mano", "moverla = carril · índice, puño, V, palma"),
    ("Enter / palma", "aceptar (menú y pantallas)"),
    ("G", "control con la mano sí / no"),
    ("K", "calibrar los gestos (en el menú)"),
    ("P / R", "pausa / reiniciar el nivel"),
    ("C", "cambiar cámara (juego, libre, vitrina)"),
    ("Mouse / flechas", "cámara libre: girar"),
    ("Rueda / W S", "cámara libre: acercar y alejar"),
    ("A D", "cámara libre: recorrer el camino"),
    ("← →", "vitrina: modelo anterior / siguiente"),
    ("O", "proyección perspectiva / ortogonal"),
    ("N", "niebla sí / no"),
    ("T", "texturas sí / no"),
    ("M", "malla (ver los polígonos)"),
    ("L", "luces de los hechizos de noche sí / no"),
    ("F12", "guardar captura"),
    ("H", "ayuda / solo FPS / nada"),
    ("Esc", "volver al menú · en el menú: salir"),
]

ARCHIVO_RECORD = os.path.join(CARPETA, "record.txt")


def leer_record():
    try:
        with open(ARCHIVO_RECORD, encoding="utf-8") as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def guardar_record(puntos):
    try:
        with open(ARCHIVO_RECORD, "w", encoding="utf-8") as f:
            f.write(str(int(puntos)))
    except OSError:
        pass


def aplicar_iluminacion(noche):
    """Día normal (luna + relleno) o la noche del nivel 3: casi sin luna y niebla oscura."""
    luna, relleno, ambiente, horizonte, densidad = (
        (C.NOCHE_LUNA, C.NOCHE_RELLENO, C.NOCHE_AMBIENTE, C.NOCHE_HORIZONTE, C.NOCHE_NIEBLA) if noche else
        (C.LUZ_LUNA, C.LUZ_RELLENO, C.LUZ_AMBIENTE, C.HORIZONTE, C.NIEBLA_DENSIDAD))
    glLightfv(GL_LIGHT0, GL_DIFFUSE, (*luna, 1.0))
    glLightfv(GL_LIGHT1, GL_DIFFUSE, (*relleno, 1.0))
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (*ambiente, 1.0))
    glFogfv(GL_FOG_COLOR, (*horizonte, 1.0))
    glFogf(GL_FOG_DENSITY, densidad)
    for i in range(4):                          # luces puntuales de los hechizos (GL_LIGHT2 a GL_LIGHT5)
        luz = GL_LIGHT2 + i
        glDisable(luz)
        glLightfv(luz, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
        glLightfv(luz, GL_SPECULAR, (0.0, 0.0, 0.0, 1.0))
        glLightf(luz, GL_CONSTANT_ATTENUATION, 1.0)
        glLightf(luz, GL_LINEAR_ATTENUATION, 0.0)
        glLightf(luz, GL_QUADRATIC_ATTENUATION, 0.07)    # la luz se apaga con la distancia al cuadrado


def colocar_luces_hechizos(luces):
    """Se llama después de la cámara: cada luz queda en la posición del hechizo en el mundo (w = 1)."""
    for i in range(4):
        luz = GL_LIGHT2 + i
        if i < len(luces):
            x, y, z, color, k = luces[i]
            glEnable(luz)
            glLightfv(luz, GL_POSITION, (x, y, z, 1.0))
            glLightfv(luz, GL_DIFFUSE, (color[0] * k, color[1] * k, color[2] * k, 1.0))
        else:
            glDisable(luz)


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
                pygame.display.set_caption("Grimorio de Cobre")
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
        self.partida = Partida(self.aprendiz, self.modelos, tex)
        self.escenario.realce = self.partida.realce_antorcha
        self.vitrina = Vitrina(self.escenario, self.aprendiz, self.modelos)
        print(f"Escena lista en {time.perf_counter() - inicio:.1f} s")
        self.autopiloto = Autopiloto(punteria=0.95) if ARGS.demo else None
        self.pausa = False
        self.fase, self.t_fase = "menu", 0.0          # menu, tutorial, calibrar, intro, jugando, superado, derrota, victoria
        self.record = leer_record()
        self.nuevo_record = False
        self.tutorial_paso, self.cambios_carril, self._carril_tutorial = 0, 0, 0
        self.calib = None
        self.palma_soltada = True
        self.noche = False
        self.partida.iniciar_nivel(0, practica=True)  # fondo tranquilo para el menú
        self.mano = ControlMano(ARGS.camara)
        self._carril_mano = None
        if not (ARGS.sin_camara or ARGS.medir or ARGS.capturas or ARGS.probar):
            self.mano.iniciar()                    # arranca en segundo plano; el juego no lo espera

        self.camaras = [CamaraJuego(), CamaraLibre(), CamaraVitrina()]
        self.modo = 0
        self.ortogonal = False
        self.capturar = False
        self.mensaje, self.mensaje_hasta, self.mensaje_color = "", 0.0, TEXTO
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

    def avisar(self, texto, t, color=TEXTO):
        self.mensaje, self.mensaje_hasta, self.mensaje_color = texto, t + 1.8, color

    # ------------------------------------------------------------ fases del juego (Avance 4)
    def ir_a(self, fase, t):
        self.fase, self.t_fase = fase, t
        self.pausa = False
        self.palma_soltada = False                    # para pasar otra pantalla hay que volver a abrir la mano
        self.mensaje_hasta = 0.0
        if fase in ("menu", "intro", "superado", "derrota", "victoria", "calibrar"):
            self.cambiar_modo(0)

    def aceptar(self, t):
        """Enter, Espacio o la palma: avanza a la siguiente pantalla."""
        p = self.partida
        if self.fase == "menu":
            p.iniciar_nivel(0, practica=True)
            self.tutorial_paso, self.cambios_carril, self._carril_tutorial = 0, 0, p.aprendiz.carril
            self.ir_a("tutorial", t)
        elif self.fase == "tutorial":
            p.reiniciar()                             # partida nueva: 5 vidas, 0 puntos, nivel 1
            self.nuevo_record = False
            self.ir_a("intro", t)
        elif self.fase == "intro":
            self.ir_a("jugando", t)
        elif self.fase == "superado":
            p.siguiente_nivel()
            self.ir_a("intro", t)
        elif self.fase == "derrota":
            p.reintentar_nivel()
            self.ir_a("intro", t)
        elif self.fase == "victoria":
            p.iniciar_nivel(0, practica=True)
            self.ir_a("menu", t)
        elif self.fase == "calibrar" and self.calib and self.calib["paso"] == 2:
            self.ir_a("menu", t)

    def empezar_en_nivel(self, numero, t=0.0):
        """Para presentar (--nivel): entra directo a la portada de un nivel, con 5 vidas y 0 puntos.
        Así se puede mostrar la noche o el gigante sin jugar los niveles anteriores."""
        self.partida.reiniciar()
        self.partida.iniciar_nivel(numero - 1)
        self.ir_a("intro", t)

    def volver(self, t):
        """Esc: al menú; en el menú, salir."""
        if self.fase == "menu":
            return False
        self.partida.iniciar_nivel(0, practica=True)
        self.ir_a("menu", t)
        return True

    def iniciar_calibracion(self, t):
        self.calib = {"paso": 0, "indice": [], "v": [], "umbral": None, "aviso": "", "saltar": 0}
        self.mano.razones_nuevas.clear()
        if not self.mano.activo:
            self.mano.iniciar()
        self.ir_a("calibrar", t)

    def _calibrar(self):
        """Toma la razón del dedo medio con el índice (medio doblado) y con la V (medio estirado);
        el umbral queda a la mitad. Así se separan los dos gestos con la mano de quien juega."""
        c, m = self.calib, self.mano
        nuevas, m.razones_nuevas[:] = list(m.razones_nuevas), []
        if c["paso"] >= 2:
            return
        lista = c["indice"] if c["paso"] == 0 else c["v"]
        for r in nuevas:
            if c["saltar"] > 0:                                  # tiempo para cambiar de gesto
                c["saltar"] -= 1
            elif r[0] > 1.2 and r[2] < 1.05 and r[3] < 1.05:    # índice arriba, anular y meñique doblados
                lista.append(r[1])
        if len(lista) >= 25:
            if c["paso"] == 0:
                c["paso"], c["saltar"] = 1, 20                   # ~1.3 s a 15 fps para pasar a la V
            else:
                mi = sorted(c["indice"])[len(c["indice"]) // 2]
                mv = sorted(c["v"])[len(c["v"]) // 2]
                umbral = max(0.95, min(1.5, (mi + mv) / 2))
                c["umbral"], c["paso"] = umbral, 2
                c["aviso"] = ("" if mv - mi > 0.15 else
                              "Poca diferencia entre los dos gestos: separa más los dedos en la V.")
                m.guardar_calibracion(umbral, {"medio_con_indice": round(mi, 3), "medio_con_V": round(mv, 3)})

    def manejar_evento(self, e, t):
        if e.type == pygame.QUIT:
            return False
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                return self.volver(t)
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and self.fase != "jugando":
                self.aceptar(t)
                return True
            if self.fase == "menu" and e.key == pygame.K_k:
                self.iniciar_calibracion(t)
                return True
            if self.fase not in ("jugando", "tutorial") and e.key not in (pygame.K_g, pygame.K_h, pygame.K_F12):
                return True                       # en las pantallas solo sirven Enter, Esc, G, H y F12
            if self.modo == 0 and e.key in (pygame.K_LEFT, pygame.K_a):
                self.partida.mover(-1)
            elif self.modo == 0 and e.key in (pygame.K_RIGHT, pygame.K_d):
                self.partida.mover(1)
            elif self.modo != 2 and e.key in TECLAS_HECHIZO:
                self.partida.lanzar(TECLAS_HECHIZO[e.key])
            elif e.key == pygame.K_g:
                self.mano.alternar()
                self.avisar("Control con la mano: " + ("sí" if self.mano.activo else "no"), t)
            elif e.key == pygame.K_p:
                self.pausa = not self.pausa
            elif e.key == pygame.K_r and self.fase == "jugando":
                self.partida.reintentar_nivel()
                self.ir_a("intro", t)
            elif e.key == pygame.K_c:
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
            elif e.key == pygame.K_l:
                estado.luces = not estado.luces
                self.avisar("Luces de los hechizos: " + ("sí" if estado.luces else "no")
                            + ("" if self.noche else " (se ven en el nivel 3, de noche)"), t)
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
        p = self.partida
        carril, hechizo = self.mano.leer(t)
        if self.mano.gesto != "palma":
            self.palma_soltada = True
        en_juego = self.fase in ("jugando", "tutorial")
        if self.fase == "tutorial" and self.tutorial_paso == 2 and hechizo == 3 and self.palma_soltada:
            self.aceptar(t)                           # al final del tutorial la palma también empieza la partida
        elif en_juego and self.modo != 2 and not self.pausa:
            if carril is not None and carril != self._carril_mano:     # la mano cambió de franja
                p.ir_a(carril)
            if hechizo is not None and not p.lanzar(hechizo) and p.ultimo_rechazo == "espera":
                self.mano.estabilizador.fallo()       # seguía en espera: se reintenta en el siguiente cuadro
        elif hechizo == 3 and self.palma_soltada and self.fase != "calibrar":
            self.aceptar(t)                           # la palma abierta funciona como Enter en las pantallas
        self._carril_mano = carril

        if self.autopiloto:                           # modo demo: juega solo y pasa las pantallas
            if self.fase == "jugando" and self.modo != 2:
                self.autopiloto.actualizar(dt, p)
            elif self.fase in ("menu", "tutorial", "intro", "superado", "derrota", "victoria") and t - self.t_fase > 2.5:
                if self.fase == "menu":
                    p.reiniciar()
                    self.ir_a("intro", t)
                else:
                    self.aceptar(t)

        if self.fase in ("jugando", "tutorial", "superado", "derrota", "victoria"):
            if not self.pausa and self.modo != 2:
                p.actualizar(dt)
        else:
            p.aprendiz.actualizar(dt)                 # en el menú y la portada del nivel solo respira

        if self.fase == "tutorial":
            if p.aprendiz.carril != self._carril_tutorial:
                self.cambios_carril += 1
                self._carril_tutorial = p.aprendiz.carril
            if self.tutorial_paso == 0 and self.cambios_carril >= 2:
                self.tutorial_paso = 1
            elif self.tutorial_paso == 1 and p.rotos >= 1:
                self.tutorial_paso = 2
        elif self.fase == "jugando" and p.estado != "jugando":
            if p.estado in ("derrota", "victoria") and p.puntos > self.record:
                self.record, self.nuevo_record = p.puntos, True
                if not (ARGS.demo or ARGS.medir or ARGS.capturas or ARGS.probar or ARGS.nivel):
                    guardar_record(p.puntos)          # el piloto automático no cuenta como récord
            self.ir_a(p.estado, t)
        elif self.fase == "calibrar":
            self._calibrar()

        self._sincronizar(t)
        teclas = pygame.key.get_pressed()
        self.camara.actualizar(dt, t, teclas)
        if self.modo == 2:
            self.vitrina.actualizar(dt, girando=not self.camara.arrastrando)

    def _sincronizar(self, t):
        """Mensajes de la partida al HUD, luz de día o de noche y la cámara que sigue al aprendiz."""
        p = self.partida
        for texto, color in p.eventos:
            self.avisar(texto, t, color)
        p.eventos.clear()
        noche = p.nivel["noche"] and not p.practica and self.fase != "menu"
        if noche != self.noche:
            self.noche = noche
            aplicar_iluminacion(noche)
        self.escenario.destello = p.destello_linea
        self.camaras[0].seguir_x = self.aprendiz.x
        self.camaras[0].temblor = p.temblor

    # ------------------------------------------------------------ dibujo
    def dibujar(self, t):
        glViewport(0, 0, self.ancho, self.alto)
        glClearColor(*(C.NOCHE_HORIZONTE if self.noche else C.HORIZONTE), 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        proyeccion(self.ancho, self.alto, self.camara, self.ortogonal)
        glLoadIdentity()
        self.camara.aplicar()                      # gluLookAt
        self.efectos.iniciar_cuadro(self.camara.ojo)

        if not self.ortogonal:                     # en ortogonal se ve como maqueta, sin cielo
            self.escenario.dibujar_cielo(self.camara.ojo)
            if self.noche and self.modo != 2:      # de noche el cielo y los cerros lejanos se oscurecen
                self.hud.comenzar()
                self.hud.panel(0, 0, self.ancho, self.alto, 0.62, (0.0, 0.0, 0.01))
                self.hud.terminar()
        self.escenario.colocar_luces()
        colocar_luces_hechizos(self.partida.luces(t) if (self.noche and self.modo != 2 and estado.luces) else [])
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
            self.partida.dibujar(t, self.efectos)
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
        self.efectos.dibujar(estado.niebla)
        self.dibujar_hud(t)

    def dibujar_hud(self, t):
        h = self.hud
        h.comenzar()
        margen = 16
        e = self.alto / 720.0
        f = self.fase
        if h.nivel >= 1:                              # abajo a la izquierda: FPS, cámara y ayuda
            y = self.alto - margen - h.f_chica.get_linesize()
            proy = "ortogonal" if self.ortogonal else "perspectiva"
            h.texto(f"{self.camara.nombre} · {proy} · H: ayuda", margen, y, h.f_chica, GRIS)
            if h.fps_texto:                           # en las capturas automáticas no se inventa un número de FPS
                h.texto(h.fps_texto, margen, y - h.f_chica.get_linesize(), h.f_chica, GRIS)
        if self.modo == 2 and h.nivel >= 1:
            nombre, descripcion = self.vitrina.actual[0], self.vitrina.actual[1]
            base = self.alto - margen * 2 - h.f_chica.get_linesize() * 2
            h.texto(descripcion, self.ancho / 2, base - h.f_sub.get_linesize(), h.f_sub, GRIS, "centro")
            h.texto(f"‹  {nombre}  ›", self.ancho / 2, base - h.f_sub.get_linesize() - h.f_nombre.get_linesize(),
                    h.f_nombre, COBRE, "centro")
        else:
            if f in ("jugando", "superado", "derrota", "victoria", "intro") and h.nivel >= 1:
                self._marcador(h, margen, e, t)
            if f in ("jugando", "tutorial", "intro", "superado", "derrota") and h.nivel >= 1:
                self._barra_hechizos(h, margen)
            if h.nivel >= 1 or f == "calibrar":
                self._vista_mano(h, margen)
            pantallas = {"menu": self._pantalla_menu, "tutorial": self._pantalla_tutorial,
                         "intro": self._pantalla_intro, "superado": self._pantalla_superado,
                         "derrota": self._pantalla_derrota, "victoria": self._pantalla_victoria,
                         "calibrar": self._pantalla_calibrar}
            if f in pantallas:
                pantallas[f](h, e, t)
        if self.pausa:
            h.panel(0, 0, self.ancho, self.alto, 0.35)
            h.texto("PAUSA", self.ancho / 2, self.alto * 0.40, h.f_titulo, COBRE, "centro")
            h.texto("P para seguir · Esc para ir al menú", self.ancho / 2,
                    self.alto * 0.40 + h.f_titulo.get_linesize(), h.f_sub, TEXTO, "centro")
        if h.nivel == 2:
            self._panel_ayuda(h, margen)
        if t < self.mensaje_hasta and f in ("jugando", "tutorial"):   # en las pantallas no se encima
            h.texto(self.mensaje, self.ancho / 2, self.alto * 0.27, h.f_nombre, self.mensaje_color, "centro",
                    alfa=min(1.0, (self.mensaje_hasta - t) * 2))
        h.terminar()

    def _panel_ayuda(self, h, margen):
        alto_linea = h.f_chica.get_linesize() + 2
        col_tecla = max(h.f_chica.size(tecla)[0] for tecla, _ in AYUDA) + 22   # se mide el texto más largo
        col_accion = max(h.f_chica.size(accion)[0] for _, accion in AYUDA)
        w, alto_panel = 14 + col_tecla + col_accion + 18, alto_linea * (len(AYUDA) + 1) + 20
        x0, y0 = self.ancho - w - margen, margen
        h.panel(x0, y0, w, alto_panel, 0.88)
        y = y0 + 10
        h.texto("Controles", x0 + 14, y, h.f_media, COBRE, sombra=False)
        y += alto_linea + 2
        for tecla, accion in AYUDA:
            h.texto(tecla, x0 + 14, y, h.f_chica, TEXTO, sombra=False)
            h.texto(accion, x0 + 14 + col_tecla, y, h.f_chica, GRIS, sombra=False)
            y += alto_linea

    # ------------------------------------------------------------ marcador: vida, nivel y puntos
    def _marcador(self, h, margen, e, t):
        p = self.partida
        # Vida: barra de 5 llamas con "3 / 5"
        x, y = margen, margen
        h.texto("Vida", x, y, h.f_chica, GRIS)
        y += h.f_chica.get_linesize()
        seg, sep, alto = 34 * e, 5 * e, 16 * e
        for i in range(C.VIDAS):
            llena = i < p.vidas
            h.panel(x + i * (seg + sep), y, seg, alto, 0.95 if llena else 0.6,
                    (0.98, 0.55, 0.22) if llena else (0.16, 0.13, 0.18))
        h.texto(f"{p.vidas} / {C.VIDAS}", x + C.VIDAS * (seg + sep) + 8 * e, y - 6 * e, h.f_media, TEXTO)
        # Nivel y avance (o las runas del gigante)
        nivel = p.nivel
        cx = self.ancho / 2
        h.texto(f"Nivel {nivel['numero']} · {nivel['nombre']}", cx, margen, h.f_media, COBRE, "centro")
        yb = margen + h.f_media.get_linesize() + 4 * e
        if nivel["jefe"]:
            h.texto("Gigante: rompe sus runas en orden", cx, yb, h.f_chica, GRIS, "centro")
            yb += h.f_chica.get_linesize() + 2
            lado = 30 * e
            for i, indice in enumerate(C.ORDEN_RUNAS):
                xr = cx + (i - 1) * (lado + 26 * e) - lado / 2
                color = C.HECHIZOS[indice][1]
                rota = i < p.runa
                h.panel(xr, yb, lado, lado, 0.35 if rota else 0.9, (0.2, 0.2, 0.2) if rota else color)
                if i == p.runa:
                    k = 0.6 + 0.4 * math.sin(t * 6)
                    h.lineas([(xr - 3, yb - 3, xr + lado + 3, yb - 3), (xr + lado + 3, yb - 3, xr + lado + 3, yb + lado + 3),
                              (xr + lado + 3, yb + lado + 3, xr - 3, yb + lado + 3), (xr - 3, yb + lado + 3, xr - 3, yb - 3)],
                             (1, 1, 1), 2.0, k)
                h.texto(C.HECHIZOS[indice][0][0], xr + lado / 2, yb + lado * 0.12, h.f_media,
                        (120, 110, 110) if rota else (20, 16, 24), "centro", sombra=False)
        else:
            ancho_barra, alto_barra = 300 * e, 10 * e
            k = min(1.0, p.rotos / nivel["meta"])
            h.panel(cx - ancho_barra / 2, yb, ancho_barra, alto_barra, 0.7, (0.16, 0.13, 0.18))
            h.panel(cx - ancho_barra / 2, yb, ancho_barra * k, alto_barra, 0.95, C.COBRE)
            h.texto(f"Enemigos rotos: {p.rotos} / {nivel['meta']}", cx, yb + alto_barra + 2, h.f_chica, GRIS, "centro")
        # Puntos y combo (arriba a la derecha; el panel de ayuda los tapa)
        if h.nivel == 1:
            h.texto(f"{p.puntos:,}", self.ancho - margen, margen, h.f_nombre, TEXTO, "der")
            if p.combo > 1:
                h.texto(f"combo x{p.combo}", self.ancho - margen, margen + h.f_nombre.get_linesize(),
                        h.f_media, COBRE, "der")

    # ------------------------------------------------------------ pantallas
    def _tarjeta(self, h, e, lineas, ancho=640):
        """Panel centrado con líneas (texto, fuente, color)."""
        w = ancho * e
        alto = sum(f.get_linesize() for _, f, _ in lineas) + 40 * e
        x0, y0 = (self.ancho - w) / 2, self.alto * 0.44 - alto / 2
        h.panel(x0, y0, w, alto, 0.84)
        h.panel(x0, y0, w, 4 * e, 0.95, C.COBRE)
        y = y0 + 20 * e
        for texto, fuente, color in lineas:
            if texto:
                h.texto(texto, self.ancho / 2, y, fuente, color, "centro", sombra=False)
            y += fuente.get_linesize()

    def _pantalla_menu(self, h, e, t):
        h.panel(0, 0, self.ancho, self.alto, 0.25)
        y = self.alto * 0.14
        h.texto("GRIMORIO DE COBRE", self.ancho / 2, y, h.f_titulo, COBRE, "centro")
        y += h.f_titulo.get_linesize()
        h.texto("La defensa de Taximaroa", self.ancho / 2, y, h.f_sub, TEXTO, "centro")
        y += h.f_sub.get_linesize() * 2.0
        opciones = (("Enter o palma abierta · JUGAR", COBRE), ("K · Calibrar los gestos de la mano", TEXTO),
                    ("G · Cámara " + ("encendida" if self.mano.activo else "apagada"), TEXTO),
                    ("Esc · Salir", TEXTO))
        for texto, color in opciones:
            h.texto(texto, self.ancho / 2, y, h.f_media, color, "centro")
            y += h.f_media.get_linesize() * 1.25
        y += h.f_media.get_linesize() * 0.4
        h.texto(f"Récord: {self.record:,}", self.ancho / 2, y, h.f_media, GRIS, "centro")
        y += h.f_media.get_linesize()
        estado_cal = "gestos calibrados" if self.mano.calibrado else "gestos sin calibrar (K)"
        h.texto(f"{C.SUBTITULO} · {estado_cal}", self.ancho / 2, y, h.f_chica, GRIS, "centro")

    def _pantalla_tutorial(self, h, e, t):
        pasos = [
            ("1 · Muévete de carril", "Flechas ← → (o A D), o mueve la mano a la izquierda y a la derecha"),
            ("2 · Lanza fuego al guerrero", "Tecla 1, o levanta solo el ÍNDICE. Ponte en su carril."),
            ("3 · ¡Listo!", "Cada nivel te enseña un hechizo nuevo. Enter o palma abierta para empezar."),
        ]
        titulo, detalle = pasos[self.tutorial_paso]
        w = 780 * e
        x0, y0 = (self.ancho - w) / 2, 70 * e
        alto = h.f_nombre.get_linesize() + h.f_media.get_linesize() + h.f_chica.get_linesize() + 34 * e
        h.texto("Tutorial", self.ancho / 2, 16, h.f_media, GRIS, "centro")
        h.panel(x0, y0, w, alto, 0.84)
        h.panel(x0, y0, w, 4 * e, 0.95, C.COBRE)
        y = y0 + 12 * e
        h.texto(titulo, self.ancho / 2, y, h.f_nombre, COBRE, "centro", sombra=False)
        y += h.f_nombre.get_linesize()
        h.texto(detalle, self.ancho / 2, y, h.f_media, TEXTO, "centro", sombra=False)
        y += h.f_media.get_linesize() + 4 * e
        h.texto("Enter: saltar el tutorial · Esc: menú", self.ancho / 2, y, h.f_chica, GRIS, "centro", sombra=False)

    def _pantalla_intro(self, h, e, t):
        nivel = self.partida.nivel
        nombre, color, tecla, gesto, _enemigo, _espera = C.HECHIZOS[nivel["nuevo"]]
        rgb = tuple(int(c * 255) for c in color)
        self._tarjeta(h, e, [
            (f"Nivel {nivel['numero']}", h.f_media, GRIS),
            (nivel["nombre"], h.f_titulo, COBRE),
            ("Página nueva del grimorio", h.f_chica, GRIS),
            (f"{nombre}  ·  tecla {tecla}  ·  mano: {gesto}", h.f_nombre, rgb),
            (USO_HECHIZO[nivel["nuevo"]], h.f_media, TEXTO),
            ("", h.f_chica, TEXTO),
            (nivel["consejo"], h.f_chica, TEXTO),
            ("Enter o palma abierta: empezar", h.f_media, COBRE),
        ], 860)

    def _pantalla_superado(self, h, e, t):
        p = self.partida
        self._tarjeta(h, e, [
            (f"Nivel {p.nivel['numero']} superado", h.f_titulo, COBRE),
            (f"Puntos: {p.puntos:,}", h.f_nombre, TEXTO),
            (f"Mejor combo: x{p.mejor_combo}   ·   Vida: {p.vidas} / {C.VIDAS} (+1 al seguir)", h.f_media, GRIS),
            ("", h.f_chica, TEXTO),
            ("Enter o palma abierta: siguiente nivel", h.f_media, COBRE),
        ], 720)

    def _pantalla_derrota(self, h, e, t):
        p = self.partida
        self._tarjeta(h, e, [
            ("La línea de defensa cayó", h.f_titulo, (242, 140, 110)),
            (f"Nivel {p.nivel['numero']} · Puntos: {p.puntos:,}", h.f_nombre, TEXTO),
            (f"Récord: {self.record:,}" + ("  ¡nuevo!" if self.nuevo_record else ""), h.f_media, GRIS),
            ("", h.f_chica, TEXTO),
            ("Enter o palma: reintentar el nivel   ·   Esc: menú", h.f_media, COBRE),
        ], 800)

    def _pantalla_victoria(self, h, e, t):
        p = self.partida
        self._tarjeta(h, e, [
            ("¡Taximaroa está a salvo!", h.f_titulo, COBRE),
            ("El gigante de obsidiana cayó y el paso quedó defendido.", h.f_media, TEXTO),
            (f"Puntos: {p.puntos:,}", h.f_nombre, TEXTO),
            (f"Récord: {self.record:,}" + ("  ¡nuevo!" if self.nuevo_record else ""), h.f_media, GRIS),
            ("", h.f_chica, TEXTO),
            ("Enter o palma: volver al menú", h.f_media, COBRE),
        ], 800)

    def _pantalla_calibrar(self, h, e, t):
        c, m = self.calib, self.mano
        if not m.activo or m.estado != "ok":
            lineas = [("Calibrar los gestos", h.f_nombre, COBRE),
                      (m.mensaje or "Esperando la cámara…", h.f_media, TEXTO),
                      ("Esc: volver al menú", h.f_chica, GRIS)]
        elif c["paso"] < 2:
            gesto = "solo el ÍNDICE (los demás dedos doblados)" if c["paso"] == 0 else "la V (índice y medio bien abiertos)"
            n = len(c["indice"] if c["paso"] == 0 else c["v"])
            lineas = [(f"Calibrar los gestos · paso {c['paso'] + 1} de 2", h.f_nombre, COBRE),
                      (("¡Cambia a la V!" if c["saltar"] > 0 else f"Muestra {gesto}"), h.f_media, TEXTO),
                      ("y mantenla quieta frente a la cámara", h.f_media, TEXTO),
                      (f"Muestras: {n} / 25", h.f_media, GRIS),
                      ("Esc: cancelar", h.f_chica, GRIS)]
        else:
            lineas = [("Gestos calibrados", h.f_nombre, COBRE),
                      (f"Umbral del dedo medio: {c['umbral']:.2f} (antes {UMBRAL:.2f})", h.f_media, TEXTO),
                      (c["aviso"] or "Listo: el índice y la V ya no deberían confundirse.", h.f_chica, GRIS),
                      ("Enter o Esc: volver al menú", h.f_media, COBRE)]
        self._tarjeta(h, e, lineas, 720)

    def _barra_hechizos(self, h, margen):
        """Los cuatro hechizos abajo al centro: tecla, nombre, gesto y su tiempo de espera."""
        e = self.alto / 720.0
        w, alto_tarjeta, sep = 138 * e, h.f_media.get_linesize() + h.f_chica.get_linesize() + 18 * e, 10 * e
        x0 = (self.ancho - (4 * w + 3 * sep)) / 2
        y0 = self.alto - margen - alto_tarjeta
        disponibles = self.partida.hechizos_disponibles
        for i, (nombre, color, tecla, gesto, _enemigo, espera) in enumerate(C.HECHIZOS):
            x = x0 + i * (w + sep)
            if i >= disponibles:                  # aún no se aprende: tarjeta apagada
                h.panel(x, y0, w, alto_tarjeta, 0.55)
                h.texto(f"{tecla}  {nombre}", x + 14 * e, y0 + 9 * e, h.f_chica, (110, 102, 98), sombra=False)
                h.texto("bloqueado", x + 14 * e, y0 + 9 * e + h.f_media.get_linesize(), h.f_chica, (110, 102, 98),
                        sombra=False)
                continue
            recien = self.aprendiz.hechizo == i and self.aprendiz.t_hechizo < 0.3
            h.panel(x, y0, w, alto_tarjeta, 0.78)
            if recien:
                h.panel(x, y0, w, alto_tarjeta, 0.35, color)
            h.panel(x, y0, 5 * e, alto_tarjeta, 0.95, color)                     # franja de color
            falta = self.partida.espera[i] / espera if espera else 0.0
            if falta > 0:                                                          # se va llenando
                h.panel(x, y0, w, alto_tarjeta * falta, 0.55)
            rgb = tuple(int(c * 255) for c in color)
            y = y0 + 6 * e
            ancho_tecla = h.f_media.size(tecla)[0]
            h.texto(tecla, x + 14 * e, y, h.f_media, rgb, sombra=False)
            h.texto(nombre, x + 22 * e + ancho_tecla, y + 3 * e, h.f_chica, TEXTO, sombra=False)
            h.texto("mano: " + gesto, x + 14 * e, y + h.f_media.get_linesize(), h.f_chica, GRIS, sombra=False)

    def _vista_mano(self, h, margen):
        """Abajo a la derecha: lo que ve la cámara, los 21 puntos de la mano y las tres franjas (carriles)."""
        m = self.mano
        e = self.alto / 720.0
        if not m.activo:
            h.texto("G: jugar con la mano", self.ancho - margen, self.alto - margen - h.f_chica.get_linesize(),
                    h.f_chica, GRIS, "der")
            return
        w, alto_vista = 232 * e, 174 * e
        x0, y0 = self.ancho - margen - w, self.alto - margen - alto_vista - h.f_chica.get_linesize() - 6
        if m.vista is None:                    # todavía no hay imagen (o no hay cámara): solo el aviso
            h.texto(m.mensaje, self.ancho - margen, self.alto - margen - h.f_chica.get_linesize(),
                    h.f_chica, TEXTO, "der")
            return
        else:
            h.imagen(m.vista, ANCHO_VISTA, ALTO_VISTA, x0, y0, w, alto_vista, m.vista_nueva)
            m.vista_nueva = False
            carril = self.aprendiz.carril
            h.panel(x0 + w * (carril + 1) / 3, y0, w / 3, alto_vista, 0.18, C.COBRE)      # franja = carril
            h.lineas([(x0 + w / 3, y0, x0 + w / 3, y0 + alto_vista),
                      (x0 + 2 * w / 3, y0, x0 + 2 * w / 3, y0 + alto_vista)], (1, 1, 1), 1.5, 0.45)
            if m.puntos:
                p = [(x0 + px * w, y0 + py * alto_vista) for px, py in m.puntos]
                h.lineas([(*p[a], *p[b]) for a, b in CONEXIONES], C.COBRE, 2.5)
        if m.puntos and m.gesto:
            indice = {"indice": 0, "puno": 1, "V": 2, "palma": 3}[m.gesto]
            texto = f"Mano: {NOMBRE_GESTO[m.gesto]} → {C.HECHIZOS[indice][0]}"
        else:
            texto = m.mensaje or "Mano: sin gesto"
        h.texto(texto, x0 + w, y0 + alto_vista + 4, h.f_chica, TEXTO, "der")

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
        self.mano.detener()
        pygame.quit()

    # ------------------------------------------------------------ medición de rendimiento
    def medir(self, duracion=30.0):
        """Recorre las tres cámaras sin límite de FPS y guarda los resultados en rendimiento.txt.
        En la cámara de juego y la libre el piloto automático juega, para medir con todo en movimiento."""
        reloj = pygame.time.Clock()
        piloto = Autopiloto()
        tiempos = {0: [], 1: [], 2: []}
        self._jugar_nivel(2)                          # el nivel 3 (noche, con luces dinámicas) es el más pesado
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
            if modo != 2:
                piloto.actualizar(min(dt, 0.1), self.partida)
            self.actualizar(min(dt, 0.1), t)
            if self.fase != "jugando":                # se ganó o se perdió: otra vez el mismo nivel
                self._jugar_nivel(2)
            self.hud.registrar(dt)
            self.dibujar(t)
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
        juego = sorted(tiempos[0])
        bajos_juego = juego[int(len(juego) * 0.99):] or juego[-1:]
        fps_juego_bajos = len(bajos_juego) / sum(bajos_juego)
        nombres = ["Cámara de juego", "Cámara libre", "Vitrina"]
        lineas = [
            "Grimorio de Cobre · Entrega final · Medición de rendimiento",
            f"Fecha: {datetime.datetime.now():%d/%m/%Y %H:%M}",
            f"Tarjeta de video: {self.renderer}",
            f"OpenGL: {self.version_gl}",
            f"Python {platform.python_version()} · pygame {pygame.version.ver} · {platform.system()} {platform.release()}",
            f"Resolución: {self.ancho} x {self.alto} · MSAA {self.msaa}x · sin límite de FPS (VSync apagado)",
            f"Duración: {duracion:.0f} s · cuadros medidos: {len(todos)}",
            "Nivel 3 (noche, con luces dinámicas), con enemigos y hechizos (piloto automático); la cámara web apagada.",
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
        lineas += ["", f"Cámara de juego, 1% más lento: {fps_juego_bajos:.1f} FPS",
                   "Meta: 60 FPS en la laptop de la presentación (se mide la cámara de juego).",
                   "Resultado: " + ("CUMPLE" if fps_juego_bajos >= 55
                                    else "NO CUMPLE: probar con --sin-msaa" if self.msaa else "NO CUMPLE")]
        ruta = os.path.join(CARPETA, "rendimiento.txt")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas) + "\n")
        print("\n".join(lineas))
        print(f"\nGuardado en {ruta}")

    def _jugar_nivel(self, indice, practica=False):
        """Para las mediciones y capturas: entra directo a un nivel."""
        p = self.partida
        p.vidas = C.VIDAS
        p.iniciar_nivel(indice, practica)
        self.fase, self.t_fase, self.pausa = ("tutorial" if practica else "jugando"), 0.0, False

    # ------------------------------------------------------------ capturas automáticas
    def _simular(self, segundos, dt=1 / 30, piloto=None, hasta=None, partida=True):
        """Avanza la partida con pasos fijos (siempre da lo mismo). 'hasta' corta antes si se cumple.
        Regresa False si 'hasta' nunca se cumplió."""
        pasos = int(round(segundos / dt))
        cumplido = hasta is None
        for _ in range(pasos):
            if piloto:
                piloto.actualizar(dt, self.partida)
            if partida:
                self.partida.actualizar(dt)
            else:
                self.aprendiz.actualizar(dt)
            self.t_sim += dt
            self._sincronizar(self.t_sim)
            if hasta and hasta():
                cumplido = True
                break
        self.camaras[0].actualizar(0.0, self.t_sim, None)
        return cumplido

    def capturas(self):
        """Toma siempre las mismas capturas (evidencia del avance): la partida se simula con pasos fijos
        y el piloto automático juega. La calibración no sale porque necesita la cámara web."""
        libre = self.camaras[1]
        p = self.partida
        self.t_sim = 0.0
        guardadas, faltaron = [], []

        def tomar(nombre, fase, modo=0, camara=None, hud=1):
            self.fase = fase
            self._sincronizar(self.t_sim)
            self.cambiar_modo(modo)
            if camara:
                libre.objetivo, libre.giro, libre.inclinacion, libre.dist = list(camara[0]), *camara[1:]
                libre._calcular()
            self.hud.nivel = hud
            self.hud.fps_texto = ""                 # los FPS reales se ven al jugar o con medir_fps.bat
            if hud == 0:
                self.mensaje_hasta = 0.0
            for _ in range(2):                      # dos veces: la primera calienta las texturas del texto
                self.dibujar(self.t_sim)
            guardadas.append(guardar_captura(self.ancho, self.alto, nombre))
            pygame.display.flip()
            pygame.event.pump()

        def esperar(segundos, condicion, nombre, piloto=None):
            if not self._simular(segundos, piloto=piloto, hasta=condicion):
                faltaron.append(nombre)

        def mensaje_nuevo(texto):
            return lambda: texto in self.mensaje and self.mensaje_hasta - self.t_sim > 1.55

        # Menú y tutorial
        p.reiniciar()
        p.iniciar_nivel(0, practica=True)
        self.fase = "menu"
        self._simular(1.0, partida=False)
        tomar("01_menu", "menu")
        self.fase, self.tutorial_paso = "tutorial", 0
        self._simular(2.2)
        tomar("02_tutorial_carriles", "tutorial")
        self.tutorial_paso = 1
        esperar(5, lambda: any(r.estado == "avanza" for r in p.rivales), "03_tutorial_fuego")
        if p.rivales:
            p.ir_a(p.rivales[0].carril)
        self._simular(0.5)
        p.lanzar(0)
        self._simular(0.3)
        tomar("03_tutorial_fuego", "tutorial")

        # Nivel 1
        piloto = Autopiloto(punteria=0.95)
        p.reiniciar()
        self.fase = "intro"
        self._simular(0.6, partida=False)
        tomar("04_portada_nivel1", "intro")
        self.fase = "jugando"
        self._simular(5.0, piloto=piloto)
        tomar("05_nivel1_vida_y_avance", "jugando")
        p.lanzar(2)                                 # el rayo todavía no se aprende
        self._simular(0.15)
        tomar("06_hechizo_bloqueado", "jugando")
        esperar(40, lambda: p.combo >= 3 and mensaje_nuevo("combo")(), "07_combo", piloto)
        self._simular(0.1, piloto=piloto)
        tomar("07_combo", "jugando")
        esperar(60, lambda: p.estado == "superado", "08_nivel_superado", piloto)
        self._simular(0.8)
        tomar("08_nivel_superado", "superado")

        # Nivel 2: escudo contra las flechas
        p.siguiente_nivel()
        self.fase = "intro"
        tomar("09_portada_nivel2", "intro")
        self.fase = "jugando"
        esperar(40, lambda: any(isinstance(h, Escudo) and h.edad > 0.18 for h in p.hechizos), "10_escudo", piloto)
        tomar("10_escudo_contra_flecha", "jugando")
        esperar(90, lambda: p.estado == "superado", "nivel 2 superado", piloto)

        # Nivel 3: la noche, con luces dinámicas
        p.siguiente_nivel()
        self.fase = "intro"
        tomar("11_portada_nivel3_noche", "intro")
        self.fase = "jugando"
        self._simular(3.0, piloto=piloto)
        tomar("12_noche", "jugando")
        esperar(30, lambda: any(isinstance(h, Fuego) and -16 < h.z < -7 for h in p.hechizos), "13_luz_fuego", piloto)
        tomar("13_noche_luz_del_fuego", "jugando")
        esperar(40, lambda: any(isinstance(h, Rayo) and h.edad < 0.12 for h in p.hechizos), "14_luz_rayo", piloto)
        tomar("14_noche_luz_del_rayo", "jugando")
        esperar(90, lambda: p.estado == "superado", "nivel 3 superado", piloto)

        # Nivel 4: el gigante
        p.siguiente_nivel()
        self.fase = "intro"
        tomar("15_portada_nivel4_gigante", "intro")
        self.fase = "jugando"
        esperar(90, lambda: p.gigante is not None and p.gigante.estado == "avanza" and p.gigante.z > -44,
                "16_gigante", piloto)
        tomar("16_gigante_runas", "jugando")
        g = p.gigante
        if g is not None:
            tomar("17_gigante_vista_lateral", "jugando", 1, ((g.x, 4.2, g.z + 1.0), -32, 10, 17), hud=0)
        esperar(60, lambda: p.runa >= 1 and mensaje_nuevo("Runa")(), "18_runa_rota", piloto)
        self._simular(0.2, piloto=piloto)
        tomar("18_runa_rota", "jugando")
        esperar(90, lambda: p.estado == "victoria", "19_gigante_cae", piloto)
        self._simular(0.3)
        tomar("19_gigante_cae", "jugando")
        self._simular(1.2)
        self.record, self.nuevo_record = p.puntos, True
        tomar("20_victoria", "victoria")

        # Derrota: se gana el nivel 1 y en el nivel 2 ya no se defiende
        self.nuevo_record = False
        p.reiniciar()
        self.fase = "jugando"
        esperar(90, lambda: p.estado == "superado", "nivel 1 para la derrota", Autopiloto(punteria=0.95))
        p.siguiente_nivel()
        esperar(40, mensaje_nuevo("vida"), "21_pierde_vida")
        self._simular(0.15)
        tomar("21_pierde_vida", "jugando")
        esperar(150, lambda: p.estado == "derrota", "22_derrota")
        self._simular(1.0)
        tomar("22_derrota", "derrota")

        # Panel de ayuda
        p.reiniciar()
        self.fase = "jugando"
        self._simular(4.0, piloto=Autopiloto(punteria=0.95))
        tomar("23_con_ayuda", "jugando", hud=2)

        # Técnicas de graficación (para la entrega final): el mismo instante con cada interruptor
        p.reiniciar()
        self.fase = "jugando"
        esperar(12, lambda: any(isinstance(h, Fuego) and -18 < h.z < -8 for h in p.hechizos), "24_tecnicas",
                Autopiloto(punteria=0.95))
        tomar("24_tecnica_normal", "jugando", hud=0)
        estado.malla = True
        tomar("25_tecnica_malla", "jugando", hud=0)
        estado.malla, estado.texturas = False, False
        tomar("26_tecnica_sin_texturas", "jugando", hud=0)
        estado.texturas, estado.niebla = True, False
        tomar("27_tecnica_sin_niebla", "jugando", hud=0)
        estado.niebla, self.ortogonal = True, True
        tomar("28_tecnica_ortogonal", "jugando", hud=0)
        self.ortogonal = False
        tomar("29_camara_libre_vista_general", "jugando", 1, ((0.0, 1.0, -30.0), 32, 24, 62), hud=0)
        for indice, nombre in ((0, "30_vitrina_aprendiz"), (1, "31_vitrina_grimorio"), (4, "32_vitrina_portaescudo"),
                               (6, "33_vitrina_gigante")):
            self.vitrina.indice = indice
            self.vitrina.giro = self.vitrina.actual[4]
            tomar(nombre, "jugando", 2)
        estado.malla = True
        tomar("34_vitrina_gigante_malla", "jugando", 2)
        estado.malla = False
        # La noche con y sin las luces de los hechizos (tecla L)
        p.vidas = C.VIDAS
        p.iniciar_nivel(2)
        self.fase = "jugando"
        esperar(30, lambda: any(isinstance(h, Fuego) and -15 < h.z < -7 for h in p.hechizos), "35_noche_luces",
                Autopiloto(punteria=0.95))
        tomar("35_noche_con_luces", "jugando", hud=0)
        estado.luces = False
        tomar("36_noche_sin_luces", "jugando", hud=0)
        estado.luces = True

        print(f"{len(guardadas)} capturas guardadas en {os.path.join(CARPETA, 'capturas')}")
        if faltaron:
            print("No se llegó a la situación buscada en:", ", ".join(faltaron))

    # ------------------------------------------------------------ prueba automática de todo el juego
    def probar(self):
        """Recorre el juego como lo haría un jugador (con teclas simuladas y el piloto automático)
        y revisa las reglas. Escribe pruebas/resultado_probar.txt. Regresa True si todo pasó."""
        p = self.partida
        dt = 1 / 30
        self.t_sim = 0.0
        self.cuadro = 0
        resultados, registro = [], []
        piloto = Autopiloto(punteria=0.95)
        inicio_real = time.perf_counter()

        def revisar(nombre, condicion, detalle=""):
            resultados.append((bool(condicion), nombre, detalle))
            print(("  OK   " if condicion else "  FALLA ") + nombre + (f"  ({detalle})" if detalle else ""))

        def tecla(k):
            return self.manejar_evento(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0),
                                       self.t_sim)

        def paso(n=1, con_piloto=False):
            for _ in range(n):
                if con_piloto and self.fase == "jugando":
                    piloto.actualizar(dt, p)
                self.actualizar(dt, self.t_sim)
                self.t_sim += dt
                self.cuadro += 1
                if self.cuadro % 4 == 0:            # se dibuja 1 de cada 4 cuadros: también se prueba el dibujo
                    self.dibujar(self.t_sim)
                    pygame.display.flip()
                    pygame.event.pump()

        def hasta(condicion, maximo, con_piloto=False):
            inicio = self.t_sim
            while not condicion() and self.t_sim - inicio < maximo:
                paso(1, con_piloto)
            return condicion(), self.t_sim - inicio

        print("Prueba automática del juego completo")
        self.hud.nivel = 1
        self.record = 0                               # la prueba no depende del récord guardado (y no lo cambia)
        revisar("El juego arranca en el menú", self.fase == "menu")
        paso(30)

        # ---------------- tutorial
        tecla(pygame.K_RETURN)
        revisar("Enter en el menú abre el tutorial", self.fase == "tutorial" and p.practica)
        tecla(pygame.K_RIGHT)
        paso(12)
        tecla(pygame.K_LEFT)
        paso(12)
        revisar("Tutorial: dos cambios de carril pasan al paso 2", self.tutorial_paso == 1,
                f"cambios = {self.cambios_carril}")
        ok, _ = hasta(lambda: any(r.estado == "avanza" for r in p.rivales), 6)
        revisar("Tutorial: sale un guerrero de práctica", ok)
        if ok:
            r = p.rivales[0]
            for _ in range(4):
                if p.aprendiz.carril != r.carril:
                    tecla(pygame.K_RIGHT if r.carril > p.aprendiz.carril else pygame.K_LEFT)
                    paso(10)
            for _ in range(15):
                if p.rotos:
                    break
                tecla(pygame.K_1)
                paso(12)
        revisar("Tutorial: el fuego (tecla 1) rompe al guerrero y pasa al paso 3", self.tutorial_paso == 2,
                f"rotos = {p.rotos}")
        ok, _ = hasta(lambda: p.destello_linea > 0.5, 40)
        revisar("Tutorial: si un guerrero llega no se pierde vida", ok and p.vidas == C.VIDAS, f"vidas = {p.vidas}")

        # ---------------- niveles 1 a 4
        tecla(pygame.K_RETURN)
        revisar("Enter en el tutorial empieza la partida (portada del nivel 1)",
                self.fase == "intro" and p.nivel["numero"] == 1 and p.vidas == 5 and p.puntos == 0)
        tecla(pygame.K_RETURN)
        revisar("Enter en la portada empieza a jugar", self.fase == "jugando")
        tecla(pygame.K_3)
        revisar("Nivel 1: el rayo está bloqueado (todavía no se aprende)", p.ultimo_rechazo == "bloqueado")
        tecla(pygame.K_1)
        tecla(pygame.K_1)
        revisar("Repetir el fuego antes de tiempo se rechaza (tiempo de espera)", p.ultimo_rechazo == "espera")

        for numero in (1, 2, 3, 4):
            if numero > 1:
                vidas_antes = p.vidas
                tecla(pygame.K_RETURN)
                revisar(f"Al pasar al nivel {numero} se regala una vida (máximo 5)",
                        self.fase == "intro" and p.nivel["numero"] == numero and p.vidas == min(5, vidas_antes + 1),
                        f"{vidas_antes} -> {p.vidas}")
                revisar(f"Nivel {numero}: hechizos disponibles = {numero}", p.hechizos_disponibles == numero)
                tecla(pygame.K_RETURN)
            paso(1)                                 # un cuadro: la luz del nivel se pone al actualizar
            if numero == 3:
                revisar("Nivel 3: se activa la iluminación de noche", self.noche)
                ok, _ = hasta(lambda: any(isinstance(h, Fuego) for h in p.hechizos), 20, True)
                self.dibujar(self.t_sim)
                revisar("Nivel 3: la bola de fuego enciende su luz puntual (GL_LIGHT3)",
                        ok and bool(glIsEnabled(GL_LIGHT2 + 1)))
                tecla(pygame.K_l)
                self.dibujar(self.t_sim)
                apagadas = not any(glIsEnabled(GL_LIGHT2 + i) for i in range(4))
                tecla(pygame.K_l)
                self.dibujar(self.t_sim)
                revisar("Tecla L: apaga y vuelve a prender las luces de los hechizos",
                        apagadas and bool(glIsEnabled(GL_LIGHT2)))
                victima = next((r for r in p.rivales if r.estado == "avanza" and r.tipo == "guerrero"), None)
                if victima is None:
                    hasta(lambda: any(r.estado == "avanza" and r.tipo == "guerrero" for r in p.rivales), 20, True)
                    victima = next((r for r in p.rivales if r.estado == "avanza" and r.tipo == "guerrero"), None)
                if victima is not None:
                    p.combo = 3
                    p.golpear(victima, 2)
                    revisar("Hechizo equivocado: no rompe, empuja y quita el combo",
                            victima.estado == "avanza" and victima.empuje > 0 and p.combo == 1)
            if numero == 4:
                revisar("Nivel 4: de día otra vez", not self.noche)
                ok, _ = hasta(lambda: p.gigante is not None and p.gigante.estado == "avanza", 10)
                g = p.gigante
                revisar("Nivel 4: el gigante sale del portal", ok)
                if g is not None:
                    p._golpear_gigante(g, 3)
                    revisar("Gigante: la runa equivocada no cuenta", p.runa == 0)
                    p._golpear_gigante(g, 0)
                    revisar("Gigante: fuego rompe la 1.ª runa", p.runa == 1)
                    p._golpear_gigante(g, 0)
                    p._golpear_gigante(g, 1)
                    revisar("Gigante: otra bola de fuego o el escudo no reinician las runas", p.runa == 1)
                    p._golpear_gigante(g, 3)
                    revisar("Gigante: un hechizo fuera de orden (onda antes que rayo) reinicia las runas",
                            p.runa == 0)
                    p._golpear_gigante(g, 0)
                    p._golpear_gigante(g, 2)
                    revisar("Gigante: con una sola runa se enfurece (camina más rápido)",
                            p.runa == 2 and g.velocidad > C.VELOCIDAD["gigante"] * 2)
                    vidas_antes = p.vidas
                    g.z = C.Z_LINEA_DEFENSA - 0.35
                    ok, _ = hasta(lambda: g.estado == "aparece", 3)
                    revisar("Gigante: si llega a la línea quita 2 vidas, vuelve al portal, a su paso normal "
                            "y con las runas completas",
                            ok and p.vidas <= vidas_antes - 2 and p.runa == 0 and g.furia == 1.0,
                            f"vidas {vidas_antes} -> {p.vidas}")
            t_nivel = self.t_sim
            ok, duracion = hasta(lambda: self.fase != "jugando", 300, True)
            esperado = "victoria" if numero == 4 else "superado"
            registro.append(f"Nivel {numero}: {self.fase} en {self.t_sim - t_nivel:5.1f} s de juego · vidas {p.vidas}/5 · "
                            f"puntos {p.puntos} · rotos {p.rotos} · mejor combo x{p.mejor_combo}")
            revisar(f"Nivel {numero} (piloto automático): termina en «{esperado}»", self.fase == esperado,
                    registro[-1])
            paso(20)

        revisar("La victoria actualiza el récord", self.record == p.puntos and self.record > 0, f"récord = {self.record}")
        tecla(pygame.K_RETURN)
        revisar("Enter en la victoria regresa al menú", self.fase == "menu")

        # ---------------- derrota y reintento
        tecla(pygame.K_RETURN)
        tecla(pygame.K_RETURN)
        tecla(pygame.K_RETURN)
        revisar("Saltar el tutorial con Enter y empezar el nivel 1", self.fase == "jugando" and p.nivel["numero"] == 1)
        tecla(pygame.K_p)
        t_pausa = p.t
        paso(45)
        revisar("P pausa la partida (el tiempo no avanza)", p.t == t_pausa and self.pausa)
        tecla(pygame.K_p)
        ok, duracion = hasta(lambda: self.fase == "derrota", 300)
        registro.append(f"Sin defenderse: derrota en {duracion:5.1f} s de juego")
        revisar("Sin defenderse se pierden las 5 vidas (derrota)", ok and p.vidas == 0, registro[-1])
        tecla(pygame.K_RETURN)
        revisar("Enter en la derrota reintenta el nivel con 5 vidas",
                self.fase == "intro" and p.vidas == 5 and p.puntos == p.puntos_al_empezar)
        tecla(pygame.K_RETURN)
        paso(30)
        tecla(pygame.K_r)
        revisar("R reinicia el nivel (vuelve a la portada)", self.fase == "intro")
        tecla(pygame.K_ESCAPE)
        revisar("Esc regresa al menú", self.fase == "menu")

        # ---------------- calibración, con razones de dedos inventadas (aquí no hay cámara)
        import tempfile
        from juego import camara_mano
        original, antes = camara_mano.ARCHIVO_CALIBRACION, (self.mano.umbral_medio, self.mano.calibrado)
        camara_mano.ARCHIVO_CALIBRACION = os.path.join(tempfile.mkdtemp(), "calibracion.json")
        self.calib = {"paso": 0, "indice": [], "v": [], "umbral": None, "aviso": "", "saltar": 0}
        self.fase = "calibrar"
        for medio, cuantas in ((0.95, 25), (0.95, 20), (1.33, 25)):    # índice, cambio de gesto (se ignora), V
            for i in range(cuantas):
                self.mano.razones_nuevas.append([1.5, medio + 0.01 * (i % 3), 0.8, 0.8])
                self._calibrar()
        self.dibujar(self.t_sim)
        c = self.calib
        revisar("Calibración: el umbral del dedo medio queda entre el índice y la V",
                c["paso"] == 2 and 1.10 < c["umbral"] < 1.20, f"umbral = {c['umbral']}")
        revisar("Calibración: se guarda en calibracion.json y se usa",
                os.path.exists(camara_mano.ARCHIVO_CALIBRACION) and self.mano.umbral_medio == c["umbral"])
        camara_mano.ARCHIVO_CALIBRACION = original
        self.mano.umbral_medio, self.mano.calibrado = antes
        tecla(pygame.K_ESCAPE)

        # ---------------- la mano, simulada: (gesto, carril, hechizo) por cuadro en lugar de la cámara
        leer_original, cola = self.mano.leer, []

        def leer_falso(_t):
            gesto, carril, hechizo = cola.pop(0) if cola else (None, None, None)
            self.mano.gesto = gesto
            return carril, hechizo

        def mano(*cuadros):
            cola[:] = list(cuadros)
            paso(len(cuadros))

        self.mano.leer = leer_falso
        mano((None, None, None), ("palma", None, 3))          # primero no se ve la mano, luego la palma
        revisar("Mano: la palma abierta en el menú abre el tutorial", self.fase == "tutorial")
        self.tutorial_paso = 2
        mano(("palma", None, 3), ("palma", None, 3))
        revisar("Mano: sostener la palma no salta pantallas", self.fase == "tutorial")
        mano(("puno", None, None), ("palma", None, 3))
        revisar("Mano: al final del tutorial, cerrar y abrir la palma empieza el nivel 1", self.fase == "intro")
        mano(("puno", None, None), ("palma", None, 3))
        revisar("Mano: cerrar y abrir la palma pasa la portada", self.fase == "jugando")
        mano(("indice", 1, None), ("indice", 1, None))
        revisar("Mano: moverla a la franja derecha cambia al carril derecho", p.aprendiz.carril == 1)
        mano(("indice", 1, 0), ("indice", 1, 0))
        revisar("Mano: si el fuego seguía en espera, el gesto se reintenta en el siguiente cuadro",
                p.ultimo_rechazo == "espera" and self.mano.estabilizador.t_ultimo < -90)
        self.mano.leer, self.mano.gesto = leer_original, None
        tecla(pygame.K_ESCAPE)
        self.empezar_en_nivel(3, self.t_sim)
        paso(1)
        revisar("--nivel 3: empieza en la portada del nivel 3, de noche",
                self.fase == "intro" and p.nivel["numero"] == 3 and self.noche and p.hechizos_disponibles == 3)
        tecla(pygame.K_ESCAPE)
        revisar("Esc en el menú sale del juego", tecla(pygame.K_ESCAPE) is False)

        pasaron = sum(1 for bien, _, _ in resultados if bien)
        lineas = [
            "Grimorio de Cobre · Entrega final · Prueba automática (python main.py --probar)",
            f"Fecha: {datetime.datetime.now():%d/%m/%Y %H:%M}",
            f"Tarjeta de video: {self.renderer}",
            f"Resolución: {self.ancho} x {self.alto} · se dibujó 1 de cada 4 cuadros · pasos fijos de 1/30 s",
            f"Tiempo de juego simulado: {self.t_sim:.0f} s · tiempo real: {time.perf_counter() - inicio_real:.0f} s",
            "El piloto automático juega con 95 % de puntería: los tiempos NO son los de una persona.",
            "",
            f"Resultado: {pasaron} de {len(resultados)} revisiones pasaron",
            "",
        ] + [("OK     " if bien else "FALLA  ") + nombre + (f"  ({detalle})" if detalle else "")
             for bien, nombre, detalle in resultados] + ["", "Duración de cada nivel:"] + ["  " + r for r in registro]
        ruta = os.path.join(CARPETA, "pruebas", "resultado_probar.txt")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas) + "\n")
        print(f"\n{pasaron} de {len(resultados)} revisiones pasaron · guardado en {ruta}")
        return pasaron == len(resultados)


def main():
    juego = Juego()
    if ARGS.medir:
        juego.medir()
    elif ARGS.capturas:
        juego.capturas()
    elif ARGS.probar:
        bien = juego.probar()
        pygame.quit()
        sys.exit(0 if bien else 1)
    else:
        if ARGS.nivel:
            juego.empezar_en_nivel(ARGS.nivel)
        juego.correr()
        return
    pygame.quit()


if __name__ == "__main__":
    main()
