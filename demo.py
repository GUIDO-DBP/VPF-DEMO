"""Demo web del VPF.   Uso:  python demo.py

Abre el navegador en una página local. Python hace todo el trabajo: cada paso que
se ve sale de la traza de vpf.py. El JavaScript solo dibuja lo que recibe.
"""

import json
import random
import sys
import webbrowser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from dibujos import COLOR, DEFINICIONES, FONDO, TINTA, ZONAS
from fuente import lineas_sin_traza
from toy import CAPACIDAD, FARMACIAS, Q1, Q2, R, Punto, cuadras, nombres
from vpf import VPF, Hoja, fuerza_bruta

CARPETA = Path(__file__).resolve().parent / "demo"
PUERTO = 8000
TIPOS = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}


# --- Datos y bosques ----------------------------------------------------------

@lru_cache
def puntos_de(datos):
    """El toy example, o puntos al azar con semilla fija.

    Las coordenadas van de cuarto en cuarto porque 0.25 es exacto en binario:
    así las cuentas en pantalla no tienen errores de redondeo.
    """
    if datos == "toy":
        return FARMACIAS
    azar = random.Random(int(datos))
    return [Punto(str(i), azar.randrange(0, 43) / 4, azar.randrange(0, 35) / 4)
            for i in range(1, int(datos) + 1)]


@lru_cache(maxsize=64)
def preparar(datos, rho, con_r):
    """Construye el bosque y, si se pidió, inserta R. Devuelve también las trazas."""
    traza_construir, traza_insertar = [], []
    bosque = VPF(puntos_de(datos), cuadras, rho, CAPACIDAD, traza=traza_construir)
    if con_r:
        bosque.insertar(R, traza_insertar)
    return bosque, traza_construir, traza_insertar


def arbol_json(nodo):
    if isinstance(nodo, Hoja):
        return {"hoja": [p.nombre for p in nodo.puntos]}
    return {"pivote": nodo.pivote.nombre, "m": nodo.m,
            "interior": arbol_json(nodo.interior), "exterior": arbol_json(nodo.exterior)}


# --- De la traza a los pasos que se muestran -------------------------------------

def signos(texto):
    return texto.replace("<=", "≤").replace(">=", "≥")


def lista(puntos):
    return ", ".join(p.nombre for p in puntos) or "ninguno"


def cuenta(a, b):
    return f"|{a.x:g} − {b.x:g}| + |{a.y:g} − {b.y:g}| = {cuadras(a, b):g}"


def paso_nodo_busqueda(paso, q, r):
    p, x, (a, b) = paso["pivote"], paso["x"], paso["intervalo"]
    acciones = {"interior": ("visitar", "podar"), "exterior": ("visitar", "podar"),
                "medio": ("ir al árbol siguiente", "no activa otro árbol")}
    lineas = [{"zona": z, "cuenta": signos(paso["motivo"][z]).rsplit(":", 1)[0],
               "si": paso[z], "accion": acciones[z][0 if paso[z] else 1]} for z in ZONAS]
    resultado = f" Como {x:g} ≤ {r:g}, {p.nombre} es resultado." if paso["es_resultado"] else ""
    return {"titulo": f"Árbol {paso['arbol']}: pivote {p.nombre}",
            "texto": f"x = d(q, {p.nombre}) = {cuenta(q, p)}. "
                     f"Intervalo [{a:g}, {b:g}].{resultado}",
            "pivote": p.nombre, "limites": paso["limites"], "lineas": lineas,
            "decision": {z: paso[z] for z in ZONAS}, "medidos": [p.nombre],
            "distancias": 1, "codigo": "visitar"}


def paso_hoja_busqueda(paso, r):
    partes = [f"{o.nombre} = {d:g}{' ✓' if d <= r else ''}" for o, d in paso["medidos"]]
    return {"titulo": f"Árbol {paso['arbol']}: hoja",
            "texto": f"Se mide cada punto y se queda el que cumple d ≤ {r:g}. "
                     + (",  ".join(partes) or "La hoja está vacía."),
            "hoja": [o.nombre for o, _ in paso["medidos"]],
            "medidos": [o.nombre for o, _ in paso["medidos"]],
            "distancias": len(paso["medidos"]), "codigo": "hoja"}


def pasos_busqueda(traza, q, r):
    return [{"arbol": p["arbol"], **(paso_nodo_busqueda(p, q, r) if p["tipo"] == "nodo"
                                    else paso_hoja_busqueda(p, r))} for p in traza]


def paso_nodo_construccion(paso, rho):
    p, m = paso["pivote"], paso["m"]
    li, le = m - rho, m + rho
    reglas = {"interior": f"d ≤ {li:g}", "medio": f"{li:g} < d ≤ {le:g}", "exterior": f"d > {le:g}"}
    destino = {"interior": "hijo", "medio": "árbol siguiente", "exterior": "hijo"}
    ordenadas = sorted(d for _, d in paso["distancias"])
    muestra = ", ".join(f"{d:g}" for d in ordenadas) if len(ordenadas) <= 16 \
        else f"{len(ordenadas)} valores, de {ordenadas[0]:g} a {ordenadas[-1]:g}"
    return {"titulo": f"pivote {p.nombre}",
            "texto": f"Distancias a {p.nombre}: {muestra}. Mediana m = {m:g}.",
            "pivote": p.nombre, "limites": (li, le),
            "lineas": [{"zona": z, "cuenta": reglas[z], "si": bool(paso[z]),
                        "accion": f"{len(paso[z])} puntos, {destino[z]}" if len(paso[z]) > 7
                        else f"{lista(paso[z])} ({destino[z]})"} for z in ZONAS],
            "activos": [p.nombre] + [o.nombre for o, _ in paso["distancias"]],
            "distancias": len(ordenadas), "codigo": "construir"}


def pasos_construccion(traza, rho):
    pasos, arbol = [], 0
    for paso in traza:
        if paso["tipo"] == "arbol":
            arbol += 1
            continue
        if paso["tipo"] == "nodo":
            nuevo = paso_nodo_construccion(paso, rho)
        else:
            grupo = [o.nombre for o in paso["puntos"]]
            nuevo = {"titulo": "hoja", "hoja": grupo, "activos": grupo, "distancias": 0,
                     "texto": f"{len(grupo)} puntos ({lista(paso['puntos'])}): caben en una "
                              f"hoja, porque la capacidad es {CAPACIDAD}.",
                     "codigo": "construir_hoja"}
        nuevo["titulo"] = f"Árbol {arbol}: {nuevo['titulo']}"
        pasos.append({"arbol": arbol, **nuevo})
    return pasos


def pasos_insercion(traza, rho):
    pasos = []
    for paso in traza:
        base = {"arbol": paso["arbol"], "distancias": 0, "codigo": "insertar"}
        if paso["tipo"] == "nodo":
            p, zona, li, le = paso["pivote"], paso["zona"], paso["m"] - rho, paso["m"] + rho
            reglas = {"interior": f"{paso['d']:g} ≤ {li:g}", "exterior": f"{paso['d']:g} > {le:g}",
                      "medio": f"{li:g} < {paso['d']:g} ≤ {le:g}"}
            accion = "pasa al árbol siguiente" if zona == "medio" else "baja por este lado"
            base.update(titulo=f"Árbol {paso['arbol']}: pivote {p.nombre}", pivote=p.nombre,
                        texto=f"d(R, {p.nombre}) = {cuenta(R, p)}. Cae en la zona {zona}.",
                        limites=(li, le), distancias=1, medidos=[p.nombre],
                        lineas=[{"zona": z, "cuenta": reglas[z], "si": z == zona,
                                 "accion": accion if z == zona else "no corresponde"} for z in ZONAS],
                        decision={z: z == zona for z in ZONAS})
        elif paso["tipo"] == "hoja":
            llena = len(paso["puntos"]) > CAPACIDAD
            base.update(titulo=f"Árbol {paso['arbol']}: hoja",
                        hoja=[] if llena else [o.nombre for o in paso["puntos"]],
                        texto=f"R se agrega a la hoja: {lista(paso['puntos'])}. "
                        + ("Supera la capacidad, así que la hoja se divide."
                           if llena else f"Son {len(paso['puntos'])} de {CAPACIDAD} permitidos."))
        else:
            base.update(titulo=f"Árbol {paso['arbol']} nuevo", hoja=["R"],
                        texto="R cayó en el medio de todos los árboles: se crea uno nuevo.")
        pasos.append(base)
    return pasos


# --- Código real que acompaña a cada paso -------------------------------------------

def fragmento(funcion, desde, hasta, marcas):
    """Líneas de una función entre dos textos; 'marcas' son las que se resaltan.

    Sin comentarios ni líneas vacías, para que quepa sin desplazar la pantalla.
    """
    lineas = [(n, t) for n, t in lineas_sin_traza(funcion)
              if t.strip() and not t.strip().startswith("#")]
    inicio = next(i for i, (_, t) in enumerate(lineas) if desde in t)
    fin = next(i for i, (_, t) in enumerate(lineas) if i >= inicio and hasta in t)
    return [{"numero": n, "texto": t, "marcada": any(m in t for m in marcas)}
            for n, t in lineas[inicio:fin + 1]]


FRAGMENTOS = {
    "visitar": fragmento(VPF.visitar, "x = self.medir", "toca_medio = x",
                         ["x = self.medir", "ver_interior =", "ver_exterior =", "toca_medio ="]),
    "hoja": fragmento(VPF.revisar_hoja, "def revisar_hoja", "resultados.extend",
                      ["medidos =", "resultados.extend"]),
    "construir": fragmento(VPF.construir_arbol, "i = self.elegir_pivote", "exterior, excluidos",
                           ["distancias =", "m = mediana", "self.repartir", "excluidos.extend"]),
    "construir_hoja": fragmento(VPF.construir_arbol, "def construir_arbol", "return Hoja",
                                ["if len(puntos)", "return Hoja"]),
    "insertar": fragmento(VPF.insertar_en_arbol, "while isinstance", "return True",
                          ["d = self.medir", "lado = self.zona", "nodo.puntos.append"]),
}


# --- Respuesta a la página -------------------------------------------------------------

def responder(pedido):
    """Recibe los controles de la página y devuelve todo lo necesario para dibujar."""
    datos, rho, r = pedido["datos"], float(pedido["rho"]), float(pedido["r"])
    con_r = bool(pedido["con_r"])
    if datos not in ("toy", "50", "100", "200") or not (0 <= rho <= 20 and 0 <= r <= 20):
        raise ValueError("Controles fuera de rango")
    q = Punto("q", float(pedido["q"][0]), float(pedido["q"][1]))

    bosque, traza_construir, traza_insertar = preparar(datos, rho, con_r)
    puntos = puntos_de(datos) + ([R] if con_r else [])
    traza = []
    resultado = nombres(bosque.buscar(q, r, traza))
    correcto = nombres(fuerza_bruta(puntos, q, r, cuadras))
    pasos = {"busqueda": lambda: pasos_busqueda(traza, q, r),
             "construccion": lambda: pasos_construccion(traza_construir, rho),
             "insercion": lambda: pasos_insercion(traza_insertar, rho)}[pedido["modo"]]()
    return {"puntos": puntos, "arboles": [arbol_json(a) for a in bosque.arboles],
            "pasos": pasos, "resultado": resultado, "coincide": resultado == correcto,
            "distancias_vpf": sum(p["distancias"] for p in pasos_busqueda(traza, q, r)),
            "distancias_fuerza_bruta": len(puntos)}


def pagina():
    colores = "".join(f"--{z}: {COLOR[z]}; --{z}-tinta: {TINTA[z]}; --{z}-fondo: {FONDO[z]};"
                      for z in ZONAS)
    inicio = {"fragmentos": FRAGMENTOS, "q1": [Q1.x, Q1.y], "q2": [Q2.x, Q2.y]}
    texto = (CARPETA / "index.html").read_text(encoding="utf-8")
    return (texto.replace("/*COLORES*/", f":root {{ {colores} }}")
                 .replace("<!--TRAMAS-->", DEFINICIONES)
                 .replace("/*INICIO*/", json.dumps(inicio, ensure_ascii=False).replace("<", "\\u003c")))


class Servidor(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            return self.enviar(200, "text/html", pagina())
        if self.path in ("/estilo.css", "/demo.js"):
            archivo = CARPETA / self.path[1:]
            return self.enviar(200, TIPOS[archivo.suffix], archivo.read_text(encoding="utf-8"))
        self.enviar(404, "text/plain", "No existe")

    def do_POST(self):
        try:
            largo = int(self.headers.get("Content-Length", 0))
            respuesta = responder(json.loads(self.rfile.read(largo)))
        except (KeyError, ValueError, TypeError, IndexError) as error:
            return self.enviar(400, "text/plain", str(error))
        self.enviar(200, "application/json", json.dumps(respuesta, ensure_ascii=False))

    def enviar(self, estado, tipo, texto):
        cuerpo = texto.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *_):
        pass  # sin mensajes en la consola durante la exposición


class ServidorLocal(ThreadingHTTPServer):
    daemon_threads = True
    # En Windows, reutilizar la dirección permitiría dos demos en el mismo puerto.
    allow_reuse_address = False


def abrir_servidor():
    for puerto in range(PUERTO, PUERTO + 20):
        try:
            return ServidorLocal(("127.0.0.1", puerto), Servidor)
        except OSError:
            continue  # puerto ocupado: se prueba el siguiente
    raise SystemExit("No hay un puerto libre entre 8000 y 8019")


if __name__ == "__main__":
    servidor = abrir_servidor()
    direccion = f"http://127.0.0.1:{servidor.server_port}/"
    print(f"Demo en {direccion}   (Ctrl + C para cerrar)", flush=True)
    if "--sin-navegador" not in sys.argv:
        webbrowser.open(direccion)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("Demo cerrada")
