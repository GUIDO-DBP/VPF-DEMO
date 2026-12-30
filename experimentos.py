"""Compara VPF, VPT y fuerza bruta.   Uso:  python experimentos.py

Los tres métodos reciben los mismos puntos, las mismas consultas y la misma
distancia (euclidiana). El VPT es el mismo código con rho = 0: sin medio, un árbol.

Experimento 1: crece n, con el mismo radio para todas las dimensiones.
Experimento 2: crece la dimensión. Ahí un radio fijo engaña, porque el espacio se
vacía y casi no quedan puntos cerca. Por eso r se ajusta para atrapar unos 10.

Guarda resultados/experimentos.csv, resultados/dimension.csv y dos gráficos.
"""

import csv
import math
import random
import statistics
import time
from pathlib import Path

from vpf import VPF, Hoja, al_azar, fuerza_bruta

CARPETA = Path(__file__).resolve().parent / "resultados"
SEMILLA = 2026
CANTIDADES = [100, 1_000, 10_000]
DIMENSIONES = [2, 4, 8, 16]
RADIO = 0.1
RHOS = [0.05, 0.1, 0.2]  # menor, igual y mayor que el radio
CAPACIDAD = 8
CONSULTAS = 50
INSERCIONES = 100
REPETICIONES = 3  # el tiempo es el menor de 3 corridas, para reducir el ruido


def crear_puntos(azar, n, dimension):
    """Puntos uniformes en el cubo [0, 1] de la dimensión pedida."""
    return [tuple(azar.random() for _ in range(dimension)) for _ in range(n)]


def contar(nodo):
    if isinstance(nodo, Hoja):
        return len(nodo.puntos)
    return 1 + contar(nodo.interior) + contar(nodo.exterior)


def cronometrar(buscar, consultas):
    """Milisegundos por consulta: el menor de varias corridas."""
    tiempos = []
    for _ in range(REPETICIONES):
        inicio = time.perf_counter()
        for q in consultas:
            buscar(q)
        tiempos.append(time.perf_counter() - inicio)
    return round(1000 * min(tiempos) / len(consultas), 4)


def medir_fuerza_bruta(puntos, consultas, r):
    def buscar(q):
        return fuerza_bruta(puntos, q, r, math.dist)
    respuestas = [sorted(buscar(q)) for q in consultas]
    fila = {"metodo": "Fuerza bruta", "rho": "", "arboles": "", "fuera_arbol_1": "",
            "dist_construccion": 0, "seg_construccion": 0,
            "dist_consulta": len(puntos), "dist_peor_consulta": len(puntos),
            "ms_consulta": cronometrar(buscar, consultas), "dist_insercion": 0}
    return fila, respuestas


def medir_bosque(metodo, rho, puntos, consultas, nuevos, correctas, r):
    inicio = time.perf_counter()
    bosque = VPF(puntos, math.dist, rho, CAPACIDAD, al_azar(SEMILLA))
    seg_construccion = time.perf_counter() - inicio
    arboles = len(bosque.arboles)
    fuera = 1 - contar(bosque.arboles[0]) / len(puntos)

    distancias, respuestas = [], []
    for q in consultas:
        respuestas.append(sorted(bosque.buscar(q, r)))
        distancias.append(bosque.conteo["busqueda"])
    if respuestas != correctas:
        raise AssertionError(f"{metodo} con rho={rho} no coincide con la fuerza bruta")

    ms_consulta = cronometrar(lambda q: bosque.buscar(q, r), consultas)

    insercion = 0
    for p in nuevos:
        bosque.insertar(p)
        insercion += bosque.conteo["insercion"]
    return {"metodo": metodo, "rho": rho, "arboles": arboles,
            "fuera_arbol_1": round(fuera, 4),
            "dist_construccion": bosque.conteo["construccion"],
            "seg_construccion": round(seg_construccion, 4),
            "dist_consulta": statistics.mean(distancias),
            "dist_peor_consulta": max(distancias), "ms_consulta": ms_consulta,
            "dist_insercion": insercion / len(nuevos)}


def comparar(n, dimension, semilla, r=None):
    """Mide los tres métodos con los mismos datos. Si r es None, lo ajusta."""
    azar = random.Random(semilla)
    puntos = crear_puntos(azar, n, dimension)
    consultas = crear_puntos(azar, CONSULTAS, dimension)
    nuevos = crear_puntos(azar, INSERCIONES, dimension)
    if r is None:
        r = radio_para_diez(puntos, crear_puntos(azar, CONSULTAS, dimension))
        rhos = [r / 2, r, 2 * r]
    else:
        rhos = RHOS

    fila, correctas = medir_fuerza_bruta(puntos, consultas, r)
    filas = [fila, medir_bosque("VPT", 0, puntos, consultas, nuevos, correctas, r)]
    filas += [medir_bosque("VPF", rho, puntos, consultas, nuevos, correctas, r)
              for rho in rhos]
    encontrados = sum(map(len, correctas)) / CONSULTAS
    filas = [{"n": n, "dimension": dimension, "semilla": semilla, "r": r, **f,
              "resultados_por_consulta": encontrados,
              "desviacion_sobre_media": dispersion(puntos, consultas)} for f in filas]
    for f in filas:
        rho = f"{f['rho']:.2f}" if f["rho"] != "" else ""
        print(f"{n:>6} {dimension:>3} {r:>5.2f} {f['metodo']:<13}{rho:>5} "
              f"{f['arboles']!s:>8} {f['dist_consulta']:>10.1f} "
              f"{f['dist_peor_consulta']:>6} {f['ms_consulta']:>8.3f} "
              f"{f['dist_construccion']:>10}", flush=True)
    return filas


def radio_para_diez(puntos, muestra):
    """Radio que atrapa unos 10 puntos. Usa consultas que después no se evalúan."""
    decimos = [sorted(math.dist(q, o) for o in puntos)[9] for q in muestra]
    return statistics.median(decimos)


def dispersion(puntos, consultas):
    """Desviación entre media de las distancias: si es chica, todas se parecen."""
    distancias = [math.dist(q, o) for q in consultas[:10] for o in puntos[:1000]]
    return round(statistics.pstdev(distancias) / statistics.mean(distancias), 4)


def encabezado(titulo):
    print(f"\n{titulo}\n{'n':>6} {'dim':>3} {'r':>5} {'método':<13}{'rho':>5} {'árboles':>8} "
          f"{'dist.':>10} {'peor':>6} {'ms':>8} {'constr.':>10}")


def experimento_cantidad():
    encabezado("Experimento 1: crece n (r = 0.1)")
    return [fila for n in CANTIDADES for d in DIMENSIONES
            for fila in comparar(n, d, SEMILLA + n + d, RADIO)]


def experimento_dimension():
    encabezado("Experimento 2: crece la dimensión (r atrapa unos 10 puntos)")
    return [fila for d in DIMENSIONES for semilla in (1, 2, 3)
            for fila in comparar(1_000, d, semilla)]


def guardar_csv(filas, nombre):
    CARPETA.mkdir(exist_ok=True)
    with open(CARPETA / nombre, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=filas[0].keys())
        escritor.writeheader()
        escritor.writerows(filas)


if __name__ == "__main__":
    comienzo = time.perf_counter()
    por_cantidad = experimento_cantidad()
    guardar_csv(por_cantidad, "experimentos.csv")
    por_dimension = experimento_dimension()
    guardar_csv(por_dimension, "dimension.csv")
    print(f"\nTodas las respuestas coinciden con la fuerza bruta. "
          f"Tiempo total: {time.perf_counter() - comienzo:.0f} s")
    try:
        import matplotlib  # solo se usa para dibujar
    except ImportError:
        print("Sin matplotlib no hay gráficos, pero los CSV están completos.")
    else:
        from graficos import graficar
        graficar(por_cantidad, por_dimension, CARPETA)
        print("Gráficos en la carpeta resultados")
