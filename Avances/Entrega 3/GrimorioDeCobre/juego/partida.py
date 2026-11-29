"""La partida (Avance 3: movimiento y transformaciones).

Aquí vive todo lo que se mueve en el camino:
- el aprendiz cambia de carril (lo controla el teclado o la mano),
- los enemigos salen del portal, caminan hacia la línea de defensa y regresan al portal,
- los cuatro hechizos, cada uno con su transformación principal:
      Fuego  -> TRASLACIÓN (viaja por el carril) + rotación sobre su eje
      Escudo -> ESCALAMIENTO (crece con rebote) + rotación
      Rayo   -> escalamiento en Y (baja del cielo) + traslación al enemigo más cercano
      Onda   -> ESCALAMIENTO (un anillo que crece desde el aprendiz)
- la interacción con el escenario: la luz del fuego se ve en el piso y aviva las antorchas,
  el rayo deja una marca en la cantera, los pedazos de obsidiana rebotan en el camino y
  la línea de defensa se enciende cuando un enemigo la alcanza.

Todavía NO hay vidas, puntos ni niveles: eso es el Avance 4 (mecánicas y jugabilidad).
"""
import math
import random

from OpenGL.GL import (GL_BLEND, GL_CONSTANT_COLOR, GL_FALSE, GL_LINE_LOOP, GL_LINE_STRIP, GL_ONE,
                       GL_QUAD_STRIP, GL_TEXTURE_2D, GL_TRUE, glBegin, glBindTexture, glBlendColor, glBlendFunc,
                       glCallList, glColor3f, glDepthMask, glDisable, glEnable, glEnd, glLineWidth, glPopMatrix,
                       glPushMatrix, glRotatef, glScalef, glTranslatef, glVertex3f)

from . import config as C
from . import estado
from .enemigos import BRILLO_OBSIDIANA, POSICIONES_INICIALES
from .geometria import Malla, bipiramide, compilar, losa, material, prisma

ACTIVOS = ("avanza", "aparece")
REFUERZOS = [("flecha", 1, -96.0, 0.7), ("guerrero", -1, -104.0, 1.1), ("enjambre", 0, -110.0, 2.2)]


def _suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def _rebote(k):
    """Crece de 0 a 1 pasándose un poco y regresando (ease-out-back)."""
    k = max(0.0, min(1.0, k))
    s = 1.70158
    k -= 1.0
    return 1.0 + (s + 1.0) * k ** 3 + s * k ** 2


def x_carril(carril):
    return C.CARRILES_X[carril + 1]


# ====================================================================== enemigos en el camino

class Rival:
    """Un enemigo sobre el camino: su posición, su estado y su animación."""
    _siguiente = 0

    def __init__(self, tipo, carril, z, fase, estado_inicial="avanza"):
        Rival._siguiente += 1
        self.id = Rival._siguiente
        self.tipo, self.carril, self.z, self.fase = tipo, carril, z, fase
        self.x = x_carril(carril)
        self.altura = 1.45 if tipo == "flecha" else 0.0
        self.estado, self.t = estado_inicial, 0.0
        self.paso = fase
        self.empuje = 0.0           # velocidad hacia atrás cuando lo golpea un hechizo equivocado
        self.golpe = 0.0            # destello del golpe (segundos que le quedan)
        self.duracion_aparecer = 3.0 if tipo == "gigante" else 1.2

    @property
    def velocidad(self):
        """Lejos del aprendiz corren (salen del portal a la carga); cerca caminan a su paso normal."""
        prisa = 1.0 + 2.5 * max(0.0, min(1.0, (-self.z - 28.0) / 30.0))
        return C.VELOCIDAD[self.tipo] * (1.0 if self.tipo == "gigante" else prisa)

    @property
    def visible(self):
        return self.estado in ("avanza", "aparece", "llega")

    def transformacion(self):
        """Regresa (dy, escala, giro) según el estado: así entra, camina y se va."""
        if self.estado == "aparece":                    # sale del piso creciendo (escalamiento + traslación)
            k = self.t / self.duracion_aparecer
            crece = _suave(k) if self.tipo == "gigante" else _rebote(k)    # el jefe crece despacio
            return -1.4 * (1.0 - _suave(k)), 0.12 + 0.88 * crece, 0.0
        if self.estado == "llega":                       # se hunde, gira y se encoge
            k = _suave(self.t / 0.9)
            return -1.2 * k, 1.0 - 0.95 * k, 220.0 * k
        return 0.0, 1.0, 0.0


class Fragmento:
    """Pedazo de obsidiana que sale volando cuando un enemigo se rompe; rebota en el camino."""
    __slots__ = ("x", "y", "z", "vx", "vy", "vz", "eje", "giro", "vgiro", "vida", "tam")

    def __init__(self, rng, x, y, z, tam=1.0):
        self.x, self.y, self.z = x, y, z
        angulo = rng.uniform(0, 2 * math.pi)
        rapidez = rng.uniform(2.0, 5.5)
        self.vx, self.vz = math.cos(angulo) * rapidez, math.sin(angulo) * rapidez * 0.7 - 1.5
        self.vy = rng.uniform(2.5, 6.0)
        self.eje = (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))
        self.giro, self.vgiro = rng.uniform(0, 360), rng.uniform(-720, 720)
        self.vida = rng.uniform(1.1, 1.7)
        self.tam = tam * rng.uniform(0.7, 1.4)

    def actualizar(self, dt):
        self.vy -= 9.8 * dt                             # gravedad
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        if self.y < 0.05 and self.vy < 0:               # choca con el piso: rebota y pierde fuerza
            self.y = 0.05
            self.vy *= -0.35
            self.vx *= 0.6
            self.vz *= 0.6
            self.vgiro *= 0.5
        self.giro += self.vgiro * dt
        self.vida -= dt
        return self.vida > 0


# ====================================================================== hechizos

class Hechizo:
    indice = 0
    duracion = 1.0

    def __init__(self):
        self.edad = 0.0

    def actualizar(self, dt, partida):
        self.edad += dt
        return self.edad < self.duracion


class Fuego(Hechizo):
    """Bola de fuego: TRASLACIÓN por el carril y ROTACIÓN sobre su eje."""
    indice = 0

    def __init__(self, x, y, z):
        super().__init__()
        self.x, self.y, self.z = x, y, z
        self.recorrido = 0.0

    def actualizar(self, dt, partida):
        self.edad += dt
        paso = C.VELOCIDAD_FUEGO * dt
        z_antes, self.z = self.z, self.z - paso
        self.recorrido += paso
        self.y += (1.25 - self.y) * (1.0 - math.exp(-4.0 * dt))     # baja un poco hacia el centro del enemigo
        for r in partida.rivales:                                   # ¿cruzó a un enemigo en este cuadro?
            if r.estado in ACTIVOS and abs(r.x - self.x) < 1.1 and self.z - 0.6 <= r.z <= z_antes + 0.6:
                partida.golpear(r, self.indice)
                partida.destello(self.x, self.y, r.z, C.FUEGO, 1.6, 0.35)
                return False
        if self.recorrido > C.ALCANCE_FUEGO:
            partida.destello(self.x, self.y, self.z, C.FUEGO, 0.9, 0.25)
            return False
        return True

    def dibujar(self, t, efectos):
        crece = min(1.0, self.edad / 0.12)
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)            # traslación
        glRotatef(self.edad * 720.0, 0, 0, 1)           # gira sobre la dirección en que viaja
        glRotatef(90.0, 1, 0, 0)                        # la llama apunta hacia atrás, como cometa
        efectos.llama(t, 1.0, escala=1.35 * crece, intensidad=1.5)
        glPopMatrix()
        efectos.halo_mundo(self.x, self.y, self.z, 1.1, C.FUEGO, 1.0)
        efectos.mancha(self.x, self.z, 3.4, C.FUEGO, 0.85)       # ilumina la cantera al pasar


class Escudo(Hechizo):
    """Escudo de cobre: ESCALAMIENTO con rebote al aparecer y ROTACIÓN mientras dura."""
    indice = 1
    duracion = 1.25

    def __init__(self):
        super().__init__()
        self.golpeados = set()

    def escala(self):
        if self.edad < 0.22:
            return _rebote(self.edad / 0.22)
        if self.edad > self.duracion - 0.2:
            return max(0.0, (self.duracion - self.edad) / 0.2)
        return 1.0

    def actualizar(self, dt, partida):
        self.edad += dt
        x = partida.aprendiz.x
        for r in partida.rivales:                       # lo que llegue al escudo rebota
            if r.estado in ACTIVOS and r.id not in self.golpeados and abs(r.x - x) < 1.3 and r.z > -4.6:
                self.golpeados.add(r.id)
                partida.golpear(r, self.indice)
                partida.destello(r.x, r.altura + 1.0, r.z, C.HECHIZO_ESCUDO, 1.4, 0.3)
        return self.edad < self.duracion

    def dibujar(self, t, efectos, partida):
        s = self.escala()
        if s <= 0.01:
            return
        glPushMatrix()
        glTranslatef(partida.aprendiz.x, 1.4, -1.8)
        glRotatef(self.edad * 90.0, 0, 0, 1)            # rotación
        glScalef(s, s, s)                               # escalamiento
        estado.modo_iluminado()
        glCallList(partida.lista_escudo)
        estado.modo_emisivo()
        glCallList(partida.lista_orilla_escudo)
        estado.modo_iluminado()
        efectos.halo_aqui(0.0, 1.3, C.HECHIZO_ESCUDO, 0.45)
        glPopMatrix()
        efectos.mancha(partida.aprendiz.x, -1.9, 2.6, C.HECHIZO_ESCUDO, 0.5 * s)


class Rayo(Hechizo):
    """Rayo: cae del cielo sobre el enemigo más cercano del carril (escalamiento en Y desde arriba)."""
    indice = 2
    duracion = 0.5
    ALTO = 16.0

    def __init__(self, x, z, objetivo, rng):
        super().__init__()
        self.x, self.z, self.objetivo, self.rng = x, z, objetivo, rng
        self.pego = False
        self._zigzag()

    def _zigzag(self):
        self.puntos = [(self.x + (self.rng.uniform(-0.6, 0.6) if 0 < i < 12 else 0.0), self.ALTO * (1 - i / 12),
                        self.z + (self.rng.uniform(-0.3, 0.3) if 0 < i < 12 else 0.0)) for i in range(13)]

    def actualizar(self, dt, partida):
        self.edad += dt
        if int(self.edad / 0.05) != int((self.edad - dt) / 0.05):
            self._zigzag()                              # el rayo cambia de forma muy rápido
        if not self.pego and self.edad >= 0.08:
            self.pego = True
            if self.objetivo is not None and self.objetivo.estado in ACTIVOS:
                partida.golpear(self.objetivo, self.indice)
            partida.marcas.append([self.x, self.z, 0.0])
            partida.destello(self.x, 1.0, self.z, C.HECHIZO_RAYO, 2.2, 0.4)
            partida.temblor = 0.35
        return self.edad < self.duracion

    def dibujar(self, t, efectos):
        largo = min(1.0, self.edad / 0.08)              # crece desde el cielo hacia abajo
        brillo = 1.0 if self.edad < 0.2 else max(0.0, 1.0 - (self.edad - 0.2) / 0.3)
        visibles = self.puntos[:max(2, int(round(largo * 12)) + 1)]
        glBindTexture(GL_TEXTURE_2D, partida_tex_blanco[0])
        estado.modo_emisivo()
        for ancho, color in ((7.0, C.HECHIZO_RAYO), (2.5, (0.95, 0.98, 1.0))):
            glLineWidth(ancho)
            glColor3f(*(c * brillo for c in color))
            glBegin(GL_LINE_STRIP)
            for p in visibles:
                glVertex3f(*p)
            glEnd()
        glLineWidth(1.0)
        estado.modo_iluminado()
        efectos.halo_mundo(self.x, 1.2, self.z, 2.6 * brillo + 0.1, C.HECHIZO_RAYO, brillo)
        efectos.mancha(self.x, self.z, 5.5, C.HECHIZO_RAYO, 1.1 * brillo)


partida_tex_blanco = [0]     # textura blanca (se llena al crear la partida)


class Onda(Hechizo):
    """Onda: un anillo que CRECE (glScalef) desde el aprendiz y empuja a lo que toca."""
    indice = 3
    duracion = 0.95

    def __init__(self, x, z):
        super().__init__()
        self.x, self.z = x, z
        self.radio = 0.3
        self.golpeados = set()

    def actualizar(self, dt, partida):
        self.edad += dt
        k = min(1.0, self.edad / self.duracion)
        antes = self.radio
        self.radio = 0.3 + (C.RADIO_ONDA - 0.3) * (1.0 - (1.0 - k) ** 3)
        for r in partida.rivales:
            if r.estado in ACTIVOS and r.id not in self.golpeados and r.z < self.z:
                d = math.hypot(r.x - self.x, r.z - self.z)
                if antes - 0.6 <= d <= self.radio + 0.6:
                    self.golpeados.add(r.id)
                    partida.golpear(r, self.indice)
        partida.pulsos.append((self.x, self.z, self.radio))
        return self.edad < self.duracion

    def dibujar_brillo(self, partida):
        """Se dibuja con mezcla aditiva (la luz se suma), después de lo sólido."""
        k = self.edad / self.duracion
        alfa = (1.0 - k) ** 1.5 * 0.9
        glBlendColor(alfa, alfa, alfa, 1.0)            # se apaga poco a poco
        glPushMatrix()
        glTranslatef(self.x, 0.06, self.z)
        glScalef(self.radio, 1.0 + 0.8 * (1 - k), self.radio)   # ESCALAMIENTO: el anillo crece
        glCallList(partida.lista_anillo)
        glPopMatrix()


# ====================================================================== la partida

class Partida:
    def __init__(self, aprendiz, modelos, tex, semilla=7):
        self.aprendiz = aprendiz
        self.modelos = modelos
        self.tex = tex
        partida_tex_blanco[0] = tex["blanco"]
        self.lista_escudo = compilar(self._modelo_escudo)
        self.lista_orilla_escudo = compilar(self._orilla_escudo)
        self.lista_fragmento = compilar(self._modelo_fragmento)
        self.lista_anillo = compilar(self._modelo_anillo)
        self.semilla = semilla
        self.reiniciar()

    def reiniciar(self):
        self.rng = random.Random(self.semilla)
        self.aprendiz.reiniciar()
        self.t = 0.0
        self.rivales = []
        for tipo, x, _y, z, fase in POSICIONES_INICIALES:
            if tipo == "flecha":
                z = -52.0            # la flecha es rápida: empieza más lejos
            self.rivales.append(Rival(tipo, int(round(x / 3.0)), z, fase))
        for tipo, carril, z, fase in REFUERZOS:          # más atrás, para que el camino no se quede vacío
            self.rivales.append(Rival(tipo, carril, z, fase))
        self.gigante_listo = False
        self.hechizos = []
        self.espera = [0.0] * len(C.HECHIZOS)
        self.fragmentos = []
        self.destellos = []          # [x, y, z, color, tamaño, duración, edad]
        self.marcas = []             # [x, z, edad] quemaduras del rayo en la cantera
        self.pulsos = []             # (x, z, radio) de las ondas en este cuadro
        self.destello_linea = 0.0
        self.temblor = 0.0
        self.rotos = 0

    # ------------------------------------------------------------ modelos de los hechizos
    def _modelo_escudo(self):
        hexagono = [(1.05 * math.cos(math.radians(30 + 60 * i)), 0.85 * math.sin(math.radians(30 + 60 * i)))
                    for i in range(6)]
        m = Malla()
        m.agregar(losa(hexagono, 0.07, (1.0, 0.92, 0.8)))
        m.agregar(prisma(0.22, 0.16, 0.06, 12, (0.85, 0.85, 0.85)), pos=(0, 0, 0.05), giro_x=90)
        glBindTexture(GL_TEXTURE_2D, self.tex["cobre"])
        material((0.9, 0.6, 0.35), 40)
        m.dibujar()
        material()

    def _orilla_escudo(self):
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        glLineWidth(2.5)
        glColor3f(*C.HECHIZO_ESCUDO)
        glBegin(GL_LINE_LOOP)
        for i in range(6):
            a = math.radians(30 + 60 * i)
            glVertex3f(0.9 * math.cos(a), 0.9 * math.sin(a), 0.045)
        glEnd()
        glLineWidth(1.0)

    def _modelo_fragmento(self):
        glBindTexture(GL_TEXTURE_2D, self.tex["obsidiana"])
        material(*BRILLO_OBSIDIANA)
        bipiramide(0.09, 0.05, 0.2, 4).dibujar()
        material()

    def _modelo_anillo(self):
        """Media banda de radio 1 (el radio real se pone con glScalef): brillante abajo, transparente arriba."""
        claro = C.HECHIZO_ONDA
        # Solo la mitad de enfrente (z < 0): la onda avanza hacia los enemigos y nunca tapa la cámara.
        for radio, alto, k in ((1.0, 1.3, 1.0), (0.93, 0.8, 0.55)):     # dos paredes de luz
            glBegin(GL_QUAD_STRIP)
            for i in range(25):
                a = math.pi + math.pi * i / 24
                x, z = math.cos(a) * radio, math.sin(a) * radio
                glColor3f(*(c * k for c in claro))      # abajo brilla...
                glVertex3f(x, 0.0, z)
                glColor3f(0.0, 0.0, 0.0)                # ...arriba no suma nada (mezcla aditiva)
                glVertex3f(x, alto, z)
            glEnd()
        glBegin(GL_QUAD_STRIP)                          # anillo plano sobre el piso
        for i in range(25):
            a = math.pi + math.pi * i / 24
            glColor3f(0.0, 0.0, 0.0)
            glVertex3f(math.cos(a) * 0.82, 0.0, math.sin(a) * 0.82)
            glColor3f(*claro)
            glVertex3f(math.cos(a), 0.0, math.sin(a))
        glEnd()

    # ------------------------------------------------------------ acciones del jugador
    def mover(self, paso):
        self.aprendiz.mover(paso)

    def ir_a(self, carril):
        self.aprendiz.ir_a(carril)

    def listo(self, indice):
        return self.espera[indice] <= 0.0

    def lanzar(self, indice):
        """Lanza el hechizo 0-3 si ya pasó su tiempo de espera. Regresa True si salió."""
        if not self.listo(indice):
            return False
        self.espera[indice] = C.HECHIZOS[indice][5]
        a = self.aprendiz
        a.lanzar(indice)
        if indice == 0:
            x, y, z = a.mano_derecha()
            self.hechizos.append(Fuego(x_carril(a.carril), y, z - 0.4))
        elif indice == 1:
            self.hechizos = [h for h in self.hechizos if not isinstance(h, Escudo)]
            self.hechizos.append(Escudo())
        elif indice == 2:
            objetivo = self.mas_cercano(a.carril)
            z = objetivo.z if objetivo else -14.0
            self.hechizos.append(Rayo(x_carril(a.carril), z, objetivo, self.rng))
        else:
            self.hechizos.append(Onda(a.x, -0.6))
        return True

    def mas_cercano(self, carril, alcance=-70.0):
        candidatos = [r for r in self.rivales if r.estado in ACTIVOS and r.carril == carril and r.z > alcance]
        return max(candidatos, key=lambda r: r.z) if candidatos else None

    # ------------------------------------------------------------ interacción
    def golpear(self, rival, indice):
        """Hechizo correcto: el enemigo se rompe. Equivocado: solo retrocede (las reglas completas, en el Avance 4)."""
        if rival.estado not in ACTIVOS:
            return
        correcto = C.HECHIZOS[indice][4] == rival.tipo
        if correcto:
            self.romper(rival)
        else:
            rival.empuje = 7.0 if rival.tipo != "gigante" else 2.5
            rival.golpe = 0.35

    def romper(self, rival):
        rival.estado, rival.t = "roto", 0.0
        self.rotos += 1
        y = rival.altura + (0.4 if rival.tipo == "flecha" else 1.2)
        cuantos = 9 if rival.tipo == "enjambre" else 14
        for _ in range(cuantos):
            self.fragmentos.append(Fragmento(self.rng, rival.x, y, rival.z, 1.3 if rival.tipo == "enjambre" else 1.0))
        self.destello(rival.x, y, rival.z, C.MORADO, 2.4, 0.5)

    def destello(self, x, y, z, color, tam, duracion):
        self.destellos.append([x, y, z, color, tam, duracion, 0.0])

    def realce_antorcha(self, x, z):
        """Las antorchas se avivan cuando pasa la bola de fuego o la onda (interacción con el escenario)."""
        k = 1.0
        for h in self.hechizos:
            if isinstance(h, Fuego):
                d = math.hypot(h.x - x, h.z - z)
                if d < 4.0:
                    k = max(k, 1.0 + 0.7 * (1.0 - d / 4.0))
        for cx, cz, radio in self.pulsos:
            if abs(math.hypot(x - cx, z - cz) - radio) < 2.0:
                k = max(k, 1.6)
        return k

    # ------------------------------------------------------------ cada cuadro
    def _reaparecer(self, rival):
        """Vuelve a salir del portal en un carril donde no haya otro enemigo recién salido."""
        libres = [c for c in (-1, 0, 1)
                  if not any(o is not rival and o.carril == c and o.visible and o.z < C.Z_APARECER + 10 for o in self.rivales)]
        rival.carril = self.rng.choice(libres or [-1, 0, 1])
        rival.x = x_carril(rival.carril)
        rival.z = C.Z_APARECER
        rival.estado, rival.t = "aparece", 0.0
        rival.empuje, rival.golpe = 0.0, 0.0

    def actualizar(self, dt):
        self.t += dt
        self.pulsos = []
        self.aprendiz.actualizar(dt)
        self.espera = [max(0.0, e - dt) for e in self.espera]

        if not self.gigante_listo and self.t >= 16.0:      # el jefe sale del portal creciendo
            self.gigante_listo = True
            self.rivales.append(Rival("gigante", 0, C.Z_APARECER - 3.0, 0.0, "aparece"))

        for r in self.rivales:
            r.t += dt
            r.golpe = max(0.0, r.golpe - dt)
            if r.estado == "aparece" and r.t >= r.duracion_aparecer:
                r.estado, r.t = "avanza", 0.0
            elif r.estado == "avanza":
                r.z += (r.velocidad - r.empuje) * dt            # TRASLACIÓN hacia la línea de defensa
                r.empuje *= math.exp(-5.0 * dt)
                r.paso += dt * r.velocidad * 3.4                # fase de la caminata
                if r.z >= C.Z_LINEA_DEFENSA - 0.3:
                    r.estado, r.t = "llega", 0.0
                    self.destello_linea = 1.0
            elif r.estado == "llega" and r.t >= 0.9:
                r.estado, r.t = "espera", 0.0
            elif r.estado in ("espera", "roto") and r.t >= (6.0 if r.tipo == "gigante" else 1.3):
                self._reaparecer(r)

        self.hechizos = [h for h in self.hechizos if h.actualizar(dt, self)]
        self.fragmentos = [f for f in self.fragmentos if f.actualizar(dt)]
        for d in self.destellos:
            d[6] += dt
        self.destellos = [d for d in self.destellos if d[6] < d[5]]
        for m in self.marcas:
            m[2] += dt
        self.marcas = [m for m in self.marcas if m[2] < 3.0]
        self.destello_linea = max(0.0, self.destello_linea - dt * 1.4)
        self.temblor = max(0.0, self.temblor - dt)

    # ------------------------------------------------------------ dibujar
    def dibujar(self, t, efectos):
        estado.modo_iluminado()
        for r in self.rivales:
            if not r.visible:
                continue
            modelo = self.modelos[r.tipo]
            dy, escala, giro = r.transformacion()
            modelo.paso = r.paso if (r.estado == "avanza" and modelo.camina) else None
            glPushMatrix()
            glTranslatef(r.x, r.altura + dy, r.z)                   # traslación
            if giro:
                glRotatef(giro, 0, 1, 0)                            # rotación al irse
            if r.golpe > 0:
                glRotatef(14.0 * math.sin(r.golpe * 40.0), 0, 0, 1)  # tiembla al recibir un golpe
            glScalef(escala, escala, escala)                        # escalamiento al aparecer / irse
            modelo.dibujar(t, efectos, r.fase)
            glPopMatrix()
            modelo.paso = None
            if r.golpe > 0:
                efectos.halo_mundo(r.x, r.altura + 1.2, r.z, 1.4, (1.0, 0.9, 1.0), r.golpe * 2.0)
            radio = 3.6 if r.tipo == "gigante" else 1.6
            efectos.mancha(r.x, r.z + 0.2, radio * escala, C.MORADO, 0.28)   # su brillo se ve en el piso

        for h in self.hechizos:
            if isinstance(h, Escudo):
                h.dibujar(t, efectos, self)
            elif not isinstance(h, Onda):
                h.dibujar(t, efectos)

        estado.modo_iluminado()
        for f in self.fragmentos:
            s = f.tam * min(1.0, f.vida / 0.4)
            glPushMatrix()
            glTranslatef(f.x, f.y, f.z)
            glRotatef(f.giro, *f.eje)
            glScalef(s, s, s)
            glCallList(self.lista_fragmento)
            glPopMatrix()

        for x, y, z, color, tam, duracion, edad in self.destellos:
            k = 1.0 - edad / duracion
            efectos.halo_mundo(x, y, z, tam * (0.6 + 0.6 * (1 - k)), color, k)
        for x, z, edad in self.marcas:                  # la cantera queda brillando donde cayó el rayo
            efectos.mancha(x, z, 1.8, C.HECHIZO_RAYO, 0.5 * (1.0 - edad / 3.0))

        ondas = [h for h in self.hechizos if isinstance(h, Onda)]
        if ondas:
            estado.modo_emisivo()
            glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
            glEnable(GL_BLEND)
            glBlendFunc(GL_CONSTANT_COLOR, GL_ONE)
            glDepthMask(GL_FALSE)
            for h in ondas:
                h.dibujar_brillo(self)
            glDepthMask(GL_TRUE)
            glDisable(GL_BLEND)
            estado.modo_iluminado()


# ====================================================================== piloto automático

class Autopiloto:
    """Juega solo: se pone en el carril del enemigo más cercano y usa el hechizo correcto.
    Sirve para medir los FPS con todo en movimiento y para grabar la demostración."""
    HECHIZO_PARA = {fila[4]: i for i, fila in enumerate(C.HECHIZOS)}

    def __init__(self, semilla=3):
        self.rng = random.Random(semilla)
        self.t = 0.0

    def actualizar(self, dt, partida):
        self.t += dt
        if self.t < 0.18:
            return
        self.t = 0.0
        a = partida.aprendiz
        amenazas = sorted((r for r in partida.rivales if r.estado == "avanza" and r.z > -46 and r.tipo != "gigante"),
                          key=lambda r: -r.z)
        if not amenazas:
            return
        r = amenazas[0]
        a.ir_a(r.carril)
        if abs(a.x - x_carril(r.carril)) > 0.35:
            return
        indice = self.HECHIZO_PARA[r.tipo]
        if r.tipo == "flecha" and r.z < -7.0:
            return                      # el escudo se pone cuando la flecha ya está cerca
        if r.tipo == "enjambre" and r.z < -C.RADIO_ONDA * 0.85:
            return
        if self.rng.random() < 0.85:
            partida.lanzar(indice)
