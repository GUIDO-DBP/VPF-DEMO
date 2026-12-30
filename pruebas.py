"""Pruebas del VPF.   Uso:  python pruebas.py

1. Toy example: cada valor calculado a mano.
2. Bosques al azar: mismo resultado que la fuerza bruta.
"""

import copy
import math
import random

from toy import (CAPACIDAD, FARMACIAS, Q1, Q2, R, RADIO, bosque_toy, cuadras,
                 nombres)
from vpf import VPF, Hoja, al_azar, fuerza_bruta

comprobaciones = 0


def comprobar(que, obtenido, esperado):
    """Detiene las pruebas si algo no coincide, y muestra ambos valores."""
    global comprobaciones
    comprobaciones += 1
    if obtenido != esperado:
        raise AssertionError(f"{que}: salió {obtenido}, se esperaba {esperado}")


def en_orden(puntos):
    return [p.nombre for p in puntos]


# --- 1. Toy example ---------------------------------------------------------

def probar_construccion():
    traza = []
    bosque = bosque_toy(traza)
    comprobar("cantidad de árboles", len(bosque.arboles), 3)
    raiz1, raiz2 = [paso for paso in traza if paso["tipo"] == "nodo"]

    comprobar("pivote 1", raiz1["pivote"].nombre, "A")
    comprobar("distancias a A",
              {o.nombre: d for o, d in raiz1["distancias"]},
              dict(B=2, C=5, D=3, E=5, F=7, G=7, H=7, I=9, J=7, K=7, L=9,
                   M=14, N=11, O=12, P=12))
    comprobar("m del árbol 1", raiz1["m"], 7)
    comprobar("interior 1", en_orden(raiz1["interior"]), list("BCDE"))
    comprobar("medio 1", en_orden(raiz1["medio"]), list("FGHIJKL"))
    comprobar("exterior 1", en_orden(raiz1["exterior"]), list("MNOP"))

    comprobar("pivote 2", raiz2["pivote"].nombre, "F")
    comprobar("distancias a F",
              {o.nombre: d for o, d in raiz2["distancias"]},
              dict(G=8, H=6, I=12, J=4, K=12, L=8))
    comprobar("m del árbol 2", raiz2["m"], 8)
    comprobar("interior 2", en_orden(raiz2["interior"]), list("HJ"))
    comprobar("medio 2", en_orden(raiz2["medio"]), list("GL"))
    comprobar("exterior 2", en_orden(raiz2["exterior"]), list("IK"))

    comprobar("árbol 3 es hoja", isinstance(bosque.arboles[2], Hoja), True)
    comprobar("árbol 3", en_orden(bosque.arboles[2].puntos), list("GL"))
    comprobar("distancias de construcción", bosque.conteo["construccion"], 15 + 6)
    print("  construcción: 3 árboles,", bosque.conteo["construccion"], "distancias")


def probar_nodo(paso, pivote, x, intervalo, visitas):
    comprobar("pivote visitado", paso["pivote"].nombre, pivote)
    comprobar(f"d(q,{pivote})", paso["x"], x)
    comprobar("intervalo", paso["intervalo"], intervalo)
    comprobar("interior, medio, exterior",
              (paso["interior"], paso["medio"], paso["exterior"]), visitas)


def probar_hoja(paso, medidos):
    comprobar("distancias en la hoja",
              {o.nombre: d for o, d in paso["medidos"]}, medidos)


def probar_consulta_1():
    bosque, traza = bosque_toy(), []
    resultado = bosque.buscar(Q1, RADIO, traza)
    comprobar("pasos de Q1", len(traza), 2)
    probar_nodo(traza[0], "A", 13, (11, 15), (False, False, True))
    probar_hoja(traza[1], dict(M=1, N=2, O=9, P=5))
    comprobar("resultado de Q1", nombres(resultado), ["M", "N"])
    comprobar("distancias de Q1", bosque.conteo["busqueda"], 5)
    comprobar("Q1 contra fuerza bruta", nombres(resultado),
              nombres(fuerza_bruta(FARMACIAS, Q1, RADIO, cuadras)))
    print("  Q1:", nombres(resultado), "con", bosque.conteo["busqueda"],
          "distancias; fuerza bruta usa", len(FARMACIAS))


def probar_consulta_2():
    bosque, traza = bosque_toy(), []
    resultado = bosque.buscar(Q2, RADIO, traza)
    comprobar("pasos de Q2", len(traza), 5)
    probar_nodo(traza[0], "A", 6, (4, 8), (True, True, False))
    probar_hoja(traza[1], dict(B=4, C=7, D=5, E=1))
    probar_nodo(traza[2], "F", 7, (5, 9), (True, True, False))
    probar_hoja(traza[3], dict(H=1, J=3))
    probar_hoja(traza[4], dict(G=1, L=3))
    comprobar("resultado de Q2", nombres(resultado), ["E", "G", "H"])
    comprobar("distancias de Q2", bosque.conteo["busqueda"], 10)
    comprobar("Q2 contra fuerza bruta", nombres(resultado),
              nombres(fuerza_bruta(FARMACIAS, Q2, RADIO, cuadras)))
    print("  Q2:", nombres(resultado), "con", bosque.conteo["busqueda"],
          "distancias; fuerza bruta usa", len(FARMACIAS))


def probar_vpt_en_consulta_2():
    """Con rho = 0 no hay medio: el VPF se convierte en un VPT."""
    vpt, traza = VPF(FARMACIAS, cuadras, 0, CAPACIDAD), []
    resultado = vpt.buscar(Q2, RADIO, traza)
    comprobar("el VPT es un solo árbol", len(vpt.arboles), 1)
    comprobar("raíz del VPT", (traza[0]["pivote"].nombre, traza[0]["m"]), ("A", 7))
    comprobar("el VPT visita los dos lados de la raíz",
              (traza[0]["interior"], traza[0]["exterior"]), (True, True))
    comprobar("resultado del VPT", nombres(resultado), ["E", "G", "H"])
    print("  Q2 con VPT (rho = 0): mismos puntos,", vpt.conteo["busqueda"],
          "distancias; visita los dos lados de la raíz")


def probar_insercion():
    original = bosque_toy()
    bosque, traza = copy.deepcopy(original), []
    bosque.insertar(R, traza)
    comprobar("d(R,A) y zona", (traza[0]["d"], traza[0]["zona"]), (9, "medio"))
    comprobar("d(R,F) y zona", (traza[1]["d"], traza[1]["zona"]), (4, "interior"))
    comprobar("hoja final", en_orden(traza[2]["puntos"]), list("HJR"))
    comprobar("distancias de inserción", bosque.conteo["insercion"], 2)
    comprobar("el original no cambió",
              en_orden(original.arboles[1].interior.puntos), list("HJ"))
    comprobar("R se encuentra", nombres(bosque.buscar(R, 0)), ["R"])
    print("  inserción de R: hoja [H, J, R],", bosque.conteo["insercion"], "distancias")


# --- 2. Bosques al azar contra fuerza bruta ---------------------------------

def euclidiana(a, b):
    return math.dist(a, b)


def manhattan(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def puntos_reales(azar, n):
    return [(azar.random() * 10, azar.random() * 10) for _ in range(n)]


def puntos_enteros(azar, n):
    """Pocas posiciones posibles: aparecen repetidos y muchos empates."""
    return [(azar.randrange(6), azar.randrange(6)) for _ in range(n)]


def contar_puntos(nodo):
    if isinstance(nodo, Hoja):
        return len(nodo.puntos)
    return 1 + contar_puntos(nodo.interior) + contar_puntos(nodo.exterior)


def comparar(bosque, puntos, consultas, radios, distancia):
    """Cada punto está una sola vez y cada consulta da lo mismo que medir todo."""
    comprobar("puntos en el bosque",
              sum(contar_puntos(a) for a in bosque.arboles), len(puntos))
    for q in consultas:
        for r in radios:
            comprobar(f"consulta {q} con r={r}",
                      sorted(bosque.buscar(q, r)),
                      sorted(fuerza_bruta(puntos, q, r, distancia)))
            if bosque.conteo["busqueda"] > len(puntos):
                raise AssertionError("midió más veces que la fuerza bruta")


def probar_al_azar():
    azar = random.Random(2026)
    casos = 0
    radios = [0, 0.5, 1, 2, 5]  # hay radios menores, iguales y mayores que rho
    for generar, distancia in [(puntos_reales, euclidiana),
                               (puntos_enteros, manhattan)]:
        for n in [0, 1, 2, 5, 30, 200]:
            for rho in [0, 0.5, 1, 2, 50]:  # con 50 todo cae en el medio
                for capacidad in [1, 4]:
                    puntos = generar(azar, n)
                    bosque = VPF(puntos, distancia, rho, capacidad, al_azar(casos))
                    consultas = generar(azar, 4) + puntos[:2]
                    comparar(bosque, puntos, consultas, radios, distancia)

                    nuevos = generar(azar, 40)
                    for p in nuevos:
                        bosque.insertar(p)
                    comparar(bosque, puntos + nuevos, consultas + nuevos[:2],
                             radios, distancia)
                    casos += 1
    print(f"  {casos} bosques (n de 0 a 200, rho de 0 a 50), antes y después de "
          "insertar 40 puntos")


def probar_un_solo_lado():
    """Si r <= rho, nunca se visitan interior y exterior del mismo nodo."""
    azar = random.Random(7)
    puntos = puntos_reales(azar, 500)
    bosque = VPF(puntos, euclidiana, 1, 4, al_azar(7))
    for r in [0, 0.5, 1]:
        for q in puntos_reales(azar, 50):
            traza = []
            bosque.buscar(q, r, traza)
            dobles = [p for p in traza if p["tipo"] == "nodo"
                      and p["interior"] and p["exterior"]]
            comprobar("nodos con ambos lados", len(dobles), 0)
    print("  con r <= rho nunca se visitaron ambos lados (150 consultas)")


if __name__ == "__main__":
    print("Toy example")
    probar_construccion()
    probar_consulta_1()
    probar_consulta_2()
    probar_vpt_en_consulta_2()
    probar_insercion()
    print("Contra fuerza bruta")
    probar_al_azar()
    probar_un_solo_lado()
    print(f"TODO CORRECTO: {comprobaciones} comprobaciones")
