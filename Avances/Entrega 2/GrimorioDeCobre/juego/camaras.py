"""Cámaras: de juego (tercera persona), libre (para recorrer el escenario) y de vitrina.

Todas terminan en gluLookAt(ojo, centro, arriba): dónde está la cámara,
a dónde mira y cuál es la dirección "arriba".
"""
import math

import pygame
from OpenGL.GLU import gluLookAt

from . import config as C
from .escenario import altura


class Camara:
    nombre = "Cámara"

    def __init__(self):
        self.ojo = list(C.OJO_JUEGO)
        self.centro = list(C.CENTRO_JUEGO)

    def evento(self, e):
        pass

    def actualizar(self, dt, t, teclas):
        pass

    def aplicar(self):
        gluLookAt(*self.ojo, *self.centro, 0.0, 1.0, 0.0)

    def distancia(self):
        return math.dist(self.ojo, self.centro)


class CamaraJuego(Camara):
    """Tercera persona: detrás y arriba del aprendiz. Se mece muy poco para que la escena se sienta viva."""
    nombre = "Cámara de juego"

    def actualizar(self, dt, t, teclas):
        self.ojo = [C.OJO_JUEGO[0] + 0.05 * math.sin(t * 0.5), C.OJO_JUEGO[1] + 0.03 * math.sin(t * 0.8),
                    C.OJO_JUEGO[2]]


class CamaraOrbital(Camara):
    """Gira alrededor de un punto. El mouse (arrastrar) y las flechas la controlan."""

    def __init__(self, objetivo, giro, inclinacion, distancia, minimo=2.0, maximo=120.0):
        super().__init__()
        self.objetivo = list(objetivo)
        self.giro, self.inclinacion, self.dist = giro, inclinacion, distancia
        self.minimo, self.maximo = minimo, maximo
        self.arrastrando = False
        self._calcular()

    def _calcular(self):
        g, i = math.radians(self.giro), math.radians(self.inclinacion)
        self.ojo = [self.objetivo[0] + self.dist * math.cos(i) * math.sin(g),
                    self.objetivo[1] + self.dist * math.sin(i),
                    self.objetivo[2] + self.dist * math.cos(i) * math.cos(g)]
        self.centro = list(self.objetivo)

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.arrastrando = True
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.arrastrando = False
        elif e.type == pygame.MOUSEMOTION and self.arrastrando:
            self.girar(-e.rel[0] * 0.35, e.rel[1] * 0.25)
        elif e.type == pygame.MOUSEWHEEL:
            self.acercar(0.88 ** e.y)

    def girar(self, d_giro, d_inclinacion):
        self.giro = (self.giro + d_giro) % 360
        self.inclinacion = max(-5.0, min(85.0, self.inclinacion + d_inclinacion))

    def acercar(self, factor):
        self.dist = max(self.minimo, min(self.maximo, self.dist * factor))

    def actualizar(self, dt, t, teclas):
        if teclas[pygame.K_LEFT]:
            self.girar(70 * dt, 0)
        if teclas[pygame.K_RIGHT]:
            self.girar(-70 * dt, 0)
        if teclas[pygame.K_UP]:
            self.girar(0, 40 * dt)
        if teclas[pygame.K_DOWN]:
            self.girar(0, -40 * dt)
        if teclas[pygame.K_w]:
            self.acercar(1 - 1.2 * dt)
        if teclas[pygame.K_s]:
            self.acercar(1 + 1.2 * dt)
        self._calcular()


class CamaraLibre(CamaraOrbital):
    """Para recorrer el nivel. A y D mueven el centro adelante y atrás sobre el camino."""
    nombre = "Cámara libre"

    def __init__(self):
        super().__init__((0.0, 1.5, -16.0), 18.0, 20.0, 24.0, minimo=4.0, maximo=110.0)

    def _calcular(self):
        super()._calcular()
        suelo = altura(self.ojo[0], self.ojo[2]) + 1.5      # no atravesar el terreno
        if self.ojo[1] < suelo:
            self.ojo[1] = suelo

    def actualizar(self, dt, t, teclas):
        if teclas[pygame.K_a]:
            self.objetivo[2] = max(-190.0, self.objetivo[2] - 30 * dt)
        if teclas[pygame.K_d]:
            self.objetivo[2] = min(10.0, self.objetivo[2] + 30 * dt)
        super().actualizar(dt, t, teclas)


class CamaraVitrina(CamaraOrbital):
    """Mira un modelo sobre la plataforma. El modelo gira solo; las flechas cambian de modelo."""
    nombre = "Vitrina de modelos"

    def __init__(self):
        super().__init__((0.0, 1.0, 0.0), 0.0, 10.0, 4.0, minimo=1.0, maximo=20.0)

    def encuadrar(self, altura):
        self.objetivo = [0.0, altura * 0.5, 0.0]
        self.dist = 1.35 * altura + 1.2
        self.inclinacion = 10.0
        self._calcular()

    def actualizar(self, dt, t, teclas):
        if teclas[pygame.K_w]:
            self.acercar(1 - 1.2 * dt)
        if teclas[pygame.K_s]:
            self.acercar(1 + 1.2 * dt)
        if teclas[pygame.K_UP]:
            self.girar(0, 40 * dt)
        if teclas[pygame.K_DOWN]:
            self.girar(0, -40 * dt)
        self._calcular()
