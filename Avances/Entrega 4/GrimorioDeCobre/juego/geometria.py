"""Herramientas para construir modelos 3D con triángulos.

Una Malla guarda triángulos con su normal, coordenadas de textura (u, v) y
color. Se dibuja con arreglos de vértices (glDrawArrays) y se guarda en una
lista de visualización (glNewList) para que cada cuadro sea rápido: la
geometría se manda a la tarjeta una sola vez al iniciar el juego.

Las normales son "planas" (una por triángulo): así cada cara se ilumina
pareja y se obtiene el estilo low-poly del juego.
"""
import math

import numpy as np
from OpenGL.GL import (GL_COLOR_ARRAY, GL_COMPILE, GL_FLOAT, GL_FRONT_AND_BACK,
                       GL_NORMAL_ARRAY, GL_SHININESS, GL_SPECULAR, GL_TEXTURE_COORD_ARRAY,
                       GL_TRIANGLES, GL_VERTEX_ARRAY, glColorPointer, glDisableClientState,
                       glDrawArrays, glEnableClientState, glEndList, glGenLists, glMaterialf,
                       glMaterialfv, glNewList, glNormalPointer, glTexCoordPointer, glVertexPointer)

BLANCO = (1.0, 1.0, 1.0)


def _rgba(color):
    return tuple(color) + (1.0,) if len(color) == 3 else tuple(color)


def rotacion(giro_y=0.0, giro_x=0.0, giro_z=0.0):
    """Matriz 3x3 de rotación (en grados). Se aplica primero Z, luego X y al final Y."""
    y, x, z = (math.radians(a) for a in (giro_y, giro_x, giro_z))
    cy, sy, cx, sx, cz, sz = math.cos(y), math.sin(y), math.cos(x), math.sin(x), math.cos(z), math.sin(z)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return ry @ rx @ rz


def transformar(puntos, pos=(0, 0, 0), escala=1.0, giro_y=0.0, giro_x=0.0, giro_z=0.0):
    """Escala, rota y traslada una lista de puntos (igual que glScalef, glRotatef y glTranslatef)."""
    s = np.broadcast_to(np.asarray(escala, float), (3,))
    r = rotacion(giro_y, giro_x, giro_z)
    return (np.asarray(puntos, float).reshape(-1, 3) * s) @ r.T + np.asarray(pos, float)


class Malla:
    """Conjunto de triángulos listos para dibujarse."""

    def __init__(self):
        self.pos, self.nor, self.uv, self.col = [], [], [], []
        self._arreglos = None

    def __len__(self):
        return len(self.pos) // 3

    def triangulo(self, a, b, c, uv=((0, 0), (1, 0), (0, 1)), color=BLANCO, colores=None,
                  centro=None, arriba=False):
        """Agrega un triángulo. 'centro' sirve para que la normal apunte hacia afuera."""
        a, b, c = np.asarray(a, float), np.asarray(b, float), np.asarray(c, float)
        n = np.cross(b - a, c - a)
        largo = np.linalg.norm(n)
        if largo < 1e-12:
            return                      # triángulo sin área: no se dibuja
        n = n / largo
        if centro is not None and np.dot(n, (a + b + c) / 3.0 - np.asarray(centro, float)) < 0:
            n = -n
        if arriba and n[1] < 0:
            n = -n
        cols = colores if colores is not None else (color, color, color)
        for p, t, k in zip((a, b, c), uv, cols):
            self.pos.append(p)
            self.nor.append(n)
            self.uv.append(t)
            self.col.append(_rgba(k))
        self._arreglos = None

    def cuadro(self, a, b, c, d, uv=((0, 0), (1, 0), (1, 1), (0, 1)), color=BLANCO, colores=None,
               centro=None, arriba=False):
        """Un cuadrilátero = dos triángulos."""
        k = colores if colores is not None else (color,) * 4
        self.triangulo(a, b, c, (uv[0], uv[1], uv[2]), colores=(k[0], k[1], k[2]), centro=centro, arriba=arriba)
        self.triangulo(a, c, d, (uv[0], uv[2], uv[3]), colores=(k[0], k[2], k[3]), centro=centro, arriba=arriba)

    def agregar(self, otra, pos=(0, 0, 0), escala=1.0, giro_y=0.0, giro_x=0.0, giro_z=0.0, tinte=None):
        """Copia otra malla ya transformada (escala -> rotación -> traslación)."""
        if not otra.pos:
            return self
        s = np.broadcast_to(np.asarray(escala, float), (3,))
        r = rotacion(giro_y, giro_x, giro_z)
        p = (np.array(otra.pos) * s) @ r.T + np.asarray(pos, float)
        n = (np.array(otra.nor) / s) @ r.T          # las normales usan la escala inversa
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        c = np.array(otra.col)
        if tinte is not None:
            c = c * np.array(_rgba(tinte))
        self.pos.extend(p)
        self.nor.extend(n)
        self.uv.extend(otra.uv)
        self.col.extend(c)
        self._arreglos = None
        return self

    def arreglos(self):
        if self._arreglos is None:
            self._arreglos = (np.array(self.pos, np.float32).reshape(-1, 3),
                              np.array(self.nor, np.float32).reshape(-1, 3),
                              np.array(self.uv, np.float32).reshape(-1, 2),
                              np.array(self.col, np.float32).reshape(-1, 4))
        return self._arreglos

    def dibujar(self):
        """Dibuja todos los triángulos con una sola llamada (glDrawArrays)."""
        if not self.pos:
            return
        p, n, t, c = self.arreglos()
        for estado in (GL_VERTEX_ARRAY, GL_NORMAL_ARRAY, GL_TEXTURE_COORD_ARRAY, GL_COLOR_ARRAY):
            glEnableClientState(estado)
        glVertexPointer(3, GL_FLOAT, 0, p)
        glNormalPointer(GL_FLOAT, 0, n)
        glTexCoordPointer(2, GL_FLOAT, 0, t)
        glColorPointer(4, GL_FLOAT, 0, c)
        glDrawArrays(GL_TRIANGLES, 0, len(p))
        for estado in (GL_VERTEX_ARRAY, GL_NORMAL_ARRAY, GL_TEXTURE_COORD_ARRAY, GL_COLOR_ARRAY):
            glDisableClientState(estado)


def compilar(dibujo, *args):
    """Guarda lo que dibuja una función en una lista de visualización y regresa su número."""
    lista = glGenLists(1)
    glNewList(lista, GL_COMPILE)
    dibujo(*args)
    glEndList()
    return lista


def material(especular=(0.0, 0.0, 0.0), brillo=0.0):
    """Brillo especular del material (obsidiana y cobre brillan; lo demás es mate)."""
    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, (*especular, 1.0))
    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, float(brillo))


# ======================================================================= primitivas

def _anillo(radio, y, lados, giro, radios=None):
    puntos = []
    for i in range(lados):
        a = math.radians(giro) + 2 * math.pi * i / lados
        r = radio if radios is None else radios[i]
        puntos.append(np.array([r * math.cos(a), y, r * math.sin(a)]))
    return puntos


def prisma(r_abajo, r_arriba, alto, lados, color=BLANCO, y0=0.0, giro=0.0, rep_u=1.0, rep_v=None, tapas=True):
    """Cilindro facetado de 'lados' caras. Si r_arriba = 0 es un cono."""
    m = Malla()
    rep_v = alto if rep_v is None else rep_v
    centro = np.array([0.0, y0 + alto * 0.5, 0.0])
    abajo = _anillo(r_abajo, y0, lados, giro)
    arriba = _anillo(r_arriba, y0 + alto, lados, giro)
    rmax = max(r_abajo, r_arriba, 1e-6)
    for i in range(lados):
        j = (i + 1) % lados
        u0, u1 = rep_u * i / lados, rep_u * (i + 1) / lados
        if r_arriba > 1e-6:
            m.cuadro(abajo[i], abajo[j], arriba[j], arriba[i],
                     ((u0, 0), (u1, 0), (u1, rep_v), (u0, rep_v)), color, centro=centro)
        else:
            m.triangulo(abajo[i], abajo[j], arriba[i], ((u0, 0), (u1, 0), ((u0 + u1) / 2, rep_v)),
                        color, centro=centro)
    if tapas:
        def uv(p):
            return (0.5 + p[0] / (2 * rmax), 0.5 + p[2] / (2 * rmax))
        cb, ct = np.array([0.0, y0, 0.0]), np.array([0.0, y0 + alto, 0.0])
        for i in range(lados):
            j = (i + 1) % lados
            if r_abajo > 1e-6:
                m.triangulo(cb, abajo[j], abajo[i], (uv(cb), uv(abajo[j]), uv(abajo[i])), color, centro=centro)
            if r_arriba > 1e-6:
                m.triangulo(ct, arriba[i], arriba[j], (uv(ct), uv(arriba[i]), uv(arriba[j])), color, centro=centro)
    return m


def bipiramide(radio, abajo, arriba, lados, color=BLANCO, giro=0.0, rep=1.0):
    """Dos pirámides pegadas por la base: forma de cristal."""
    m = Malla()
    anillo = _anillo(radio, 0.0, lados, giro)
    pa, pb = np.array([0.0, arriba, 0.0]), np.array([0.0, -abajo, 0.0])
    for i in range(lados):
        j = (i + 1) % lados
        u0, u1 = rep * i / lados, rep * (i + 1) / lados
        m.triangulo(anillo[i], anillo[j], pa, ((u0, 0), (u1, 0), ((u0 + u1) / 2, rep)), color, centro=(0, 0, 0))
        m.triangulo(anillo[j], anillo[i], pb, ((u1, 0), (u0, 0), ((u0 + u1) / 2, -rep)), color, centro=(0, 0, 0))
    return m


def cristal(rng, radio, alto, lados=5, color=BLANCO):
    """Cristal irregular de obsidiana. Regresa la malla y sus puntos (para dibujar grietas)."""
    m = Malla()
    giro = rng.uniform(0, 360)
    base = _anillo(radio, 0.0, lados, giro, [radio * rng.uniform(0.85, 1.12) for _ in range(lados)])
    h_medio = alto * rng.uniform(0.55, 0.75)
    medio = [p * np.array([1, 0, 1]) * rng.uniform(0.72, 0.92) + np.array([0, h_medio, 0]) for p in base]
    punta = np.array([rng.uniform(-0.15, 0.15) * radio, alto, rng.uniform(-0.15, 0.15) * radio])
    centro = np.array([0.0, alto * 0.35, 0.0])
    for i in range(lados):
        j = (i + 1) % lados
        m.cuadro(base[i], base[j], medio[j], medio[i], ((0, 0), (1, 0), (1, h_medio), (0, h_medio)),
                 color, centro=centro)
        m.triangulo(medio[i], medio[j], punta, ((0, 0), (1, 0), (0.5, alto - h_medio)), color, centro=centro)
        m.triangulo(np.zeros(3), base[j], base[i], color=color, centro=centro)
    return m, (base, medio, punta)


def grieta(forma, rng, puntos=6):
    """Línea en zigzag sobre la primera cara de un cristal (para que brille)."""
    base, medio, _ = forma
    a = (base[0] + base[1]) / 2
    b = (medio[0] + medio[1]) / 2
    lado = (base[1] - base[0]) * 0.22
    afuera = np.array([a[0], 0.0, a[2]])
    afuera = afuera / (np.linalg.norm(afuera) + 1e-9) * 0.03
    linea = []
    for k in range(puntos):
        f = k / (puntos - 1)
        desvio = rng.uniform(-1, 1) if 0 < k < puntos - 1 else 0.0
        linea.append(a + (b - a) * f + lado * desvio + afuera)
    return linea


ICOSAEDRO_V = [(-1, 1.618, 0), (1, 1.618, 0), (-1, -1.618, 0), (1, -1.618, 0), (0, -1, 1.618), (0, 1, 1.618),
               (0, -1, -1.618), (0, 1, -1.618), (1.618, 0, -1), (1.618, 0, 1), (-1.618, 0, -1), (-1.618, 0, 1)]
ICOSAEDRO_C = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
               (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
               (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]


def roca(rng, radio, aplastar=0.7, color=BLANCO):
    """Roca: icosaedro con los vértices movidos al azar."""
    m = Malla()
    v = []
    for p in ICOSAEDRO_V:
        p = np.array(p, float)
        p = p / np.linalg.norm(p) * radio * rng.uniform(0.75, 1.2)
        p[1] *= aplastar
        v.append(p)
    for a, b, c in ICOSAEDRO_C:
        uv = [((p[0] + p[2]) * 0.5, p[1] * 0.5) for p in (v[a], v[b], v[c])]
        m.triangulo(v[a], v[b], v[c], uv, color, centro=(0, 0, 0))
    return m


def caja(ax, ay, az, color=BLANCO, rep=1.0):
    """Caja centrada en el origen; 'rep' controla cuántas veces se repite la textura por metro."""
    m = Malla()
    x, y, z = ax / 2, ay / 2, az / 2
    c = (0, 0, 0)

    def p(*v):
        return np.array(v, float)

    def uv(a, b):
        return ((0, 0), (a * rep, 0), (a * rep, b * rep), (0, b * rep))
    m.cuadro(p(-x, -y, z), p(x, -y, z), p(x, y, z), p(-x, y, z), uv(ax, ay), color, centro=c)
    m.cuadro(p(x, -y, -z), p(-x, -y, -z), p(-x, y, -z), p(x, y, -z), uv(ax, ay), color, centro=c)
    m.cuadro(p(x, -y, z), p(x, -y, -z), p(x, y, -z), p(x, y, z), uv(az, ay), color, centro=c)
    m.cuadro(p(-x, -y, -z), p(-x, -y, z), p(-x, y, z), p(-x, y, -z), uv(az, ay), color, centro=c)
    m.cuadro(p(-x, y, z), p(x, y, z), p(x, y, -z), p(-x, y, -z), uv(ax, az), color, centro=c)
    m.cuadro(p(-x, -y, -z), p(x, -y, -z), p(x, -y, z), p(-x, -y, z), uv(ax, az), color, centro=c)
    return m


def losa(poligono, grosor, color=BLANCO):
    """Figura plana (convexa) con grosor, por ejemplo el escudo pentagonal."""
    m = Malla()
    g = grosor / 2
    cx = sum(p[0] for p in poligono) / len(poligono)
    cy = sum(p[1] for p in poligono) / len(poligono)
    centro = (cx, cy, 0.0)
    frente = [np.array([x, y, g]) for x, y in poligono]
    atras = [np.array([x, y, -g]) for x, y in poligono]
    for cara in (frente, atras):
        c = np.array([cx, cy, cara[0][2]])
        for i in range(len(cara)):
            a, b = cara[i], cara[(i + 1) % len(cara)]
            m.triangulo(c, a, b, ((cx, cy), (a[0], a[1]), (b[0], b[1])), color, centro=centro)
    for i in range(len(poligono)):
        j = (i + 1) % len(poligono)
        m.cuadro(frente[i], frente[j], atras[j], atras[i], color=color, centro=centro)
    return m


def cupula(radio, lados, pisos, color=BLANCO):
    """Media esfera facetada (por ejemplo, el cabello)."""
    m = Malla()
    anillos = []
    for k in range(pisos + 1):
        e = math.radians(90 * k / pisos)
        anillos.append(_anillo(radio * math.cos(e), radio * math.sin(e), lados, 0.0))
    for k in range(pisos):
        for i in range(lados):
            j = (i + 1) % lados
            a, b, c, d = anillos[k][i], anillos[k][j], anillos[k + 1][j], anillos[k + 1][i]
            m.cuadro(a, b, c, d, color=color, centro=(0, 0, 0))
    return m


# Colibrí estilizado (el del grimorio y las estelas). Coordenadas tomadas del boceto del Avance 1.
_COLIBRI = [
    [(-8, -6), (-40, -92), (12, -18)],                                   # ala trasera
    [(4, -10), (14, -104), (34, -14)],                                   # ala delantera
    [(-60, 6), (-110, -2), (-92, 14), (-104, 46), (-62, 18)],            # cola
    [(-64, 16), (-30, -6), (10, -12), (48, -4), (30, 14), (-12, 26)],    # cuerpo
    [(52 + 17 * math.cos(a), -12 + 17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]],  # cabeza
    [(62, -22), (122, -42), (124, -37), (66, -14)],                      # pico
]


def plano_colibri(escala, color):
    """El colibrí de Tzintzuntzan como figura plana en el plano XY (mira hacia +Z)."""
    m = Malla()
    for figura in _COLIBRI:
        pts = [np.array([x * escala, -y * escala, 0.0]) for x, y in figura]
        for i in range(1, len(pts) - 1):
            m.triangulo(pts[0], pts[i], pts[i + 1], color=color, centro=(0, 0, -1))
    return m
