"""Datos del toy example: 16 farmacias en un mapa de cuadras.

Los usan las pruebas, las diapositivas y la demo, para que todo salga de aquí.
"""

from collections import namedtuple

from vpf import VPF

Punto = namedtuple("Punto", "nombre x y")

FARMACIAS = [
    Punto("A", 0, 0), Punto("B", 0, 2), Punto("C", 5, 0), Punto("D", 3, 0),
    Punto("E", 2, 3), Punto("F", 6, 1), Punto("G", 2, 5), Punto("H", 3, 4),
    Punto("I", 1, 8), Punto("J", 4, 3), Punto("K", 0, 7), Punto("L", 3, 6),
    Punto("M", 10, 4), Punto("N", 10, 1), Punto("O", 5, 7), Punto("P", 7, 5),
]

RHO = 2
RADIO = 2
CAPACIDAD = 4

Q1 = Punto("Q1", 10, 3)  # caso con mucha poda
Q2 = Punto("Q2", 2, 4)   # caso que muestra por qué es un bosque
R = Punto("R", 5, 4)     # punto que se inserta


def cuadras(a, b):
    """Distancia Manhattan: cuadras que se caminan de a hasta b."""
    return abs(a.x - b.x) + abs(a.y - b.y)


def bosque_toy(traza=None):
    return VPF(FARMACIAS, cuadras, RHO, CAPACIDAD, traza=traza)


def nombres(puntos):
    """Nombres en orden alfabético, para mostrar y comparar."""
    return sorted(p.nombre for p in puntos)
