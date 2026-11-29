"""El primer nivel: el paso de Taximaroa, de noche.

Composición (de lejos a cerca):
  cielo con luna y estrellas -> montañas -> portal y cerros de obsidiana ->
  terreno con pinos -> camino de cantera con 3 carriles -> línea de defensa.

Todo lo que no se mueve se guarda en listas de visualización al iniciar,
así cada cuadro solo hace unas cuantas llamadas a glCallList.
"""
import math

import numpy as np
from OpenGL.GL import (GL_BLEND, GL_DEPTH_TEST, GL_FALSE, GL_FOG, GL_LIGHT0, GL_LIGHT1, GL_LIGHTING,
                       GL_LINE_STRIP, GL_ONE_MINUS_SRC_ALPHA, GL_POINTS, GL_POSITION, GL_QUADS, GL_SRC_ALPHA,
                       GL_TEXTURE_2D, GL_TRIANGLE_FAN, GL_TRUE,
                       glBegin, glBindTexture, glBlendFunc, glCallList, glColor3f, glColor4f, glDepthMask,
                       glDisable, glEnable, glEnd, glLightfv, glLineWidth, glNormal3f, glPointSize,
                       glPopMatrix, glPushMatrix, glTranslatef, glVertex3f)

from . import config as C
from . import estado
from .geometria import (Malla, bipiramide, caja, compilar, cristal, grieta, material, plano_colibri, prisma,
                        roca, transformar)

BRILLO_COBRE = ((0.85, 0.55, 0.35), 30)
BRILLO_OBSIDIANA = ((0.75, 0.68, 0.95), 42)
TONO_CAMINO = (0.80, 0.76, 0.82)        # oscurece y enfría un poco la cantera (es de noche)


def altura(x, z):
    """Altura del terreno: plano junto al camino y cerros que suben hacia los lados (un paso entre montes)."""
    d = abs(x) - 5.3
    if d <= 0:
        return -0.4                       # debajo del camino (no se ve)
    ondas = (math.sin(x * 0.11 + z * 0.07) * 0.6 + math.sin(x * 0.043 - z * 0.09 + 1.7) * 1.0
             + math.sin(z * 0.21 + x * 0.17) * 0.3)
    subida = min((d ** 1.35) * 0.18, 26.0)
    return max(subida + ondas * min(d / 12.0, 1.0) * 3.0, 0.0)


def _normalizar(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _mezcla(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


class Escenario:
    def __init__(self, tex):
        self.tex = tex
        self.rng = np.random.default_rng(1478)
        self.llamas = []        # (x, y, z, fase) de cada antorcha del nivel
        self.llamas_vitrina = []
        self.grietas = []       # (puntos, intensidad)
        self.manchas = []       # manchas de luz del nivel
        self.manchas_vitrina = []
        self.realce = None      # Avance 3: función (x, z) -> qué tanto se aviva una antorcha
        self.destello = 0.0     # Avance 3: la línea de defensa se enciende cuando llega un enemigo

        self.lista_cielo = compilar(self._cielo)
        self.lista_montanas = compilar(self._montanas)
        self.lista_suelo = compilar(self._suelo)
        self.lista_camino = compilar(self._camino)
        self.lista_pinos = compilar(self._pinos)
        malla_obsidiana = self._obsidiana()
        self.lista_obsidiana = compilar(self._dibujar_obsidiana, malla_obsidiana)
        self.lista_grietas = compilar(self._dibujar_grietas)
        self.lista_antorchas = compilar(self._antorchas)
        self.lista_antorcha_sola = compilar(self._antorcha_sola)
        self.lista_vitrina = compilar(self._vitrina)

    # ================================================================ luces
    def colocar_luces(self):
        """Se llama después de la cámara para que las luces queden fijas en el mundo (w = 0: direccional)."""
        glLightfv(GL_LIGHT0, GL_POSITION, (*_normalizar(C.DIRECCION_LUZ_LUNA), 0.0))
        glLightfv(GL_LIGHT1, GL_POSITION, (*_normalizar(C.DIRECCION_RELLENO), 0.0))

    # ================================================================ cielo
    def _cielo(self):
        """Domo con degradado, estrellas y luna. Se dibuja centrado en la cámara."""
        m = Malla()
        radio, segmentos = 260.0, 40
        elevaciones = [-25, -3, 0, 3, 7, 13, 21, 32, 46, 62, 78, 90]
        luna = _normalizar(C.DIRECCION_LUNA)

        def direccion(az, e):
            e, az = math.radians(e), math.radians(az)
            return np.array([math.cos(e) * math.sin(az), math.sin(e), -math.cos(e) * math.cos(az)])

        def color(az, e):
            if e <= 0:
                base = C.HORIZONTE
            elif e <= 16:
                base = _mezcla(C.HORIZONTE, C.CIELO_MEDIO, e / 16)
            else:
                base = _mezcla(C.CIELO_MEDIO, C.CIELO_CENIT, min((e - 16) / 60, 1))
            resplandor = max(0.0, float(np.dot(direccion(az, e), luna))) ** 10 * 0.35
            return _mezcla(base, (0.55, 0.47, 0.58), resplandor)

        for a in range(len(elevaciones) - 1):
            e0, e1 = elevaciones[a], elevaciones[a + 1]
            for i in range(segmentos):
                z0, z1 = 360 * i / segmentos, 360 * (i + 1) / segmentos
                m.cuadro(direccion(z0, e0) * radio, direccion(z1, e0) * radio,
                         direccion(z1, e1) * radio, direccion(z0, e1) * radio,
                         colores=(color(z0, e0), color(z1, e0), color(z1, e1), color(z0, e1)))
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        m.dibujar()

        # Estrellas: puntos al azar en la parte alta del cielo
        rng = np.random.default_rng(7)
        for tam, cantidad in ((1.6, 700), (2.8, 50)):
            glPointSize(tam)
            glBegin(GL_POINTS)
            for _ in range(cantidad):
                az = rng.uniform(0, 360)
                e = math.degrees(math.asin(rng.uniform(0.10, 1.0)))
                b = rng.uniform(0.45, 1.0) ** 1.5
                glColor3f(b * 0.92, b * 0.90, b)
                glVertex3f(*(direccion(az, e) * radio * 0.98))
            glEnd()
        glPointSize(1.0)

        # Luna: halo grande, halo chico y disco con manchas (mares)
        u = _normalizar(np.cross(luna, (0, 1, 0)))
        v = np.cross(u, luna)
        centro = luna * radio * 0.95
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        for r, alfa in ((62, 0.20), (24, 0.30)):
            glBegin(GL_TRIANGLE_FAN)
            glColor4f(*C.LUNA, alfa)
            glVertex3f(*centro)
            glColor4f(*C.LUNA, 0.0)
            for k in range(41):
                a = 2 * math.pi * k / 40
                glVertex3f(*(centro + (u * math.cos(a) + v * math.sin(a)) * r))
            glEnd()
        for dx, dy, r, color in ((0, 0, 10.5, (*C.LUNA, 1.0)), (-3.0, 2.5, 3.2, (0.80, 0.78, 0.76, 0.6)),
                                 (2.5, -1.5, 2.4, (0.82, 0.80, 0.77, 0.55)), (3.5, 3.2, 1.6, (0.84, 0.82, 0.78, 0.5))):
            c = centro + u * dx + v * dy - luna * 0.1
            glColor4f(*color)
            glBegin(GL_TRIANGLE_FAN)
            glVertex3f(*c)
            for k in range(33):
                a = 2 * math.pi * k / 32
                glVertex3f(*(c + (u * math.cos(a) + v * math.sin(a)) * r))
            glEnd()
        glDisable(GL_BLEND)

    def dibujar_cielo(self, ojo):
        """El cielo sigue a la cámara (nunca se alcanza) y no escribe profundidad."""
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glDisable(GL_DEPTH_TEST)
        glDepthMask(GL_FALSE)
        glEnable(GL_TEXTURE_2D)
        glPushMatrix()
        glTranslatef(*ojo)
        glCallList(self.lista_cielo)
        glPopMatrix()
        glCallList(self.lista_montanas)
        glDepthMask(GL_TRUE)
        glEnable(GL_DEPTH_TEST)

    # ================================================================ montañas
    def _montanas(self):
        """Dos anillos de montañas: abajo tienen el color de la niebla y arriba son más oscuras (perspectiva atmosférica)."""
        m = Malla()
        cx, cz = 0.0, -40.0
        capas = ((330.0, 62.0, 38.0, (0.175, 0.125, 0.205), 3), (250.0, 36.0, 24.0, (0.120, 0.090, 0.150), 5))
        for radio, base, variacion, cima, semilla in capas:
            rng = np.random.default_rng(semilla)
            fases = rng.uniform(0, 2 * math.pi, 3)
            segmentos = 150
            alturas = []
            for i in range(segmentos):
                a = 2 * math.pi * i / segmentos
                h = base + variacion * (0.55 * math.sin(3 * a + fases[0]) + 0.30 * math.sin(7 * a + fases[1])
                                        + 0.20 * math.sin(13 * a + fases[2])) + rng.uniform(-4, 4)
                alturas.append(max(h, 8.0))
            for i in range(segmentos):
                j = (i + 1) % segmentos
                a0, a1 = 2 * math.pi * i / segmentos, 2 * math.pi * j / segmentos
                p0 = (cx + radio * math.cos(a0), -25.0, cz + radio * math.sin(a0))
                p1 = (cx + radio * math.cos(a1), -25.0, cz + radio * math.sin(a1))
                t0 = (p0[0], alturas[i], p0[2])
                t1 = (p1[0], alturas[j], p1[2])
                m.cuadro(p0, p1, t1, t0, colores=(C.HORIZONTE, C.HORIZONTE, cima, cima))
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        m.dibujar()

    # ================================================================ terreno
    def _suelo(self):
        lados = [12 + 3 * i for i in range(27)]
        xs = sorted({-x for x in lados} | {-9.0, -7.0, -5.9, -5.3, 0.0, 5.3, 5.9, 7.0, 9.0} | set(lados))
        zs = np.arange(30.0, -200.1, -2.5)
        alturas = [[altura(x, z) for x in xs] for z in zs]
        m = Malla()
        for i in range(len(zs) - 1):
            for j in range(len(xs) - 1):
                p = []
                for di, dj in ((0, 0), (0, 1), (1, 1), (1, 0)):
                    x, z = xs[j + dj], zs[i + di]
                    p.append((x, alturas[i + di][j + dj], z))
                tinte = []
                for x, y, z in p:
                    k = 0.5 + 0.5 * math.sin(x * 0.07 + z * 0.05) * math.sin(z * 0.11 - x * 0.03)
                    tinte.append(_mezcla((0.80, 0.86, 0.80), (1.0, 0.90, 0.80), k))
                uv = [(x / 4.0, z / 4.0) for x, _, z in p]
                m.triangulo(p[0], p[1], p[2], (uv[0], uv[1], uv[2]), colores=(tinte[0], tinte[1], tinte[2]), arriba=True)
                m.triangulo(p[0], p[2], p[3], (uv[0], uv[2], uv[3]), colores=(tinte[0], tinte[2], tinte[3]), arriba=True)
        glBindTexture(GL_TEXTURE_2D, self.tex["tierra"])
        material()
        m.dibujar()

    # ================================================================ camino
    def _camino(self):
        cantera = Malla()
        xs = [-4.5, -1.5, 1.5, 4.5]
        zs = np.arange(C.Z_CAMINO_INICIO, C.Z_CAMINO_FIN - 0.1, -2.0)
        for i in range(len(zs) - 1):
            z0, z1 = zs[i], zs[i + 1]
            for j in range(3):
                x0, x1 = xs[j], xs[j + 1]
                cantera.cuadro((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1),
                               (((x0 + 4.5) / 3, -z0 / 3), ((x1 + 4.5) / 3, -z0 / 3),
                                ((x1 + 4.5) / 3, -z1 / 3), ((x0 + 4.5) / 3, -z1 / 3)), color=TONO_CAMINO, arriba=True)
        largo = C.Z_CAMINO_INICIO - C.Z_CAMINO_FIN
        centro_z = (C.Z_CAMINO_INICIO + C.Z_CAMINO_FIN) / 2
        for lado in (-1, 1):                     # guarniciones a los lados
            cantera.agregar(caja(0.8, 0.40, largo, TONO_CAMINO, rep=1 / 1.5), pos=(lado * 4.9, 0.04, centro_z))
        # Estelas de cantera en la línea de defensa
        estelas_cobre = Malla()
        for lado in (-1, 1):
            x, z = lado * 6.2, C.Z_LINEA_DEFENSA
            y = altura(x, z) - 0.2
            cantera.agregar(caja(0.62, 2.2, 0.46, rep=1 / 1.2), pos=(x, y + 1.1, z))
            cantera.agregar(caja(0.80, 0.16, 0.62, rep=1 / 1.2), pos=(x, y + 2.25, z))
            estelas_cobre.agregar(prisma(0.22, 0.22, 0.05, 14), pos=(x, y + 1.55, z + 0.23), giro_x=90)
            estelas_cobre.agregar(plano_colibri(0.0016, (0.30, 0.16, 0.08)), pos=(x + 0.02, y + 1.57, z + 0.285))
        glBindTexture(GL_TEXTURE_2D, self.tex["cantera"])
        material()
        cantera.dibujar()

        # Cobre: incrustaciones entre carriles, clavos de la línea de defensa y discos de las estelas
        cobre = Malla()
        for x in (-1.5, 1.5):
            cobre.agregar(caja(0.10, 0.05, largo, rep=1 / 2), pos=(x, 0.0, centro_z))
        for x in np.arange(-4.2, 4.21, 0.6):
            cobre.agregar(prisma(0.08, 0.06, 0.05, 6), pos=(x, 0.0, C.Z_LINEA_DEFENSA))
        cobre.agregar(estelas_cobre)
        glBindTexture(GL_TEXTURE_2D, self.tex["cobre"])
        material(*BRILLO_COBRE)
        cobre.dibujar()
        material()

    def _linea_defensa(self, t):
        """Franja dorada que pulsa (se dibuja cada cuadro, sin luz)."""
        k = 0.75 + 0.25 * math.sin(t * 2.4) + 0.9 * self.destello
        color = _mezcla(C.DORADO, (1.0, 0.36, 0.22), self.destello)     # se pone roja si alguien llega
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        glColor3f(min(1.0, color[0] * k), min(1.0, color[1] * k), min(1.0, color[2] * k))
        z, y = C.Z_LINEA_DEFENSA + 0.18, 0.035
        glBegin(GL_QUADS)
        glNormal3f(0, 1, 0)
        for i in range(12):
            x0 = -4.45 + i * 0.75
            x1 = x0 + 0.5
            glVertex3f(x0, y, z - 0.06)
            glVertex3f(x1, y, z - 0.06)
            glVertex3f(x1, y, z + 0.06)
            glVertex3f(x0, y, z + 0.06)
        glEnd()

    # ================================================================ pinos
    def _pino_modelo(self):
        tronco = prisma(0.22, 0.14, 1.5, 6, rep_u=1, rep_v=1.2)
        copa = Malla()
        for r, h, y in ((1.75, 2.5, 0.9), (1.40, 2.2, 2.0), (1.00, 1.9, 3.1)):
            copa.agregar(prisma(r, 0.0, h, 7, y0=y, rep_u=2, rep_v=1.5))
        return tronco, copa

    def _pinos(self):
        tronco, copa = self._pino_modelo()
        troncos, copas = Malla(), Malla()
        rng = np.random.default_rng(21)
        colocados = 0
        while colocados < 300:
            lado = rng.choice((-1, 1))
            x = lado * (9.0 + 76.0 * rng.random() ** 1.6)
            z = rng.uniform(-196.0, 28.0)
            if abs(x) < 15 and abs(z - C.Z_PORTAL) < 8:
                continue                       # deja libre la entrada del portal
            y = altura(x, z) - 0.3
            s = rng.uniform(0.8, 1.6)
            giro = rng.uniform(0, 360)
            tinte = (rng.uniform(0.80, 1.05), rng.uniform(0.85, 1.10), rng.uniform(0.80, 1.0))
            troncos.agregar(tronco, pos=(x, y, z), escala=s, giro_y=giro)
            copas.agregar(copa, pos=(x, y, z), escala=(s * rng.uniform(0.9, 1.1), s, s), giro_y=giro, tinte=tinte)
            colocados += 1
        material()
        glBindTexture(GL_TEXTURE_2D, self.tex["corteza"])
        troncos.dibujar()
        glBindTexture(GL_TEXTURE_2D, self.tex["pino"])
        copas.dibujar()

    # ================================================================ obsidiana
    def _intensidad(self, p):
        """Brillo de una grieta según su distancia a la cámara de juego (imita la niebla)."""
        d = math.dist(C.OJO_JUEGO, p)
        return 0.38 + 0.62 * math.exp(-(d * 0.006) ** 2)

    def _cristal(self, malla, rng, pos, radio, alto, giro_y=0.0, giro_x=0.0, giro_z=0.0, con_grieta=True):
        forma_malla, forma = cristal(rng, radio, alto)
        malla.agregar(forma_malla, pos=pos, giro_y=giro_y, giro_x=giro_x, giro_z=giro_z)
        if con_grieta:
            puntos = transformar(grieta(forma, rng), pos=pos, giro_y=giro_y, giro_x=giro_x, giro_z=giro_z)
            self.grietas.append((puntos, self._intensidad(puntos[0])))

    def _obsidiana(self):
        """Rocas, cúmulos de cristales en los cerros y el portal de obsidiana."""
        rng = np.random.default_rng(1943)
        m = Malla()
        # Rocas sueltas a los lados del camino
        for _ in range(70):
            x = rng.choice((-1, 1)) * rng.uniform(7.5, 42)
            z = rng.uniform(-192, 22)
            r = rng.uniform(0.4, 1.6)
            m.agregar(roca(rng, r), pos=(x, altura(x, z) - 0.25 * r, z), giro_y=rng.uniform(0, 360))
        # Cúmulos de cristales: más grandes mientras más cerca del portal (de -35 a -195)
        for _ in range(62):
            z = -35 - 160 * rng.random() ** 0.6
            x = rng.choice((-1, 1)) * rng.uniform(10, 62)
            k = 0.6 + 1.6 * ((-z - 35) / 160)
            for _ in range(rng.integers(3, 7)):
                px = x + rng.uniform(-2, 2) * k
                pz = z + rng.uniform(-2, 2) * k
                self._cristal(m, rng, (px, altura(px, pz) - 0.3, pz), rng.uniform(0.35, 0.8) * k,
                              rng.uniform(2.0, 5.0) * k, giro_y=rng.uniform(0, 360),
                              giro_x=rng.uniform(-22, 22), giro_z=rng.uniform(-22, 22),
                              con_grieta=rng.random() < 0.6)
        # Portal: dos pilares inclinados hacia el centro y un dintel de cristal
        zp = C.Z_PORTAL
        for lado in (-1, 1):
            x = lado * 8.6
            base = altura(x, zp) - 0.5
            self._cristal(m, rng, (x, base, zp), 1.35, 16.0, giro_z=lado * 9)
            self._cristal(m, rng, (x + lado * 1.6, base, zp + 1.2), 0.8, 9.0, giro_z=lado * 16, giro_x=8)
            self._cristal(m, rng, (x - lado * 0.6, base, zp - 1.4), 0.7, 7.0, giro_z=-lado * 6, giro_x=-10)
            for _ in range(4):
                px = x + lado * rng.uniform(1, 4)
                pz = zp + rng.uniform(-3, 3)
                self._cristal(m, rng, (px, altura(px, pz) - 0.3, pz), rng.uniform(0.4, 0.8),
                              rng.uniform(2.5, 5.5), giro_y=rng.uniform(0, 360), giro_z=lado * rng.uniform(5, 25))
        m.agregar(bipiramide(1.0, 9.3, 9.3, 5, rep=3), pos=(0.0, 15.2, zp), giro_z=90)
        for x in (-5.0, -1.5, 2.0, 5.5):
            m.agregar(bipiramide(0.45, 0.4, rng.uniform(1.8, 3.2), 4), pos=(x, 15.8, zp), giro_z=rng.uniform(-20, 20))
        return m

    def _dibujar_obsidiana(self, malla):
        glBindTexture(GL_TEXTURE_2D, self.tex["obsidiana"])
        material(*BRILLO_OBSIDIANA)
        malla.dibujar()
        material()

    def _dibujar_grietas(self):
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        glLineWidth(2.0)
        for puntos, k in self.grietas:
            glColor3f(C.MORADO[0] * k, C.MORADO[1] * k, C.MORADO[2] * k)
            glBegin(GL_LINE_STRIP)
            for p in puntos:
                glVertex3f(*p)
            glEnd()
        glLineWidth(1.0)

    # ================================================================ antorchas
    def _modelo_antorcha(self):
        madera = prisma(0.085, 0.07, 2.3, 6, rep_v=1.5)
        cobre = Malla()
        cobre.agregar(prisma(0.07, 0.28, 0.24, 8), pos=(0, 2.3, 0))
        cobre.agregar(prisma(0.29, 0.29, 0.05, 8), pos=(0, 2.52, 0))
        cobre.agregar(prisma(0.12, 0.12, 0.08, 8), pos=(0, 1.2, 0))
        return madera, cobre

    def _antorchas(self):
        madera, cobre = self._modelo_antorcha()
        maderas, cobres = Malla(), Malla()
        rng = np.random.default_rng(5)
        for z in C.Z_ANTORCHAS:
            for lado in (-1, 1):
                x = lado * C.X_ANTORCHAS
                y = altura(x, z) - 0.2
                maderas.agregar(madera, pos=(x, y, z))
                cobres.agregar(cobre, pos=(x, y, z))
                self.llamas.append((x, y + 2.56, z, rng.uniform(0, 10)))
                # la mancha de luz cae sobre el camino, un poco hacia adentro
                self.manchas.append((x - lado * 1.1, z, 4.2, 0.50, 0.29, 0.12))
        material()
        glBindTexture(GL_TEXTURE_2D, self.tex["corteza"])
        maderas.dibujar()
        glBindTexture(GL_TEXTURE_2D, self.tex["cobre"])
        material(*BRILLO_COBRE)
        cobres.dibujar()
        material()
        # resplandor morado debajo del portal
        self.manchas.append((0.0, C.Z_PORTAL + 2.0, 11.0, 0.30, 0.16, 0.45))

    def _antorcha_sola(self):
        madera, cobre = self._modelo_antorcha()
        glBindTexture(GL_TEXTURE_2D, self.tex["corteza"])
        material()
        madera.dibujar()
        glBindTexture(GL_TEXTURE_2D, self.tex["cobre"])
        material(*BRILLO_COBRE)
        cobre.dibujar()
        material()

    def dibujar_antorcha_sola(self, t, efectos):
        glCallList(self.lista_antorcha_sola)
        glPushMatrix()
        glTranslatef(0, 2.56, 0)
        efectos.llama(t, 1.0)
        glPopMatrix()
        efectos.mancha(0.0, 0.0, 3.0, (0.5, 0.29, 0.12))

    # ================================================================ vitrina
    def _vitrina(self):
        """Plataforma de cantera para revisar cada modelo de cerca."""
        rng = np.random.default_rng(3)
        cantera, tierra, cobre = Malla(), Malla(), Malla()
        cantera.agregar(prisma(4.2, 4.0, 0.40, 18, y0=-0.40, rep_u=8, rep_v=0.4))
        tierra.agregar(prisma(70, 70, 0.1, 28, y0=-0.55, rep_u=30, rep_v=0.1))
        for i in range(24):
            a = 2 * math.pi * i / 24
            cobre.agregar(prisma(0.09, 0.07, 0.05, 6), pos=(2.9 * math.cos(a), 0.0, 2.9 * math.sin(a)))
        glBindTexture(GL_TEXTURE_2D, self.tex["cantera"])
        material()
        cantera.dibujar()
        glBindTexture(GL_TEXTURE_2D, self.tex["tierra"])
        tierra.dibujar()
        glBindTexture(GL_TEXTURE_2D, self.tex["cobre"])
        material(*BRILLO_COBRE)
        cobre.dibujar()
        material()
        # pinos y cristales alrededor
        tronco, copa = self._pino_modelo()
        troncos, copas, obs = Malla(), Malla(), Malla()
        for _ in range(45):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(13, 40)
            s = rng.uniform(0.9, 1.7)
            pos = (r * math.cos(a), -0.6, r * math.sin(a))
            troncos.agregar(tronco, pos=pos, escala=s)
            copas.agregar(copa, pos=pos, escala=s, giro_y=rng.uniform(0, 360),
                          tinte=(rng.uniform(0.8, 1.0), rng.uniform(0.85, 1.1), 0.9))
        for _ in range(7):
            a = rng.uniform(math.pi * 1.15, math.pi * 1.85)
            r = rng.uniform(12, 22)
            forma, _ = cristal(rng, rng.uniform(0.35, 0.7), rng.uniform(2.0, 4.5))
            obs.agregar(forma, pos=(r * math.cos(a), -0.5, r * math.sin(a)), giro_z=rng.uniform(-18, 18))
        glBindTexture(GL_TEXTURE_2D, self.tex["corteza"])
        troncos.dibujar()
        glBindTexture(GL_TEXTURE_2D, self.tex["pino"])
        copas.dibujar()
        glBindTexture(GL_TEXTURE_2D, self.tex["obsidiana"])
        material(*BRILLO_OBSIDIANA)
        obs.dibujar()
        material()
        # cuatro antorchas alrededor de la plataforma
        madera, cobre_ant = self._modelo_antorcha()
        maderas, cobres = Malla(), Malla()
        for i, a in enumerate((45, 135, 225, 315)):
            x, z = 5.2 * math.cos(math.radians(a)), 5.2 * math.sin(math.radians(a))
            maderas.agregar(madera, pos=(x, -0.5, z))
            cobres.agregar(cobre_ant, pos=(x, -0.5, z))
            self.llamas_vitrina.append((x, 2.06, z, i * 2.3))
            self.manchas_vitrina.append((x * 0.8, z * 0.8, 3.6, 0.42, 0.24, 0.10))
        glBindTexture(GL_TEXTURE_2D, self.tex["corteza"])
        maderas.dibujar()
        glBindTexture(GL_TEXTURE_2D, self.tex["cobre"])
        material(*BRILLO_COBRE)
        cobres.dibujar()
        material()

    # ================================================================ dibujar
    def _dibujar_llamas(self, t, efectos, llamas):
        for x, y, z, fase in llamas:
            k = self.realce(x, z) if self.realce else 1.0
            glPushMatrix()
            glTranslatef(x, y, z)
            efectos.llama(t, fase, escala=k, intensidad=min(1.5, k))
            glPopMatrix()

    def dibujar(self, t, efectos):
        estado.modo_iluminado()
        glCallList(self.lista_suelo)
        glCallList(self.lista_camino)
        glCallList(self.lista_pinos)
        glCallList(self.lista_obsidiana)
        glCallList(self.lista_antorchas)
        estado.modo_emisivo()
        glCallList(self.lista_grietas)
        estado.modo_emisivo(con_niebla=True)
        self._linea_defensa(t)
        estado.modo_iluminado()
        self._dibujar_llamas(t, efectos, self.llamas)
        efectos.manchas = self.manchas
        # resplandor del portal (late despacio)
        efectos.halo_mundo(0.0, 7.5, C.Z_PORTAL, 13.0, C.MORADO, 0.55 + 0.12 * math.sin(t * 1.3))

    def dibujar_vitrina(self, t, efectos):
        estado.modo_iluminado()
        glCallList(self.lista_vitrina)
        realce, self.realce = self.realce, None
        self._dibujar_llamas(t, efectos, self.llamas_vitrina)
        self.realce = realce
        efectos.manchas = self.manchas_vitrina
