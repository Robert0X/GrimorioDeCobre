"""Efectos de luz: llamas, halos y manchas de luz en el piso.

- Llama: tres conos que se suman (mezcla aditiva) y tiemblan con senos.
- Halo: un cuadrado con un degradado redondo que SIEMPRE mira a la cámara
  (billboard). Se dibuja en coordenadas de la cámara: se toma el centro del
  objeto ya transformado y se arma el cuadrado alrededor de ese punto.
- Mancha de luz: el mismo degradado acostado sobre el camino, debajo de cada
  antorcha, para que el piso se vea iluminado.

Todo esto se dibuja al final del cuadro, sin escribir en el búfer de
profundidad, para que no tape a nada.
"""
import math

import numpy as np
from OpenGL.GL import (GL_BLEND, GL_CONSTANT_COLOR, GL_FOG, GL_LIGHTING, GL_MODELVIEW,
                       GL_MODELVIEW_MATRIX, GL_ONE, GL_POLYGON_OFFSET_FILL, GL_QUADS, GL_SRC_ALPHA,
                       GL_TEXTURE_2D, GL_FALSE, GL_TRUE,
                       glBegin, glBindTexture, glBlendColor, glBlendFunc, glCallList, glColor4f,
                       glDepthMask, glDisable, glEnable, glEnd, glGetFloatv, glLoadIdentity, glLoadMatrixf,
                       glMatrixMode, glPolygonOffset, glRotatef, glScalef, glTexCoord2f, glVertex3f)

from . import config as C
from .geometria import Malla, bipiramide, compilar


class Efectos:
    def __init__(self, tex):
        self.tex = tex
        self.lista_llama = compilar(self._modelo_llama)
        self.vista = np.identity(4, dtype=np.float32)
        self.ojo = np.zeros(3)
        self.llamas = []        # (matriz, escala_x, escala_y, inclinacion, intensidad)
        self.halos = []         # (x, y, z en coordenadas de cámara, tamaño, r, g, b)
        self.manchas = []       # (x, z, radio, r, g, b) en coordenadas del mundo
        self.manchas_extra = []

    # ------------------------------------------------------------- modelo
    def _modelo_llama(self):
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        m = Malla()
        m.agregar(bipiramide(0.17, 0.12, 0.62, 7, color=(0.85, 0.28, 0.06)))
        m.agregar(bipiramide(0.12, 0.08, 0.46, 6, color=(0.85, 0.50, 0.12)), giro_y=20)
        m.agregar(bipiramide(0.07, 0.05, 0.28, 5, color=(0.80, 0.76, 0.45)), giro_y=40)
        m.dibujar()

    # ------------------------------------------------------------- cada cuadro
    def iniciar_cuadro(self, ojo):
        """Se llama justo después de colocar la cámara: guarda la matriz de vista."""
        self.vista = np.array(glGetFloatv(GL_MODELVIEW_MATRIX), dtype=np.float32).reshape(4, 4)
        self.ojo = np.asarray(ojo, float)
        self.llamas.clear()
        self.halos.clear()
        self.manchas_extra.clear()

    def a_camara(self, x, y, z):
        """Convierte un punto del mundo a coordenadas de la cámara (multiplica por la matriz de vista)."""
        return np.array([x, y, z, 1.0]) @ self.vista

    def llama(self, t, fase, escala=1.0, intensidad=1.0):
        """Registra una llama en la posición actual (la que dejaron glTranslatef/glRotatef)."""
        m = np.array(glGetFloatv(GL_MODELVIEW_MATRIX), dtype=np.float32).reshape(4, 4)
        sy = escala * (1.0 + 0.16 * math.sin(t * 13 + fase * 1.3) + 0.08 * math.sin(t * 29 + fase * 2.1))
        sx = escala * (1.0 + 0.06 * math.sin(t * 11 + fase))
        inclina = 5.0 * math.sin(t * 7 + fase)
        self.llamas.append((m, sx, sy, inclina, intensidad))
        brillo = 0.55 + 0.08 * math.sin(t * 17 + fase)
        self._halo_desde(m, 0.25 * escala, 1.0 * escala, C.FUEGO, brillo * intensidad)

    def halo_aqui(self, dy, tam, color, intensidad):
        """Halo en la posición actual, subido 'dy' en el eje Y local."""
        m = np.array(glGetFloatv(GL_MODELVIEW_MATRIX), dtype=np.float32).reshape(4, 4)
        self._halo_desde(m, dy, tam, color, intensidad)

    def halo_mundo(self, x, y, z, tam, color, intensidad):
        p = self.a_camara(x, y, z)
        self.halos.append((p[0], p[1], p[2], tam, color[0] * intensidad, color[1] * intensidad,
                           color[2] * intensidad))

    def _halo_desde(self, m, dy, tam, color, intensidad):
        # Fila 3 = origen local en coordenadas de cámara; fila 1 = eje Y local.
        c = m[3, :3] + m[1, :3] * dy
        escala = float(np.linalg.norm(m[1, :3]))       # por si el objeto está escalado (gigante)
        self.halos.append((c[0], c[1], c[2], tam * escala, color[0] * intensidad, color[1] * intensidad,
                           color[2] * intensidad))

    def mancha(self, x, z, radio, color, intensidad=1.0):
        self.manchas_extra.append((x, z, radio, color[0] * intensidad, color[1] * intensidad,
                                   color[2] * intensidad))

    # ------------------------------------------------------------- dibujar
    def _desvanecer(self, distancia, usar_niebla):
        """Imita la niebla: lo lejano brilla menos (misma fórmula que GL_EXP2)."""
        if not usar_niebla:
            return 1.0
        return math.exp(-(distancia * C.NIEBLA_DENSIDAD) ** 2)

    def dibujar(self, usar_niebla):
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glDepthMask(GL_FALSE)
        glMatrixMode(GL_MODELVIEW)

        # 1) Manchas de luz sobre el piso (coordenadas del mundo)
        glLoadMatrixf(self.vista)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-2.0, -4.0)            # evita que parpadee con el piso
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)       # mezcla aditiva: la luz se suma
        glBindTexture(GL_TEXTURE_2D, self.tex["halo"])
        glBegin(GL_QUADS)
        for x, z, r, cr, cg, cb in self.manchas + self.manchas_extra:
            k = self._desvanecer(math.dist(self.ojo, (x, 0.0, z)), usar_niebla)
            if k < 0.02:
                continue
            glColor4f(cr * k, cg * k, cb * k, 1.0)
            y = 0.03
            glTexCoord2f(0, 0); glVertex3f(x - r, y, z - r)
            glTexCoord2f(1, 0); glVertex3f(x + r, y, z - r)
            glTexCoord2f(1, 1); glVertex3f(x + r, y, z + r)
            glTexCoord2f(0, 1); glVertex3f(x - r, y, z + r)
        glEnd()
        glDisable(GL_POLYGON_OFFSET_FILL)

        # 2) Llamas: cada una con su matriz guardada; glBlendColor baja su brillo con la distancia
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        glBlendFunc(GL_CONSTANT_COLOR, GL_ONE)
        for m, sx, sy, inclina, intensidad in self.llamas:
            k = self._desvanecer(-float(m[3, 2]), usar_niebla) * intensidad
            glBlendColor(k, k, k, 1.0)
            glLoadMatrixf(m)
            glRotatef(inclina, 0, 0, 1)
            glScalef(sx, sy, sx)
            glCallList(self.lista_llama)

        # 3) Halos: cuadrados en coordenadas de la cámara (siempre de frente)
        glLoadIdentity()
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glBindTexture(GL_TEXTURE_2D, self.tex["halo"])
        glBegin(GL_QUADS)
        for x, y, z, s, cr, cg, cb in self.halos:
            k = self._desvanecer(-z, usar_niebla)
            if k < 0.02 or z > -0.1:
                continue
            glColor4f(cr * k, cg * k, cb * k, 1.0)
            glTexCoord2f(0, 0); glVertex3f(x - s, y - s, z)
            glTexCoord2f(1, 0); glVertex3f(x + s, y - s, z)
            glTexCoord2f(1, 1); glVertex3f(x + s, y + s, z)
            glTexCoord2f(0, 1); glVertex3f(x - s, y + s, z)
        glEnd()

        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glLoadMatrixf(self.vista)
