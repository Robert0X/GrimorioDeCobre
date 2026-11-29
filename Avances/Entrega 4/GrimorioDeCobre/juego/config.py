"""Ajustes del juego en un solo lugar: medidas, colores y opciones.

Todas las medidas están en metros (1 unidad = 1 m).
El aprendiz está en el origen y mira hacia -Z; los enemigos llegan desde -Z.
"""

TITULO = "Grimorio de Cobre: La defensa de Taximaroa"
SUBTITULO = "Avance 4 · Mecánicas y jugabilidad"
AUTORES = (
    "José Roberto García Correa · 23121108",
    "Alvaro Jesus Cortes Valencia · 23121050",
    "Irving Alejandro Rodríguez Diaz · 25120251",
)

# ---------------------------------------------------------------- Ventana
ANCHO_MAXIMO = 1280        # en modo ventana; en pantalla completa usa la del monitor
FPS_MAXIMO = 60
MSAA = 4                   # antialiasing; si la tarjeta no lo acepta se apaga solo

# ---------------------------------------------------------------- Mundo
CARRILES_X = (-3.0, 0.0, 3.0)
BORDE_CAMINO = 4.5         # el camino va de x = -4.5 a x = 4.5 (3 carriles de 3 m)
Z_CAMINO_INICIO = 16.0
Z_CAMINO_FIN = -200.0
Z_LINEA_DEFENSA = -2.5     # si un enemigo cruza esta línea, pierdes una llama
Z_PORTAL = -118.0          # portal de obsidiana: de ahí salen los enemigos
X_ANTORCHAS = 5.9
Z_ANTORCHAS = [8.0 - 14.0 * i for i in range(13)]   # 8, -6, -20, ... , -160

# ---------------------------------------------------------------- Cámara
FOV = 60.0                 # campo de visión vertical, en grados
CERCA, LEJOS = 0.3, 900.0  # planos de recorte
OJO_JUEGO = (0.0, 3.0, 5.3)
CENTRO_JUEGO = (0.0, 1.45, -10.0)

# ---------------------------------------------------------------- Colores (RGB de 0 a 1)
CIELO_CENIT = (0.035, 0.030, 0.075)
CIELO_MEDIO = (0.115, 0.088, 0.175)
HORIZONTE = (0.270, 0.180, 0.260)      # también es el color de la niebla
LUNA = (0.960, 0.930, 0.860)
DIRECCION_LUNA = (-0.455, 0.242, -0.857)  # dónde se ve la luna en el cielo (14° de alto)

DIRECCION_LUZ_LUNA = (-0.45, 0.42, -0.79)  # la luz viene un poco más de arriba
LUZ_LUNA = (0.50, 0.54, 0.80)          # luz principal, fría
DIRECCION_RELLENO = (0.25, 0.60, 1.0)  # luz de relleno: viene de atrás de la cámara
LUZ_RELLENO = (0.44, 0.30, 0.19)       # cálida, como las antorchas que quedan atrás
LUZ_AMBIENTE = (0.17, 0.14, 0.21)

NIEBLA_DENSIDAD = 0.0072               # niebla exponencial (GL_EXP2)

COBRE = (0.86, 0.52, 0.28)
FUEGO = (1.00, 0.52, 0.18)
MORADO = (0.66, 0.46, 1.00)            # brillo de las grietas de obsidiana
OJOS = (0.88, 0.82, 1.00)
DORADO = (0.95, 0.75, 0.48)            # línea de defensa

# Los cuatro hechizos (mismos colores que en el Avance 1)
HECHIZO_FUEGO = (0.95, 0.53, 0.35)
HECHIZO_ESCUDO = (0.89, 0.69, 0.31)
HECHIZO_RAYO = (0.43, 0.71, 0.93)
HECHIZO_ONDA = (0.38, 0.81, 0.68)

# ---------------------------------------------------------------- Avance 3: movimiento
SUAVIDAD_CARRIL = 11.0     # qué tan rápido llega el aprendiz a su carril (más grande = más rápido)
INCLINACION_MAX = 16.0     # grados que se ladea al cambiar de carril

# Enemigos: velocidad (m/s) con la que avanzan hacia la línea de defensa
VELOCIDAD = {"guerrero": 1.7, "portaescudo": 1.25, "flecha": 6.5, "enjambre": 2.3, "gigante": 1.25}
Z_APARECER = Z_PORTAL + 4.0  # salen un poco delante del portal

# Hechizos: (nombre, color, tecla, gesto, enemigo que vence, espera en segundos)
HECHIZOS = [
    ("Fuego", HECHIZO_FUEGO, "1", "índice", "guerrero", 0.35),
    ("Escudo", HECHIZO_ESCUDO, "2", "puño", "flecha", 0.9),
    ("Rayo", HECHIZO_RAYO, "3", "V", "portaescudo", 0.8),
    ("Onda", HECHIZO_ONDA, "4", "palma", "enjambre", 1.1),
]
VELOCIDAD_FUEGO = 30.0     # m/s
ALCANCE_FUEGO = 70.0       # m
RADIO_ONDA = 16.0          # m

# ---------------------------------------------------------------- Avance 4: reglas del juego
VIDAS = 5                  # llamas de vida al empezar
VIDAS_GIGANTE = 2          # las que quita el gigante si llega a la línea
PUNTOS_ROMPER = 100        # por enemigo roto con el hechizo correcto (se multiplica por el combo)
PUNTOS_RUNA = 300          # por cada runa del gigante rota en orden
PUNTOS_JEFE = 2000         # por vencer al gigante
FURIA_GIGANTE = 2.2       # con la última runa, el gigante camina 2.2 veces más rápido
COMBO_MAX = 5
ORDEN_RUNAS = (0, 2, 3)    # fuego -> rayo -> onda (índices de HECHIZOS)

# Iluminación del nivel de noche: luna y relleno más débiles, niebla oscura
NOCHE_LUNA = (0.20, 0.22, 0.36)
NOCHE_RELLENO = (0.10, 0.07, 0.05)
NOCHE_AMBIENTE = (0.058, 0.052, 0.082)
NOCHE_HORIZONTE = (0.075, 0.055, 0.10)
NOCHE_NIEBLA = 0.0105
