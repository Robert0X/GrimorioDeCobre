"""Reconocer gestos a partir de los 21 puntos de la mano que da MediaPipe.

Puntos (coordenadas de 0 a 1 en la imagen):
    0 muñeca · pulgar 1-4 · índice 5-8 · medio 9-12 · anular 13-16 · meñique 17-20
    (en cada dedo: base, primer nudillo, segundo nudillo, punta)

Un dedo está ESTIRADO si su punta está claramente más lejos de la muñeca que
su primer nudillo. Así funciona aunque la mano esté chueca o lejos de la cámara.

| Gesto  | Dedos estirados        | Hechizo |
| índice | solo el índice         | 1 Fuego |
| puño   | ninguno                | 2 Escudo|
| V      | índice y medio         | 3 Rayo  |
| palma  | los cuatro             | 4 Onda  |

Este archivo no usa OpenCV ni MediaPipe: solo matemáticas, para poder probarlo solo.
"""
import math

DEDOS = ((5, 6, 8), (9, 10, 12), (13, 14, 16), (17, 18, 20))   # (base, nudillo, punta) de cada dedo
CONEXIONES = ((0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11),
              (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17))
GESTO_A_HECHIZO = {"indice": 0, "puno": 1, "V": 2, "palma": 3}
NOMBRE_GESTO = {"indice": "índice", "puno": "puño", "V": "V", "palma": "palma", None: "—"}


def _dist(a, b, aspecto):
    return math.hypot((a[0] - b[0]) * aspecto, a[1] - b[1])


def dedos_estirados(puntos, aspecto=4 / 3, umbral=1.12):
    """Regresa [índice, medio, anular, meñique] como True (estirado) o False (doblado)."""
    muneca = puntos[0]
    return [_dist(muneca, puntos[punta], aspecto) > umbral * _dist(muneca, puntos[nudillo], aspecto)
            for _, nudillo, punta in DEDOS]


def clasificar(puntos, aspecto=4 / 3):
    """Regresa (gesto, dedos). gesto es 'indice', 'puno', 'V', 'palma' o None si no es ninguno."""
    dedos = dedos_estirados(puntos, aspecto)
    indice, medio, anular, menique = dedos
    if all(dedos):
        gesto = "palma"
    elif not any(dedos):
        gesto = "puno"
    elif indice and medio and not anular and not menique:
        gesto = "V"
    elif indice and not medio and not anular and not menique:
        gesto = "indice"
    else:
        gesto = None
    return gesto, dedos


def centro_palma(puntos):
    """Promedio de la muñeca y las bases de los dedos: se mueve parejo aunque los dedos se doblen."""
    ids = (0, 5, 9, 13, 17)
    return (sum(puntos[i][0] for i in ids) / 5.0, sum(puntos[i][1] for i in ids) / 5.0)


def carril_desde_x(x, actual, margen=0.04):
    """La imagen se divide en tres franjas (izquierda, centro, derecha) = carriles -1, 0, 1.
    El margen evita que el aprendiz tiemble cuando la mano está justo en la orilla de una franja."""
    a, b = 1 / 3, 2 / 3
    if actual == -1:
        return -1 if x < a + margen else (0 if x < b + margen else 1)
    if actual == 1:
        return 1 if x > b - margen else (0 if x > a - margen else -1)
    if x < a - margen:
        return -1
    if x > b + margen:
        return 1
    return 0


class Estabilizador:
    """Un gesto cuenta solo si se mantiene varios cuadros seguidos (evita disparos por error
    al pasar de un gesto a otro). Si se sostiene, se repite cada 'repetir' segundos."""

    def __init__(self, cuadros=4, repetir=0.4):          # 0.4 s: a la mitad tras probarlo en la laptop (17 nov)
        self.cuadros, self.repetir = cuadros, repetir
        self.candidato, self.cuenta = None, 0
        self.ultimo, self.t_ultimo = None, -99.0

    def actualizar(self, gesto, t):
        if gesto == self.candidato:
            self.cuenta += 1
        else:
            self.candidato, self.cuenta = gesto, 1
        if gesto is None or self.cuenta < self.cuadros:
            if gesto is None:
                self.ultimo = None
            return None
        if gesto != self.ultimo or t - self.t_ultimo >= self.repetir:
            self.ultimo, self.t_ultimo = gesto, t
            return gesto
        return None
