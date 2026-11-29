"""Texturas hechas con código (procedurales) usando NumPy.

No se carga ninguna imagen: cada textura se calcula con ruido y patrones.
Así el juego no depende de archivos externos ni de licencias, y cada
textura se repite sin cortes (es "tileable").
"""
import numpy as np
from OpenGL.GL import (GL_CLAMP_TO_EDGE, GL_EXTENSIONS, GL_LINEAR, GL_LINEAR_MIPMAP_LINEAR, GL_REPEAT, GL_RGB,
                       GL_RGBA, GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_TEXTURE_MIN_FILTER,
                       GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_UNPACK_ALIGNMENT, GL_UNSIGNED_BYTE,
                       glBindTexture, glGenTextures, glGetFloatv, glGetString, glPixelStorei,
                       glTexParameterf, glTexParameteri)
from OpenGL.GLU import gluBuild2DMipmaps

TAM = 256
_ANISOTROPIA = 0x84FE        # GL_TEXTURE_MAX_ANISOTROPY_EXT
_ANISOTROPIA_MAX = 0x84FF    # GL_MAX_TEXTURE_MAX_ANISOTROPY_EXT
_DOS_PI = 2 * np.pi


# ------------------------------------------------------------------ ruido

def _ruido(tam, celdas, rng):
    """Ruido de valor: una rejilla de números al azar, suavizada. Se repite sin cortes."""
    rejilla = rng.random((celdas, celdas))
    t = np.arange(tam) * celdas / tam
    i0 = t.astype(int)
    i1 = (i0 + 1) % celdas
    f = t - i0
    f = f * f * (3 - 2 * f)                      # curva suave
    fx, fy = f[None, :], f[:, None]
    a, b = rejilla[np.ix_(i0, i0)], rejilla[np.ix_(i0, i1)]
    c, d = rejilla[np.ix_(i1, i0)], rejilla[np.ix_(i1, i1)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _fractal(rng, celdas=4, octavas=5, tam=TAM):
    """Suma varias capas de ruido, cada una más fina y más débil (ruido fractal)."""
    total, amplitud, suma = np.zeros((tam, tam)), 1.0, 0.0
    for _ in range(octavas):
        if celdas > tam:
            break
        total += amplitud * _ruido(tam, celdas, rng)
        suma += amplitud
        amplitud *= 0.5
        celdas *= 2
    return total / suma


def _pintar(base, factor):
    return np.asarray(base, float)[None, None, :] * np.asarray(factor)[..., None]


def _coordenadas(tam=TAM):
    y, x = np.mgrid[0:tam, 0:tam] / tam
    return x, y


# ------------------------------------------------------------------ texturas

def cantera(rng):
    """Cantera rosa de Morelia en bloques, con juntas de mortero."""
    x, y = _coordenadas()
    filas = 4
    fila = np.floor(y * filas).astype(int)
    fy = y * filas - fila
    bx = x * 2 + (fila % 2) * 0.5                 # bloques cuatrapeados
    col = np.floor(bx).astype(int)
    fx = bx - col
    tonos = 0.86 + 0.22 * rng.random((filas, 2))
    tono = tonos[fila % filas, col % 2]
    borde = np.minimum(np.minimum(fy, 1 - fy) * TAM / filas, np.minimum(fx, 1 - fx) * TAM / 2)
    junta = np.clip((borde - 1.0) / 2.5, 0, 1)
    bisel = 0.80 + 0.20 * np.clip(borde / 9.0, 0, 1)
    n = _fractal(rng, 4, 6)
    granos = _ruido(TAM, 128, rng)
    color = _pintar((0.80, 0.61, 0.55), tono * bisel * (0.78 + 0.38 * n) * (0.93 + 0.12 * granos))
    mortero = np.array([0.33, 0.27, 0.27])
    return color * junta[..., None] + mortero * (1 - junta[..., None])


def tierra(rng):
    """Suelo del bosque: pasto seco y hojas de pino."""
    n = _fractal(rng, 4, 6)
    m = _fractal(rng, 8, 4)
    fino = _ruido(TAM, 128, rng)
    mezcla = np.clip((m - 0.38) * 2.6, 0, 1)[..., None]
    color = np.array([0.24, 0.29, 0.15]) * (1 - mezcla) + np.array([0.33, 0.24, 0.15]) * mezcla
    return color * ((0.72 + 0.48 * n) * (0.88 + 0.24 * fino))[..., None]


def obsidiana(rng):
    """Vidrio volcánico casi negro con vetas moradas y ondas de fractura."""
    x, y = _coordenadas()
    n = _fractal(rng, 4, 6)
    v = _fractal(rng, 4, 5)
    vetas = (1 - np.abs(2 * v - 1)) ** 10
    ondas = (0.5 + 0.5 * np.sin((x * 6 + n * 2.5) * _DOS_PI)) ** 8
    color = _pintar((0.085, 0.072, 0.115), 0.8 + 0.5 * n)
    color += vetas[..., None] * np.array([0.17, 0.09, 0.30])
    color += ondas[..., None] * 0.05
    return color


def cobre(rng):
    """Cobre martillado (como las piezas de Santa Clara del Cobre) con algo de pátina."""
    x, y = _coordenadas()
    relieve = np.zeros((TAM, TAM))
    for _ in range(170):
        cx, cy = rng.random(2)
        r = rng.uniform(0.025, 0.06)
        dx = (x - cx + 0.5) % 1 - 0.5            # distancia que da la vuelta (tileable)
        dy = (y - cy + 0.5) % 1 - 0.5
        d = np.sqrt(dx * dx + dy * dy)
        relieve += np.where(d < r, (dx + dy) / (r * 1.4) * (1 - d / r), 0.0)
    n = _fractal(rng, 4, 5)
    color = _pintar((0.82, 0.47, 0.24), np.clip(0.88 + 0.38 * relieve + 0.22 * (n - 0.5), 0.45, 1.35))
    patina = np.clip((_fractal(rng, 8, 3) - 0.63) * 4, 0, 1)[..., None] * 0.35
    return color * (1 - patina) + np.array([0.33, 0.52, 0.43]) * patina


def manta(rng):
    """Tela de algodón (manta) con su tejido."""
    x, y = _coordenadas()
    trama = 0.5 + 0.5 * np.sin(x * _DOS_PI * 64) * np.sin(y * _DOS_PI * 64)
    hilos = 0.5 + 0.5 * np.sin(y * _DOS_PI * 128)
    n = _fractal(rng, 4, 4)
    return _pintar((0.93, 0.89, 0.80), 0.82 + 0.08 * trama + 0.06 * hilos + 0.16 * (n - 0.5))


def corteza(rng):
    """Corteza de pino con grietas verticales."""
    x, y = _coordenadas()
    n = _fractal(rng, 4, 5)
    vetas = 0.5 + 0.5 * np.sin((x * 10 + n * 1.5) * _DOS_PI)
    return _pintar((0.36, 0.25, 0.17), 0.78 + 0.35 * n - 0.38 * vetas ** 6)


def pino(rng):
    """Follaje de pino: agujas en diagonal."""
    x, y = _coordenadas()
    n = _fractal(rng, 4, 5)
    agujas = 0.5 + 0.5 * np.sin((x * 24 + y * 8 + n * 3) * _DOS_PI)
    return _pintar((0.17, 0.32, 0.21), 0.72 + 0.24 * agujas + 0.32 * (n - 0.5))


def halo():
    """Degradado redondo (blanco al centro, transparente en la orilla) para los brillos."""
    t = 64
    y, x = np.mgrid[0:t, 0:t]
    c = (t - 1) / 2
    r = np.sqrt((x - c) ** 2 + (y - c) ** 2) / c
    img = np.ones((t, t, 4))
    img[..., 3] = np.clip(1 - r, 0, 1) ** 2.2
    return img


# ------------------------------------------------------------------ subir a OpenGL

def _anisotropia_maxima():
    try:
        ext = glGetString(GL_EXTENSIONS) or b""
        if b"texture_filter_anisotropic" in ext:
            return min(8.0, float(glGetFloatv(_ANISOTROPIA_MAX)))
    except Exception:
        pass
    return 1.0


def subir(img, repetir=True, anisotropia=1.0):
    """Manda una imagen (alto x ancho x 3 o 4, valores de 0 a 1) a la tarjeta, con mipmaps."""
    datos = np.ascontiguousarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    alto, ancho, canales = datos.shape
    formato = GL_RGBA if canales == 4 else GL_RGB
    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    modo = GL_REPEAT if repetir else GL_CLAMP_TO_EDGE
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, modo)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, modo)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    gluBuild2DMipmaps(GL_TEXTURE_2D, formato, ancho, alto, formato, GL_UNSIGNED_BYTE, datos)
    if anisotropia > 1.0:
        glTexParameterf(GL_TEXTURE_2D, _ANISOTROPIA, anisotropia)
    return tex


def crear_texturas():
    """Calcula todas las texturas del juego. Regresa un diccionario nombre -> id de OpenGL."""
    rng = np.random.default_rng(1478)
    aniso = _anisotropia_maxima()
    tex = {
        "cantera": subir(cantera(rng), anisotropia=aniso),
        "tierra": subir(tierra(rng), anisotropia=aniso),
        "obsidiana": subir(obsidiana(rng), anisotropia=aniso),
        "cobre": subir(cobre(rng), anisotropia=aniso),
        "manta": subir(manta(rng), anisotropia=aniso),
        "corteza": subir(corteza(rng), anisotropia=aniso),
        "pino": subir(pino(rng), anisotropia=aniso),
        "halo": subir(halo(), repetir=False),
        "blanco": subir(np.ones((4, 4, 3))),
    }
    return tex
