"""El aprendiz de forjador y su grimorio de cobre.

El aprendiz es un modelo JERÁRQUICO: cada parte se dibuja relativa a su
"padre" usando glPushMatrix / glPopMatrix. Por ejemplo:
    cuerpo -> hombro -> brazo -> codo -> antebrazo -> mano -> llama
Si gira el hombro, todo lo que cuelga de él (codo, mano, llama) gira también.

Cada pieza se guarda en una lista de visualización; en cada cuadro solo se
aplican transformaciones (glTranslatef, glRotatef, glScalef) y glCallList.
Mira hacia -Z (de espaldas a la cámara de juego). Su mano derecha está en +X.

Avance 3 (movimiento):
- TRASLACIÓN: cambia de carril (x) con un movimiento suave que frena al llegar.
- ROTACIÓN: se ladea hacia donde se mueve y los brazos toman una pose por hechizo.
- ESCALAMIENTO: el grimorio crece y gira al lanzar un hechizo.
"""
import math

from OpenGL.GL import (GL_QUADS, GL_TEXTURE_2D, GL_TRUE, glBegin, glBindTexture, glCallList, glColor3f, glEnd,
                       glNormal3f, glPopMatrix, glPushMatrix, glRotatef, glScalef, glTexCoord2f, glTranslatef,
                       glVertex3f)
from OpenGL.GLU import gluNewQuadric, gluQuadricNormals, gluQuadricTexture, gluSphere, GLU_SMOOTH

from . import config as C
from . import estado
from .geometria import Malla, caja, compilar, cupula, material, plano_colibri, prisma

PIEL = (0.68, 0.40, 0.25)
CABELLO = (0.11, 0.10, 0.13)
MANTA = (1.0, 1.0, 1.0)            # la textura de manta ya trae el color
FAJA = (0.80, 0.27, 0.18)
CAPA = (0.62, 0.17, 0.13)
SANDALIA = (0.32, 0.21, 0.13)
TERRACOTA = (0.62, 0.31, 0.13)
OJOS = (0.10, 0.07, 0.06)

BRILLO_COBRE = ((0.85, 0.55, 0.35), 30)

REPOSO_DER = (40.0, 35.0, 70.0)
REPOSO_IZQ = (24.0, 16.0, 30.0)
POSES = [  # (brazo derecho, brazo izquierdo) de cada hechizo
    ((8.0, 92.0, 4.0), (24.0, 16.0, 30.0)),        # fuego: brazo derecho recto al frente
    ((22.0, 82.0, 22.0), (22.0, 82.0, 22.0)),      # escudo: los dos brazos al frente
    ((14.0, 168.0, 0.0), (30.0, 30.0, 40.0)),      # rayo: brazo derecho hacia el cielo
    ((82.0, 58.0, 8.0), (82.0, 58.0, 8.0)),        # onda: brazos abiertos
]


def _suave(k):
    """Curva 'smoothstep': empieza y termina despacio."""
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def _mezclar(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


class Grimorio:
    """Libro de cobre martillado con el colibrí de Tzintzuntzan en la portada."""

    def __init__(self, tex):
        self.tex = tex
        self.lista = compilar(self._modelo)

    def _modelo(self):
        cobre = Malla()
        cobre.agregar(caja(0.25, 0.32, 0.025, rep=3), pos=(0, 0, 0.034))     # portada (mira a +Z)
        cobre.agregar(caja(0.25, 0.32, 0.025, rep=3), pos=(0, 0, -0.034))    # contraportada
        cobre.agregar(caja(0.035, 0.32, 0.093, (0.75, 0.75, 0.75), rep=3), pos=(-0.125, 0, 0))  # lomo
        cobre.agregar(prisma(0.075, 0.075, 0.008, 14, (0.80, 0.80, 0.80)), pos=(0.01, 0.0, 0.047), giro_x=90)
        glBindTexture(GL_TEXTURE_2D, self.tex["cobre"])
        material(*BRILLO_COBRE)
        cobre.dibujar()
        material()
        detalles = Malla()
        detalles.agregar(caja(0.235, 0.30, 0.045, (0.93, 0.88, 0.76)), pos=(0.008, 0, 0))   # hojas
        detalles.agregar(plano_colibri(0.00055, (0.28, 0.13, 0.06)), pos=(0.012, 0.004, 0.0525))
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        detalles.dibujar()

    def dibujar(self):
        glCallList(self.lista)


class Aprendiz:
    def __init__(self, tex):
        self.tex = tex
        self.grimorio = Grimorio(tex)
        self.q = gluNewQuadric()
        gluQuadricNormals(self.q, GLU_SMOOTH)
        gluQuadricTexture(self.q, GL_TRUE)

        self.l_pierna = self._lista(self._pierna(), "blanco")
        self.l_tunica = self._lista(self._tunica(), "manta")
        self.l_faja = self._lista(self._faja(), "blanco")
        self.l_torso = compilar(self._torso)
        self.l_cabeza = compilar(self._cabeza)
        self.l_cabello = self._lista(self._cabello(), "blanco")
        self.l_cinta = self._lista(self._cinta(), "cobre", BRILLO_COBRE)
        self.l_brazo = self._lista(prisma(0.062, 0.056, 0.30, 7, PIEL, y0=-0.30), "blanco")
        self.l_antebrazo = self._lista(prisma(0.055, 0.046, 0.28, 7, PIEL, y0=-0.28), "blanco")
        self.l_brazal = self._lista(prisma(0.070, 0.064, 0.15, 9, y0=-0.23, rep_u=2), "cobre", BRILLO_COBRE)
        self.l_mano = compilar(self._esfera, 0.056, PIEL)
        self.l_cuello = self._lista(self._cuello(), "blanco")

        # Pose de reposo (en grados): (abrir hacia el lado, levantar al frente, doblar codo)
        self.brazo_der = REPOSO_DER
        self.brazo_izq = REPOSO_IZQ
        self.reiniciar()

    # ------------------------------------------------------------ movimiento (Avance 3)
    def reiniciar(self):
        self.carril = 0              # -1 izquierda, 0 centro, 1 derecha
        self.x = 0.0                 # posición real (va alcanzando al carril)
        self.vx = 0.0
        self.inclinacion = 0.0
        self.hechizo = None          # índice del último hechizo lanzado
        self.t_hechizo = 99.0        # segundos desde que lo lanzó

    def mover(self, paso):
        self.carril = max(-1, min(1, self.carril + paso))

    def ir_a(self, carril):
        self.carril = max(-1, min(1, carril))

    def lanzar(self, indice):
        self.hechizo, self.t_hechizo = indice, 0.0

    def envolvente(self):
        """Qué tanto está el brazo en la pose del hechizo: sube rápido (0.10 s), se queda y regresa (0.35 s)."""
        t = self.t_hechizo
        if t < 0.10:
            return _suave(t / 0.10)
        if t < 0.22:
            return 1.0
        if t < 0.57:
            return 1.0 - _suave((t - 0.22) / 0.35)
        return 0.0

    def actualizar(self, dt):
        objetivo = C.CARRILES_X[self.carril + 1]
        k = 1.0 - math.exp(-C.SUAVIDAD_CARRIL * dt)       # suavizado exponencial: frena al llegar
        nueva = self.x + (objetivo - self.x) * k
        self.vx = (nueva - self.x) / dt if dt > 0 else 0.0
        self.x = nueva
        meta = max(-C.INCLINACION_MAX, min(C.INCLINACION_MAX, -self.vx * 2.6))
        self.inclinacion += (meta - self.inclinacion) * (1.0 - math.exp(-14.0 * dt))
        self.t_hechizo += dt
        e = self.envolvente()
        if self.hechizo is None or e <= 0.0:
            self.brazo_der, self.brazo_izq = REPOSO_DER, REPOSO_IZQ
        else:
            der, izq = POSES[self.hechizo]
            self.brazo_der = _mezclar(REPOSO_DER, der, e)
            self.brazo_izq = _mezclar(REPOSO_IZQ, izq, e)

    @property
    def salto(self):
        """Pequeño brinco al cambiar de carril."""
        return 0.16 * min(1.0, abs(self.vx) / 9.0)

    def mano_derecha(self):
        """Posición aproximada de la mano derecha en el mundo (de ahí sale el fuego)."""
        return (self.x + 0.36, 1.45 + self.salto, -0.55)

    # ------------------------------------------------------------ piezas
    def _lista(self, malla, textura, brillo=None):
        def dibujo():
            glBindTexture(GL_TEXTURE_2D, self.tex[textura])
            if brillo:
                material(*brillo)
            else:
                material()
            malla.dibujar()
            material()
        return compilar(dibujo)

    def _esfera(self, radio, color, pedazos=12):
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        glColor3f(*color)
        gluSphere(self.q, radio, pedazos, max(6, pedazos * 2 // 3))

    def _pierna(self):
        m = Malla()
        m.agregar(prisma(0.075, 0.066, 0.74, 7, PIEL, y0=0.04))
        m.agregar(caja(0.12, 0.05, 0.25, SANDALIA), pos=(0, 0.025, -0.04))
        m.agregar(caja(0.13, 0.03, 0.03, SANDALIA), pos=(0, 0.10, -0.02))       # correa
        return m

    def _tunica(self):
        return prisma(0.37, 0.26, 0.70, 9, y0=0.62, rep_u=3, rep_v=2.0)

    def _faja(self):
        m = Malla()
        m.agregar(prisma(0.377, 0.36, 0.07, 9, TERRACOTA, y0=0.615, tapas=False))   # orilla de la túnica
        m.agregar(prisma(0.310, 0.300, 0.09, 9, FAJA, y0=1.00))                       # faja roja
        m.agregar(caja(0.07, 0.24, 0.02, FAJA), pos=(0.20, 0.90, -0.22), giro_y=-35)  # punta de la faja
        m.agregar(caja(0.52, 0.06, 0.10, CAPA), pos=(0.0, 1.43, 0.17))                 # cuello de la capa
        return m

    def _torso(self):
        glBindTexture(GL_TEXTURE_2D, self.tex["manta"])
        glColor3f(*MANTA)
        glPushMatrix()
        glTranslatef(0.0, 1.32, 0.0)
        glScalef(1.0, 0.55, 0.78)
        gluSphere(self.q, 0.29, 14, 10)
        glPopMatrix()

    def _cuello(self):
        return prisma(0.07, 0.07, 0.12, 8, PIEL, y0=1.38)

    def _cabeza(self):
        """Cabeza con cara: ojos, cejas (mirada seria) y boca. La cara mira a -Z."""
        self._esfera(0.165, PIEL, 16)
        cara = Malla()
        for lado in (-1, 1):
            cara.agregar(caja(0.045, 0.024, 0.012, OJOS), pos=(lado * 0.058, 0.010, -0.157))
            cara.agregar(caja(0.012, 0.010, 0.006, (0.95, 0.95, 0.92)), pos=(lado * 0.050, 0.016, -0.164))
            cara.agregar(caja(0.062, 0.013, 0.012, CABELLO), pos=(lado * 0.060, 0.046, -0.154), giro_z=lado * 14)
        cara.agregar(caja(0.048, 0.009, 0.010, (0.40, 0.20, 0.14)), pos=(0, -0.078, -0.150))
        glBindTexture(GL_TEXTURE_2D, self.tex["blanco"])
        cara.dibujar()

    def _cabello(self):
        """Media esfera inclinada + picos (cabello en punta, estilo anime)."""
        m = Malla()
        m.agregar(cupula(0.178, 12, 4, CABELLO), pos=(0, 0.005, 0.01), giro_x=24, escala=(1.03, 1.0, 1.05))
        picos = [  # (x, y, z, inclinación hacia atrás, inclinación lateral, tamaño)
            (0.00, 0.15, 0.02, 25, 0, 1.0), (-0.08, 0.13, 0.03, 35, 32, 0.9), (0.08, 0.13, 0.03, 35, -32, 0.9),
            (-0.12, 0.08, 0.06, 58, 55, 0.8), (0.12, 0.08, 0.06, 58, -55, 0.8), (0.00, 0.11, 0.10, 72, 0, 1.0),
            (-0.06, 0.05, 0.13, 98, 25, 0.9), (0.06, 0.05, 0.13, 98, -25, 0.9),
            (-0.05, 0.13, -0.10, -28, 18, 0.7), (0.04, 0.14, -0.11, -30, -14, 0.65), (0.10, 0.11, -0.08, -24, -40, 0.6),
        ]
        for x, y, z, atras, lado, s in picos:
            m.agregar(prisma(0.065, 0.0, 0.26, 4, CABELLO), pos=(x, y, z), escala=s, giro_x=atras, giro_z=lado)
        return m

    def _cinta(self):
        m = Malla()
        m.agregar(prisma(0.172, 0.172, 0.036, 14, tapas=False, rep_u=3), pos=(0, 0.045, 0))
        for lado in (-1, 1):
            m.agregar(caja(0.03, 0.20, 0.008, rep=3), pos=(lado * 0.03, -0.04, 0.178), giro_x=18, giro_z=lado * 10)
        return m

    # ------------------------------------------------------------ dibujar
    def _brazo(self, lado, pose, t, efectos, con_llama):
        abrir, levantar, codo = pose
        glPushMatrix()
        glTranslatef(lado * 0.29, 1.32, 0.0)       # hombro
        glRotatef(lado * abrir, 0, 0, 1)
        glRotatef(levantar, 1, 0, 0)
        glCallList(self.l_brazo)
        glTranslatef(0.0, -0.30, 0.0)              # codo
        glRotatef(codo, 1, 0, 0)
        glCallList(self.l_antebrazo)
        glCallList(self.l_brazal)
        glTranslatef(0.0, -0.30, 0.0)              # mano
        glCallList(self.l_mano)
        if con_llama:
            # se deshacen las rotaciones para que el fuego apunte hacia arriba en el mundo
            glRotatef(-(levantar + codo), 1, 0, 0)
            glRotatef(-lado * abrir, 0, 0, 1)
            glTranslatef(0.0, 0.05, 0.0)
            efectos.llama(t, 3.0, escala=0.55)
        glPopMatrix()

    def _capa(self, t):
        """La capa se calcula cada cuadro para que ondee con el viento (senos)."""
        filas, columnas = 5, 4
        puntos = []
        for i in range(filas):
            v = i / (filas - 1)
            y = 1.43 - v * 0.96
            ancho = 0.25 + v * 0.20
            fila = []
            for j in range(columnas):
                u = j / (columnas - 1)
                x = (u * 2 - 1) * ancho
                z = 0.24 + v * 0.20 + v * v * (0.06 * math.sin(t * 1.9 + u * 2.2) + 0.02 * math.sin(t * 3.1 + u * 4))
                fila.append((x, y, z, u, v))
            puntos.append(fila)
        glBindTexture(GL_TEXTURE_2D, self.tex["manta"])
        glColor3f(*CAPA)
        glBegin(GL_QUADS)
        glNormal3f(0.0, 0.29, 0.96)
        for i in range(filas - 1):
            for j in range(columnas - 1):
                for x, y, z, u, v in (puntos[i][j], puntos[i][j + 1], puntos[i + 1][j + 1], puntos[i + 1][j]):
                    glTexCoord2f(u * 2, v * 3)
                    glVertex3f(x, y, z)
        glEnd()

    def dibujar(self, t, efectos, quieto=False):
        """quieto=True: en la vitrina (sin carril ni inclinación)."""
        estado.modo_iluminado()
        respira = math.sin(t * 2.2) * 0.012
        x = 0.0 if quieto else self.x
        glPushMatrix()
        if not quieto:
            glTranslatef(x, self.salto, 0.0)                 # TRASLACIÓN: carril y brinco
            glRotatef(self.inclinacion, 0, 0, 1)             # ROTACIÓN: se ladea al moverse
            glRotatef(self.inclinacion * 0.6, 0, 1, 0)       # y voltea un poco hacia allá
        for lado in (-1, 1):                       # piernas
            glPushMatrix()
            glTranslatef(lado * 0.11, 0.0, 0.0)
            glCallList(self.l_pierna)
            glPopMatrix()
        glTranslatef(0.0, respira, 0.0)            # todo lo de arriba respira
        glCallList(self.l_tunica)
        glCallList(self.l_faja)
        glCallList(self.l_torso)
        glCallList(self.l_cuello)
        glPushMatrix()                              # cabeza
        glTranslatef(0.0, 1.60, 0.0)
        glScalef(1.12, 1.12, 1.12)                 # cabeza un poco grande, estilo anime
        glRotatef(math.sin(t * 0.7) * 5.0, 0, 1, 0)
        glCallList(self.l_cabeza)
        glCallList(self.l_cabello)
        glCallList(self.l_cinta)
        glPopMatrix()
        self._brazo(1, self.brazo_der, t, efectos, con_llama=True)
        self._brazo(-1, self.brazo_izq, t, efectos, con_llama=False)
        self._capa(t)
        e = 0.0 if quieto else self.envolvente()
        color = C.COBRE if (quieto or self.hechizo is None) else C.HECHIZOS[self.hechizo][1]
        vuelta = 0.0 if quieto else 360.0 * _suave(min(1.0, self.t_hechizo / 0.45))
        glPushMatrix()                              # grimorio flotando junto a la mano izquierda
        glTranslatef(-0.66, 1.06 + math.sin(t * 1.6) * 0.05 + 0.12 * e, -0.18)
        glRotatef(32 + math.sin(t * 0.9) * 8 + vuelta, 0, 1, 0)     # ROTACIÓN: da una vuelta al lanzar
        glRotatef(-12, 1, 0, 0)
        glScalef(1.0 + 0.45 * e, 1.0 + 0.45 * e, 1.0 + 0.45 * e)    # ESCALAMIENTO: crece al lanzar
        self.grimorio.dibujar()
        efectos.halo_aqui(0.0, 0.38 + 0.25 * e, color if e > 0 else C.COBRE, 0.22 + 0.6 * e)
        glPopMatrix()
        glPopMatrix()
        efectos.mancha(x + 0.3, -0.5, 2.4, C.FUEGO, 0.35 + 0.05 * math.sin(t * 17))
