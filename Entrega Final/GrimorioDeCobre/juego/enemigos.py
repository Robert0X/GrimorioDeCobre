"""Enemigos de obsidiana. Todos miran hacia +Z (hacia el aprendiz).

Cada enemigo tiene dos listas de visualización:
  - cuerpo: obsidiana con textura y brillo especular (se ve como vidrio)
  - brillo: ojos y grietas que brillan solos (sin iluminación)

| Enemigo       | Lo vence          | Tecla | Gesto        |
| Guerrero      | lanza de fuego    | 1     | índice       |
| Flecha        | escudo de cobre   | 2     | puño         |
| Portaescudo   | rayo              | 3     | V            |
| Enjambre      | onda              | 4     | palma        |
| Gigante (jefe)| runas en orden    | -     | combinación  |

Avance 3: los guerreros caminan (piernas jerárquicas) y todos avanzan hacia la
línea de defensa; la lógica del movimiento está en partida.py.
"""
import math

import numpy as np
from OpenGL.GL import (GL_FRONT_AND_BACK, GL_LINE, GL_LINE_LOOP, GL_LINE_STRIP, GL_LINES, GL_QUADS,
                       GL_TEXTURE_2D, glBegin, glBindTexture, glCallList, glColor3f, glEnd, glLineWidth,
                       glPolygonMode, glPopMatrix, glPushMatrix, glRotatef, glScalef, glTranslatef, glVertex3f)

from . import config as C
from . import estado
from .geometria import Malla, bipiramide, compilar, losa, material, prisma, transformar

BRILLO_OBSIDIANA = ((0.75, 0.68, 0.95), 42)


# ----------------------------------------------------------------- modelos (mallas)

CADERA = 0.95          # altura de la cadera: las piernas giran desde aquí al caminar
X_PIERNA = 0.19


def malla_pierna():
    """Una pierna con el origen en la cadera (cuelga hacia abajo), para poder girarla."""
    return prisma(0.13, 0.10, CADERA, 5, giro=18, rep_v=1.5, y0=-CADERA)


def malla_guerrero(con_piernas=True):
    """Guerrero de obsidiana (2.4 m): piernas, torso que se abre hacia los hombros, púas y cuchillas.
    Sin piernas cuando se van a animar aparte (modelo jerárquico: cadera -> pierna)."""
    m = Malla()
    if con_piernas:
        for lado in (-1, 1):
            m.agregar(malla_pierna(), pos=(lado * X_PIERNA, CADERA, 0.0))
    m.agregar(prisma(0.27, 0.24, 0.20, 5, giro=18), pos=(0.0, 0.90, 0.0))
    m.agregar(prisma(0.25, 0.45, 0.62, 6, rep_u=2), pos=(0.0, 1.08, 0.0))
    m.agregar(prisma(0.09, 0.09, 0.14, 5), pos=(0.0, 1.69, 0.0))
    m.agregar(bipiramide(0.17, 0.12, 0.38, 5, giro=54), pos=(0.0, 1.92, 0.0))      # cabeza
    m.agregar(bipiramide(0.05, 0.02, 0.24, 4), pos=(0.0, 2.27, 0.0))               # cresta
    for lado in (-1, 1):
        m.agregar(prisma(0.16, 0.12, 0.18, 5, giro=18), pos=(lado * 0.43, 1.55, 0.0))
        m.agregar(bipiramide(0.10, 0.06, 0.42, 4), pos=(lado * 0.47, 1.70, 0.0), giro_z=-lado * 38)
        m.agregar(prisma(0.085, 0.072, 0.62, 5, y0=-0.62), pos=(lado * 0.47, 1.60, 0.0), giro_z=lado * 8)
        m.agregar(bipiramide(0.075, 0.06, 0.62, 4), pos=(lado * 0.56, 0.98, 0.02), giro_x=180)
    return m


def _ojos(y=1.95, z=0.135, separacion=0.055, tam=0.036):
    """Dos rombos que brillan (se dibujan sin luz)."""
    glColor3f(*C.OJOS)
    glBegin(GL_QUADS)
    for lado in (-1, 1):
        x = lado * separacion
        glVertex3f(x - tam, y, z)
        glVertex3f(x, y - tam * 0.6, z)
        glVertex3f(x + tam, y, z)
        glVertex3f(x, y + tam * 0.6, z)
    glEnd()


def _linea(puntos, color, ancho=2.0):
    glLineWidth(ancho)
    glColor3f(*color)
    glBegin(GL_LINE_STRIP)
    for p in puntos:
        glVertex3f(*p)
    glEnd()
    glLineWidth(1.0)


def _grietas_guerrero(con_piernas=True):
    rng = np.random.default_rng(11)
    # grieta del pecho (cara frontal del torso: distancia = radio * cos 30°)
    pecho = []
    for y in (1.10, 1.24, 1.38, 1.52, 1.66):
        r = 0.25 + 0.20 * (y - 1.08) / 0.62
        pecho.append((rng.uniform(-0.07, 0.07), y, r * 0.866 + 0.012))
    _linea(pecho, C.MORADO)
    if con_piernas:
        for lado in (-1, 1):
            glPushMatrix()
            glTranslatef(lado * X_PIERNA, CADERA, 0.0)
            _grieta_pierna()
            glPopMatrix()


def _grieta_pierna():
    """Grieta en la arista del frente de una pierna (coordenadas con el origen en la cadera)."""
    puntos = [(dx, y - CADERA, 0.13 - 0.03 * y / CADERA + 0.012)
              for dx, y in ((0.02, 0.08), (-0.02, 0.30), (0.025, 0.52), (-0.01, 0.74))]
    _linea(puntos, C.MORADO, 1.6)


class Enemigo:
    """Base: cuerpo de obsidiana + parte brillante + halo en los ojos.

    Los guerreros (y el portaescudo y el gigante) tienen las piernas en listas aparte:
    al caminar, cada pierna gira desde la cadera (glRotatef) y el cuerpo sube, baja y se mece.
    'paso' es la fase de la caminata (en radianes); None = parado.
    """
    altura_halo = 1.95
    tam_halo = 0.16
    color_halo = C.MORADO
    camina = False
    camina_lista = False      # True en las subclases con piernas aparte (no se dibujan grietas en el cuerpo)

    def __init__(self, tex, malla, piernas=False):
        self.tex = tex
        self.paso = None
        self.lista_cuerpo = compilar(self._dibujar_cuerpo, malla)
        self.lista_brillo = compilar(self._dibujar_brillo)
        if piernas:
            self.camina = True
            self.lista_pierna = compilar(self._dibujar_cuerpo, malla_pierna())
            self.lista_grieta_pierna = compilar(self._dibujar_grieta_pierna)

    def _dibujar_cuerpo(self, malla):
        glBindTexture(GL_TEXTURE_2D, self.tex["obsidiana"])
        material(*BRILLO_OBSIDIANA)
        malla.dibujar()
        material()

    def _dibujar_brillo(self):
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        _ojos()
        _grietas_guerrero(con_piernas=not self.camina_lista)

    def _dibujar_grieta_pierna(self):
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        _grieta_pierna()

    def dibujar(self, t, efectos, fase=0.0):
        flota = 0.04 * math.sin(t * 1.6 + fase)
        glPushMatrix()
        glTranslatef(0.0, flota, 0.0)
        self._partes(t, efectos, fase)
        glPopMatrix()

    def _piernas(self):
        """Modelo jerárquico: cadera -> pierna. Cada pierna gira hacia adelante o atrás."""
        angulo = 0.0 if self.paso is None else 24.0 * math.sin(self.paso)
        for lado in (-1, 1):
            glPushMatrix()
            glTranslatef(lado * X_PIERNA, CADERA, 0.0)
            glRotatef(lado * angulo, 1, 0, 0)
            estado.modo_iluminado()
            glCallList(self.lista_pierna)
            estado.modo_emisivo()
            glCallList(self.lista_grieta_pierna)
            glPopMatrix()

    def _partes(self, t, efectos, fase):
        estado.modo_iluminado()
        if self.camina:
            self._piernas()
            glPushMatrix()
            if self.paso is not None:                 # al caminar el cuerpo rebota y se mece
                glTranslatef(0.0, 0.05 * abs(math.sin(self.paso)), 0.0)
                glRotatef(3.0 * math.sin(self.paso), 0, 0, 1)
        estado.modo_iluminado()
        glCallList(self.lista_cuerpo)
        estado.modo_emisivo()
        glCallList(self.lista_brillo)
        estado.modo_iluminado()
        efectos.halo_aqui(self.altura_halo, self.tam_halo, self.color_halo, 0.55 + 0.2 * math.sin(t * 3 + fase))
        if self.camina:
            self._extras(t, efectos, fase)
            glPopMatrix()

    def _extras(self, t, efectos, fase):
        """Lo que va pegado al cuerpo (se mece con él)."""


class Guerrero(Enemigo):
    camina_lista = True

    def __init__(self, tex):
        super().__init__(tex, malla_guerrero(con_piernas=False), piernas=True)


class Portaescudo(Enemigo):
    """Guerrero con un escudo pentagonal que resiste el fuego; la runa azul indica que se vence con el rayo."""
    ESCUDO = [(-0.50, 0.0), (0.50, 0.0), (0.62, 0.85), (0.0, 1.35), (-0.62, 0.85)]
    POS_ESCUDO = (-0.05, 0.42, 0.58)

    camina_lista = True

    def __init__(self, tex):
        m = malla_guerrero(con_piernas=False)
        m.agregar(losa(self.ESCUDO, 0.12), pos=self.POS_ESCUDO, giro_x=-6)
        super().__init__(tex, m, piernas=True)

    def _dibujar_brillo(self):
        super()._dibujar_brillo()
        # runa de rayo y orilla del escudo, en azul
        def en_escudo(puntos):
            return transformar([(x, y, 0.07) for x, y in puntos], pos=self.POS_ESCUDO, giro_x=-6)
        _linea(en_escudo([(0.10, 1.12), (-0.12, 0.72), (0.06, 0.72), (-0.10, 0.28)]), C.HECHIZO_RAYO, 3.0)
        orilla = en_escudo([(x * 0.9, y * 0.9 + 0.06) for x, y in self.ESCUDO] + [(self.ESCUDO[0][0] * 0.9, 0.06)])
        _linea(orilla, C.HECHIZO_RAYO, 1.6)

    def _extras(self, t, efectos, fase):
        glPushMatrix()
        glTranslatef(*self.POS_ESCUDO)
        efectos.halo_aqui(0.7, 0.55, C.HECHIZO_RAYO, 0.22)
        glPopMatrix()


class Flecha(Enemigo):
    """Flecha de obsidiana en vuelo. Apunta hacia +Z."""
    altura_halo = 0.0
    tam_halo = 0.35

    def __init__(self, tex):
        m = Malla()
        m.agregar(bipiramide(0.09, 0.40, 0.95, 6), giro_x=90)
        for i in range(3):
            aleta = bipiramide(0.035, 0.02, 0.26, 3)
            m.agregar(aleta, pos=(0, 0, -0.30), giro_z=i * 120, giro_x=-60)
        super().__init__(tex, m)

    def _dibujar_brillo(self):
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        glLineWidth(3.0)
        glBegin(GL_LINES)
        glColor3f(*C.MORADO)
        glVertex3f(0, 0, 0.6)
        glVertex3f(0, 0, -0.4)
        glColor3f(*C.MORADO)
        glVertex3f(0, 0, -0.4)
        glColor3f(0.12, 0.06, 0.20)
        glVertex3f(0, 0, -2.2)          # estela que se apaga
        glEnd()
        glLineWidth(1.0)

    def dibujar(self, t, efectos, fase=0.0):
        glPushMatrix()
        glTranslatef(0.0, 0.06 * math.sin(t * 2.0 + fase), 0.0)
        glRotatef(t * 140 + fase * 30, 0, 0, 1)        # gira sobre su eje
        self._partes(t, efectos, fase)
        glPopMatrix()


class Enjambre(Enemigo):
    """Nube de esquirlas que giran alrededor de un centro. Se dibujan dos veces: rellenas y en contorno verde."""
    def __init__(self, tex):
        self.tex = tex
        esquirla = bipiramide(0.10, 0.06, 0.26, 3)
        contorno = Malla().agregar(esquirla, tinte=C.HECHIZO_ONDA)
        self.lista_contorno = compilar(self._dibujar_contorno, contorno)
        super().__init__(tex, esquirla)

    def _dibujar_contorno(self, malla):
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        malla.dibujar()

    def _dibujar_brillo(self):
        pass

    def _posiciones(self, t, fase):
        for i in range(9):
            giro = t * 70 + i * 40 + fase * 20
            radio = 0.42 + 0.18 * math.sin(i * 1.7)
            alto = 1.05 + 0.38 * math.sin(t * 2.0 + i * 0.9)
            yield giro, radio, alto, t * 190 + i * 37

    def dibujar(self, t, efectos, fase=0.0):
        posiciones = list(self._posiciones(t, fase))
        estado.modo_iluminado()
        for giro, radio, alto, vuelta in posiciones:
            glPushMatrix()
            glRotatef(giro, 0, 1, 0)
            glTranslatef(radio, alto, 0)
            glRotatef(vuelta, 1, 0.3, 0)
            glCallList(self.lista_cuerpo)
            glPopMatrix()
        estado.modo_emisivo()
        glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)
        glLineWidth(1.5)
        for giro, radio, alto, vuelta in posiciones:
            glPushMatrix()
            glRotatef(giro, 0, 1, 0)
            glTranslatef(radio, alto, 0)
            glRotatef(vuelta, 1, 0.3, 0)
            glScalef(1.03, 1.03, 1.03)
            glCallList(self.lista_contorno)
            glPopMatrix()
        glLineWidth(1.0)
        estado.modo_poligonos()
        estado.modo_iluminado()
        glPushMatrix()
        glTranslatef(0, 1.05, 0)
        efectos.halo_aqui(0.0, 0.85, C.HECHIZO_ONDA, 0.32 + 0.08 * math.sin(t * 3 + fase))
        glPopMatrix()


class Gigante(Enemigo):
    """El jefe: el mismo modelo del guerrero escalado 2.4 veces (glScalef) con tres runas en el pecho."""
    ESCALA = 2.4
    RUNAS = ((1.55, C.HECHIZO_FUEGO), (1.36, C.HECHIZO_RAYO), (1.17, C.HECHIZO_ONDA))

    camina_lista = True

    def __init__(self, tex):
        m = malla_guerrero(con_piernas=False)
        for x in (-0.12, 0.0, 0.12):            # corona de tres picos
            m.agregar(bipiramide(0.05, 0.02, 0.30 if x == 0 else 0.22, 4), pos=(x, 2.22, 0.0), giro_z=-x * 120)
        super().__init__(tex, m, piernas=True)

    def _dibujar_brillo(self):
        super()._dibujar_brillo()
        glLineWidth(2.5)
        for i, (y, color) in enumerate(self.RUNAS):
            z = (0.25 + 0.20 * (y - 1.08) / 0.62) * 0.866 + 0.015
            glColor3f(*color)
            glBegin(GL_LINE_LOOP)                 # círculo de la runa
            for k in range(16):
                a = 2 * math.pi * k / 16
                glVertex3f(0.075 * math.cos(a), y + 0.075 * math.sin(a), z)
            glEnd()
            glBegin(GL_LINE_STRIP)               # símbolo: fuego, rayo u onda
            if i == 0:
                simbolo = [(-0.03, -0.035), (0.0, 0.04), (0.03, -0.035), (-0.03, -0.035)]
            elif i == 1:
                simbolo = [(0.02, 0.045), (-0.02, 0.0), (0.02, 0.0), (-0.02, -0.045)]
            else:
                simbolo = [(-0.045, 0.0), (-0.022, 0.025), (0.0, 0.0), (0.022, -0.025), (0.045, 0.0)]
            for x, dy in simbolo:
                glVertex3f(x, y + dy, z + 0.002)
            glEnd()
        glLineWidth(1.0)

    def dibujar(self, t, efectos, fase=0.0):
        glPushMatrix()
        glTranslatef(0.0, 0.05 * math.sin(t * 1.1 + fase), 0.0)
        glScalef(self.ESCALA, self.ESCALA, self.ESCALA)
        self._partes(t, efectos, fase)
        glPopMatrix()

    runas_rotas = 0           # Avance 4: lo pone la partida; las rotas se apagan y la siguiente late

    def _extras(self, t, efectos, fase):
        for i, (y, color) in enumerate(self.RUNAS):
            if i < self.runas_rotas:
                continue                                  # runa rota: ya no brilla
            z = (0.25 + 0.20 * (y - 1.08) / 0.62) * 0.866
            siguiente = i == self.runas_rotas
            glPushMatrix()
            glTranslatef(0.0, y, z)
            if siguiente:
                efectos.halo_aqui(0.0, 0.26, color, 0.7 + 0.3 * math.sin(t * 6.0))
            else:
                efectos.halo_aqui(0.0, 0.16, color, 0.35)
            glPopMatrix()


# ----------------------------------------------------------------- la primera oleada (escena del Avance 2)

POSICIONES_INICIALES = [  # (tipo, x, y, z, fase). En el Avance 3 avanzan desde aquí (ver partida.py)
    ("flecha", -3.0, 1.45, -10.0, 0.4),
    ("guerrero", 0.0, 0.0, -17.0, 0.0),
    ("enjambre", 3.0, 0.0, -22.0, 1.0),
    ("portaescudo", -3.0, 0.0, -27.0, 2.0),
    ("guerrero", 3.0, 0.0, -38.0, 1.7),
    ("portaescudo", 0.0, 0.0, -50.0, 0.9),
    ("guerrero", -3.0, 0.0, -62.0, 2.4),
    ("guerrero", 0.0, 0.0, -80.0, 3.1),
    ("guerrero", 3.0, 0.0, -92.0, 0.3),
]
