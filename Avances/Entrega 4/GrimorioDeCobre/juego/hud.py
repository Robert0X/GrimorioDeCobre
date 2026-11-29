"""Interfaz en 2D encima de la escena (proyección ortogonal).

El texto se escribe con las fuentes de pygame en una imagen, la imagen se
sube como textura y se dibuja en un rectángulo. Cada texto se guarda para
no volver a crearlo en cada cuadro.
"""
import pygame
from OpenGL.GL import (GL_BLEND, GL_CLAMP_TO_EDGE, GL_DEPTH_TEST, GL_FOG, GL_LIGHTING, GL_LINEAR, GL_LINES,
                       GL_MODELVIEW, GL_ONE_MINUS_SRC_ALPHA, GL_PROJECTION, GL_QUADS, GL_RGB, GL_RGBA, GL_SRC_ALPHA,
                       GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_WRAP_S,
                       GL_TEXTURE_WRAP_T, GL_UNPACK_ALIGNMENT, GL_UNSIGNED_BYTE,
                       glBegin, glBindTexture, glBlendFunc, glColor4f, glDeleteTextures, glDisable, glEnable,
                       glEnd, glGenTextures, glLineWidth, glLoadIdentity, glMatrixMode, glOrtho, glPixelStorei,
                       glPopMatrix, glPushMatrix, glTexCoord2f, glTexImage2D, glTexParameteri, glTexSubImage2D,
                       glVertex2f)

TEXTO = (237, 228, 214)
GRIS = (185, 175, 163)
COBRE = (242, 192, 143)
SANS = "segoeui,arial,helvetica,dejavusans"
SERIF = "georgia,timesnewroman,dejavuserif"


class Hud:
    def __init__(self, ancho, alto):
        pygame.font.init()
        self.ancho, self.alto = ancho, alto
        e = alto / 720.0
        self.f_chica = pygame.font.SysFont(SANS, max(14, int(17 * e)))
        self.f_media = pygame.font.SysFont(SANS, max(16, int(21 * e)), bold=True)
        self.f_nombre = pygame.font.SysFont(SANS, max(20, int(30 * e)), bold=True)
        self.f_titulo = pygame.font.SysFont(SERIF, max(36, int(70 * e)), bold=True)
        self.f_sub = pygame.font.SysFont(SANS, max(18, int(26 * e)))
        self.cache = {}
        self.tex_imagen = None
        self.nivel = 1                     # 0 = nada, 1 = FPS y modo, 2 = ayuda completa
        self.fps_texto = ""
        self.fps = 0.0
        self._acumulado, self._cuadros = 0.0, 0

    # ------------------------------------------------------------ FPS
    def registrar(self, dt):
        self._acumulado += dt
        self._cuadros += 1
        if self._acumulado >= 0.5:
            self.fps = self._cuadros / self._acumulado
            self.fps_texto = f"{self.fps:.0f} FPS · {1000.0 / self.fps:.1f} ms por cuadro"
            self._acumulado, self._cuadros = 0.0, 0

    # ------------------------------------------------------------ texto como textura
    def _textura(self, texto, fuente, color):
        clave = (texto, id(fuente), color)
        if clave not in self.cache:
            if len(self.cache) > 300:
                glDeleteTextures([v[0] for v in self.cache.values()])
                self.cache.clear()
            superficie = fuente.render(texto, True, color)
            ancho, alto = superficie.get_size()
            datos = pygame.image.tobytes(superficie, "RGBA", False)
            tex = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, tex)
            glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
            for parametro, valor in ((GL_TEXTURE_MIN_FILTER, GL_LINEAR), (GL_TEXTURE_MAG_FILTER, GL_LINEAR),
                                     (GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE), (GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)):
                glTexParameteri(GL_TEXTURE_2D, parametro, valor)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, ancho, alto, 0, GL_RGBA, GL_UNSIGNED_BYTE, datos)
            self.cache[clave] = (tex, ancho, alto)
        return self.cache[clave]

    def _rect(self, x, y, w, h):
        glBegin(GL_QUADS)
        glTexCoord2f(0, 0); glVertex2f(x, y)
        glTexCoord2f(1, 0); glVertex2f(x + w, y)
        glTexCoord2f(1, 1); glVertex2f(x + w, y + h)
        glTexCoord2f(0, 1); glVertex2f(x, y + h)
        glEnd()

    def texto(self, texto, x, y, fuente, color=TEXTO, alinear="izq", alfa=1.0, sombra=True):
        if not texto:
            return 0
        tex, w, h = self._textura(texto, fuente, color)
        if alinear == "centro":
            x -= w / 2
        elif alinear == "der":
            x -= w
        if sombra:
            tex_s, _, _ = self._textura(texto, fuente, (10, 8, 14))
            glBindTexture(GL_TEXTURE_2D, tex_s)
            glColor4f(1, 1, 1, 0.7 * alfa)
            self._rect(x + 2, y + 2, w, h)
        glBindTexture(GL_TEXTURE_2D, tex)
        glColor4f(1, 1, 1, alfa)
        self._rect(x, y, w, h)
        return h

    def panel(self, x, y, w, h, alfa=0.72, color=(0.06, 0.05, 0.09)):
        glDisable(GL_TEXTURE_2D)
        glColor4f(color[0], color[1], color[2], alfa)
        self._rect(x, y, w, h)
        glEnable(GL_TEXTURE_2D)

    def lineas(self, puntos, color, ancho=2.0, alfa=1.0):
        """Segmentos 2D: puntos = [(x1, y1, x2, y2), ...]."""
        glDisable(GL_TEXTURE_2D)
        glLineWidth(ancho)
        glColor4f(color[0], color[1], color[2], alfa)
        glBegin(GL_LINES)
        for x1, y1, x2, y2 in puntos:
            glVertex2f(x1, y1)
            glVertex2f(x2, y2)
        glEnd()
        glLineWidth(1.0)
        glEnable(GL_TEXTURE_2D)

    def imagen(self, datos, ancho, alto, x, y, w, h, nueva=True):
        """Dibuja una imagen RGB (la vista de la cámara). La textura se crea una vez y se actualiza."""
        if self.tex_imagen is None:
            self.tex_imagen = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, self.tex_imagen)
            for parametro, valor in ((GL_TEXTURE_MIN_FILTER, GL_LINEAR), (GL_TEXTURE_MAG_FILTER, GL_LINEAR),
                                     (GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE), (GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)):
                glTexParameteri(GL_TEXTURE_2D, parametro, valor)
            glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, ancho, alto, 0, GL_RGB, GL_UNSIGNED_BYTE, datos)
        else:
            glBindTexture(GL_TEXTURE_2D, self.tex_imagen)
            if nueva:
                glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
                glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, ancho, alto, GL_RGB, GL_UNSIGNED_BYTE, datos)
        glColor4f(1, 1, 1, 1)
        self._rect(x, y, w, h)

    # ------------------------------------------------------------ modo 2D
    def comenzar(self):
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, self.ancho, self.alto, 0, -1, 1)      # (0,0) arriba a la izquierda
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def terminar(self):
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopMatrix()
