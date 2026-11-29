"""Interruptores de la demostración (se cambian con el teclado) y modos de dibujo."""
from OpenGL.GL import (GL_FOG, GL_LIGHTING, GL_FRONT_AND_BACK, GL_LINE, GL_FILL,
                       glEnable, glDisable, glPolygonMode)

niebla = True      # N
texturas = True    # T
malla = False      # M: ver los polígonos (alambre)
luces = True       # L: luces puntuales de los hechizos en la noche (nivel 3)


def modo_iluminado():
    """Para objetos normales: les afecta la luz y la niebla."""
    glEnable(GL_LIGHTING)
    if niebla:
        glEnable(GL_FOG)
    else:
        glDisable(GL_FOG)


def modo_emisivo(con_niebla=False):
    """Para cosas que brillan solas (ojos, grietas, fuego): sin luz."""
    glDisable(GL_LIGHTING)
    if con_niebla and niebla:
        glEnable(GL_FOG)
    else:
        glDisable(GL_FOG)


def modo_poligonos():
    """Relleno normal o solo las aristas (alambre), según la tecla M."""
    glPolygonMode(GL_FRONT_AND_BACK, GL_LINE if malla else GL_FILL)
