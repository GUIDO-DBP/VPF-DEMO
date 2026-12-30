"""VPF: Excluded Middle Vantage Point Forest, desde cero (solo Python estándar).

Idea: en un VPT, los puntos cercanos a la frontera (d(o,p) parecida a m) obligan
a visitar los dos lados del nodo. El VPF saca esos puntos "del medio" y con ellos
construye otro árbol. El resultado es una lista de árboles: un bosque.

Parámetros:
    rho        margen a cada lado de la mediana; se fija al construir
    r          radio de la consulta; se elige en cada búsqueda
    capacidad  máximo de puntos en una hoja
"""

import random


class Hoja:
    """Guarda pocos puntos; al buscar se miden todos."""

    def __init__(self, puntos):
        self.puntos = puntos


class Nodo:
    """Nodo interno: un pivote, la mediana m y dos hijos."""

    def __init__(self, pivote, m, interior, exterior):
        self.pivote = pivote
        self.m = m
        self.interior = interior  # puntos con d(o, pivote) <= m - rho
        self.exterior = exterior  # puntos con d(o, pivote) >  m + rho


# --- Elección del pivote: recibe la lista y devuelve una posición -----------

def primer_elemento(puntos):
    """Pivote del toy example: siempre el primero, reproducible a mano."""
    return 0


def al_azar(semilla):
    """Pivote de los experimentos: al azar, pero repetible por la semilla."""
    generador = random.Random(semilla)
    return lambda puntos: generador.randrange(len(puntos))


def mediana(valores):
    """Valor central. Si la cantidad es par, el menor de los dos centrales."""
    ordenados = sorted(valores)
    return ordenados[(len(ordenados) - 1) // 2]


def fuerza_bruta(puntos, q, r, distancia):
    """Mide todos los puntos. Es lenta, pero segura: sirve para comprobar."""
    return [o for o in puntos if distancia(q, o) <= r]


class VPF:
    """Bosque de árboles con el medio excluido."""

    def __init__(self, puntos, distancia, rho, capacidad=4,
                 elegir_pivote=primer_elemento, traza=None):
        if rho < 0 or capacidad < 1:
            raise ValueError("Se necesita rho >= 0 y capacidad >= 1")
        self.distancia = distancia
        self.rho = rho
        self.capacidad = capacidad
        self.elegir_pivote = elegir_pivote
        # Cada fase lleva su propia cuenta para no mezclar costos.
        self.conteo = {"construccion": 0, "busqueda": 0, "insercion": 0}
        self.arboles = []
        self.construir_bosque(puntos, traza)

    def medir(self, a, b, fase):
        """Único lugar donde se llama a la distancia: aquí se cuenta."""
        self.conteo[fase] += 1
        return self.distancia(a, b)

    # --- Construcción -------------------------------------------------------

    def construir_bosque(self, puntos, traza=None):
        pendientes = list(puntos)
        while pendientes:
            excluidos = []  # una sola lista para todos los nodos del árbol
            if traza is not None:
                traza.append({"tipo": "arbol", "puntos": list(pendientes)})
            self.arboles.append(self.construir_arbol(pendientes, excluidos, traza))
            # El pivote nunca se excluye, así que cada vuelta tiene menos puntos.
            pendientes = excluidos

    def construir_arbol(self, puntos, excluidos, traza=None, fase="construccion"):
        if len(puntos) <= self.capacidad:
            if traza is not None:
                traza.append({"tipo": "hoja", "puntos": list(puntos)})
            return Hoja(list(puntos))

        i = self.elegir_pivote(puntos)
        pivote = puntos[i]
        resto = puntos[:i] + puntos[i + 1:]
        distancias = [self.medir(o, pivote, fase) for o in resto]
        m = mediana(distancias)

        interior, medio, exterior = self.repartir(resto, distancias, m)
        excluidos.extend(medio)
        if traza is not None:
            traza.append({"tipo": "nodo", "pivote": pivote, "m": m,
                          "distancias": list(zip(resto, distancias)),
                          "interior": interior, "medio": medio,
                          "exterior": exterior})
        return Nodo(pivote, m,
                    self.construir_arbol(interior, excluidos, traza, fase),
                    self.construir_arbol(exterior, excluidos, traza, fase))

    def zona(self, d, m):
        """Zona de un punto que está a distancia d del pivote."""
        if d <= m - self.rho:
            return "interior"
        if d > m + self.rho:
            return "exterior"
        return "medio"

    def repartir(self, puntos, distancias, m):
        grupos = {"interior": [], "medio": [], "exterior": []}
        for o, d in zip(puntos, distancias):
            grupos[self.zona(d, m)].append(o)
        return grupos["interior"], grupos["medio"], grupos["exterior"]

    # --- Búsqueda por rango -------------------------------------------------

    def buscar(self, q, r, traza=None):
        """Devuelve los puntos o con d(q, o) <= r.

        Si se pasa una lista en 'traza', se anota ahí cada paso.
        """
        if r < 0:
            raise ValueError("El radio no puede ser negativo")
        self.conteo["busqueda"] = 0
        resultados = []
        for numero, arbol in enumerate(self.arboles, start=1):
            toca_medio = self.visitar(arbol, q, r, resultados, traza, numero)
            if not toca_medio:
                break  # ningún excluido puede ser resultado: se termina
        return resultados

    def visitar(self, nodo, q, r, resultados, traza, numero):
        """Recorre un subárbol. Devuelve True si hay que ir al árbol siguiente."""
        if isinstance(nodo, Hoja):
            self.revisar_hoja(nodo, q, r, resultados, traza, numero)
            return False  # una hoja no excluye puntos

        x = self.medir(q, nodo.pivote, "busqueda")
        if x <= r:
            resultados.append(nodo.pivote)

        # Desigualdad triangular: si d(q,o) <= r, entonces x-r <= d(o,p) <= x+r.
        # Una zona que no toca el intervalo [x-r, x+r] no puede tener resultados.
        limite_interior = nodo.m - self.rho
        limite_exterior = nodo.m + self.rho
        ver_interior = x - r <= limite_interior
        ver_exterior = x + r > limite_exterior
        toca_medio = x + r > limite_interior and x - r <= limite_exterior

        if traza is not None:
            traza.append({"tipo": "nodo", "arbol": numero, "pivote": nodo.pivote,
                          "m": nodo.m, "x": x, "intervalo": (x - r, x + r),
                          "limites": (limite_interior, limite_exterior),
                          "es_resultado": x <= r, "interior": ver_interior,
                          "medio": toca_medio, "exterior": ver_exterior,
                          "motivo": explicar(x, r, limite_interior, limite_exterior)})

        # Primero se visita y después se hace "or": así nunca se salta la visita.
        if ver_interior:
            toca_medio = self.visitar(nodo.interior, q, r, resultados,
                                      traza, numero) or toca_medio
        if ver_exterior:
            toca_medio = self.visitar(nodo.exterior, q, r, resultados,
                                      traza, numero) or toca_medio
        return toca_medio

    def revisar_hoja(self, hoja, q, r, resultados, traza, numero):
        medidos = [(o, self.medir(q, o, "busqueda")) for o in hoja.puntos]
        resultados.extend(o for o, d in medidos if d <= r)
        if traza is not None:
            traza.append({"tipo": "hoja", "arbol": numero, "medidos": medidos})

    # --- Inserción ----------------------------------------------------------

    def insertar(self, punto, traza=None):
        self.conteo["insercion"] = 0
        self.insertar_desde(punto, 0, traza)

    def insertar_desde(self, punto, i, traza=None):
        """Busca lugar para el punto desde el árbol i."""
        while i < len(self.arboles):
            if self.insertar_en_arbol(punto, i, traza):
                return
            i += 1  # cayó en el medio: árbol siguiente
        self.arboles.append(Hoja([punto]))
        if traza is not None:
            traza.append({"tipo": "arbol_nuevo", "arbol": i + 1})

    def insertar_en_arbol(self, punto, i, traza):
        """Baja a una hoja. False si el punto cae en un medio."""
        padre, lado, nodo = None, None, self.arboles[i]
        while isinstance(nodo, Nodo):
            d = self.medir(punto, nodo.pivote, "insercion")
            lado = self.zona(d, nodo.m)  # m no cambia
            if traza is not None:
                traza.append({"tipo": "nodo", "arbol": i + 1, "m": nodo.m,
                              "pivote": nodo.pivote, "d": d, "zona": lado})
            if lado == "medio":
                return False
            padre, nodo = nodo, getattr(nodo, lado)

        nodo.puntos.append(punto)
        if traza is not None:
            traza.append({"tipo": "hoja", "arbol": i + 1,
                          "puntos": list(nodo.puntos)})
        if len(nodo.puntos) > self.capacidad:
            self.dividir_hoja(nodo, padre, lado, i)
        return True

    def dividir_hoja(self, hoja, padre, lado, i):
        """Cambia una hoja llena por un subárbol."""
        excluidos = []
        nuevo = self.construir_arbol(hoja.puntos, excluidos,
                                     fase="insercion")
        if padre is None:
            self.arboles[i] = nuevo  # la hoja era la raíz
        else:
            setattr(padre, lado, nuevo)
        # Los excluidos quedan fuera del árbol i.
        for o in excluidos:
            self.insertar_desde(o, i + 1)


def explicar(x, r, limite_interior, limite_exterior):
    """Texto con la cuenta que decide cada zona (para la demo y las láminas)."""
    a, b = x - r, x + r
    li, le = limite_interior, limite_exterior
    if b <= li:
        medio = f"{b:g} > {li:g}: no"
    elif a > le:
        medio = f"{a:g} <= {le:g}: no"
    else:
        medio = f"{b:g} > {li:g} y {a:g} <= {le:g}: sí"
    return {"interior": f"{a:g} <= {li:g}: {'sí' if a <= li else 'no'}",
            "medio": medio,
            "exterior": f"{b:g} > {le:g}: {'sí' if b > le else 'no'}"}
