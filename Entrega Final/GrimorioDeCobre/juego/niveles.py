"""Los cuatro niveles del juego (Avance 4).

Cada nivel enseña un hechizo nuevo (la página nueva del grimorio) y trae los enemigos que se vencen
con lo que ya sabes. Se gana el nivel al romper 'meta' enemigos con el hechizo correcto; el último
nivel se gana al vencer al gigante rompiendo sus tres runas en orden: fuego -> rayo -> onda.

| Nivel | Nombre              | Hechizo nuevo | Enemigos                                   | Para ganar        |
| 1     | El paso             | Fuego         | guerreros                                  | romper 8          |
| 2     | Lluvia de obsidiana | Escudo        | guerreros y flechas                        | romper 12         |
| 3     | La noche            | Rayo          | guerreros, flechas y portaescudos          | romper 14         |
| 4     | El gigante          | Onda          | todos, más el gigante                      | vencer al gigante |
"""

NIVELES = [
    {"numero": 1, "nombre": "El paso", "hechizos": 1, "nuevo": 0,
     "mezcla": (("guerrero", 1.0),),
     "meta": 8, "intervalo": (2.4, 3.4), "max_vivos": 4, "noche": False, "jefe": False,
     "consejo": "Los guerreros caen con fuego. Ponte en su carril y lanza."},
    {"numero": 2, "nombre": "Lluvia de obsidiana", "hechizos": 2, "nuevo": 1,
     "mezcla": (("guerrero", 0.55), ("flecha", 0.45)),
     "meta": 12, "intervalo": (2.1, 3.0), "max_vivos": 5, "noche": False, "jefe": False,
     "consejo": "Las flechas son rápidas: pon el escudo cuando ya estén cerca."},
    {"numero": 3, "nombre": "La noche", "hechizos": 3, "nuevo": 2,
     "mezcla": (("guerrero", 0.40), ("flecha", 0.25), ("portaescudo", 0.35)),
     "meta": 14, "intervalo": (1.9, 2.7), "max_vivos": 6, "noche": True, "jefe": False,
     "consejo": "Está oscuro: tus hechizos iluminan el camino. El portaescudo resiste el fuego."},
    {"numero": 4, "nombre": "El gigante", "hechizos": 4, "nuevo": 3,
     "mezcla": (("guerrero", 0.30), ("flecha", 0.20), ("portaescudo", 0.20), ("enjambre", 0.30)),
     "meta": None, "intervalo": (3.0, 4.0), "max_vivos": 4, "noche": False, "jefe": True,
     "consejo": "Rompe sus runas en orden: fuego, rayo y onda. Si te equivocas, se reinician."},
]

# Para qué sirve cada hechizo (se muestra en la página nueva del grimorio)
USO_HECHIZO = [
    "Vence al guerrero",
    "Bloquea la flecha",
    "Rompe al portaescudo",
    "Limpia el enjambre",
]
