"""Vitrina: cada modelo solo, sobre una plataforma, girando para verlo por todos lados."""
from OpenGL.GL import glPopMatrix, glPushMatrix, glRotatef, glScalef, glTranslatef

from . import estado


class Vitrina:
    def __init__(self, escenario, aprendiz, modelos):
        self.escenario = escenario
        g = modelos
        # (nombre, descripción, función que dibuja, altura para encuadrar, giro inicial)
        self.items = [
            ("El aprendiz", "Protagonista: aprendiz de forjador que se hizo su propio grimorio",
             lambda t, e: aprendiz.dibujar(t, e, quieto=True), 1.95, 200.0),
            ("Grimorio de cobre", "Cobre martillado (Santa Clara del Cobre) con el colibrí de Tzintzuntzan",
             self._grimorio(aprendiz), 2.0, 20.0),
            ("Guerrero de obsidiana", "Lo vence la lanza de fuego · tecla 1 o índice arriba",
             lambda t, e: g["guerrero"].dibujar(t, e), 2.45, 20.0),
            ("Flecha de obsidiana", "Se bloquea con el escudo de cobre · tecla 2 o puño",
             self._flecha(g["flecha"]), 2.0, 60.0),
            ("Portaescudo", "Su escudo resiste el fuego: se vence con el rayo · tecla 3 o V",
             lambda t, e: g["portaescudo"].dibujar(t, e), 2.45, 25.0),
            ("Enjambre de esquirlas", "Se limpia con la onda · tecla 4 o palma abierta",
             lambda t, e: g["enjambre"].dibujar(t, e), 2.0, 0.0),
            ("Gigante de obsidiana (jefe)", "Es el guerrero escalado 2.4 veces; sus runas marcan el orden",
             lambda t, e: g["gigante"].dibujar(t, e), 5.9, 20.0),
            ("Antorcha de cobre", "Su fuego viene de Curicaueri; ilumina el paso",
             lambda t, e: escenario.dibujar_antorcha_sola(t, e), 2.9, 0.0),
        ]
        self.indice = 0
        self.giro = self.items[0][4]

    def _grimorio(self, aprendiz):
        def dibujar(t, e):
            glPushMatrix()
            glTranslatef(0.0, 1.0, 0.0)
            glScalef(4.0, 4.0, 4.0)
            aprendiz.grimorio.dibujar()
            e.halo_aqui(0.0, 0.3, (0.86, 0.52, 0.28), 0.25)
            glPopMatrix()
        return dibujar

    def _flecha(self, flecha):
        def dibujar(t, e):
            glPushMatrix()
            glTranslatef(0.0, 1.0, 0.0)
            glScalef(1.6, 1.6, 1.6)
            flecha.dibujar(t, e)
            glPopMatrix()
        return dibujar

    @property
    def actual(self):
        return self.items[self.indice]

    def cambiar(self, paso):
        self.indice = (self.indice + paso) % len(self.items)
        self.giro = self.actual[4]

    def actualizar(self, dt, girando=True):
        if girando:
            self.giro = (self.giro + 22.0 * dt) % 360

    def dibujar(self, t, efectos):
        self.escenario.dibujar_vitrina(t, efectos)
        estado.modo_iluminado()
        glPushMatrix()
        glRotatef(self.giro, 0, 1, 0)
        self.actual[2](t, efectos)
        glPopMatrix()
