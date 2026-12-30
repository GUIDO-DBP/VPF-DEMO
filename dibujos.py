"""Dibujos SVG de las diapositivas. Solo dibuja: los valores vienen de vpf.py."""

from toy import FARMACIAS
from vpf import Hoja

ZONAS = ("interior", "medio", "exterior")
# Color para el relleno, color oscuro para el texto. La trama permite distinguir
# las zonas también en una impresión en blanco y negro.
COLOR = {"interior": "#257de0", "medio": "#f47230", "exterior": "#00b894"}
TINTA = {"interior": "#134f96", "medio": "#9a3c08", "exterior": "#00614e"}
FONDO = {"interior": "#dbe9fa", "medio": "#fde3d5", "exterior": "#d3f3ec"}
NEGRO, GRIS = "#191919", "#8a8a8a"

DEFINICIONES = f"""
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<pattern id="t-interior" width="11" height="11" patternUnits="userSpaceOnUse">
  <rect width="11" height="11" fill="{FONDO['interior']}"/>
  <path d="M-3 3 L3 -3 M0 11 L11 0 M8 14 L14 8" stroke="{COLOR['interior']}" stroke-width="1.5"/></pattern>
<pattern id="t-medio" width="10" height="10" patternUnits="userSpaceOnUse">
  <rect width="10" height="10" fill="{FONDO['medio']}"/>
  <circle cx="2.5" cy="2.5" r="1.7" fill="{COLOR['medio']}"/>
  <circle cx="7.5" cy="7.5" r="1.7" fill="{COLOR['medio']}"/></pattern>
<pattern id="t-exterior" width="14" height="14" patternUnits="userSpaceOnUse">
  <rect width="14" height="14" fill="{FONDO['exterior']}"/>
  <path d="M0 7 H14" stroke="{COLOR['exterior']}" stroke-width="1.5"/></pattern>
</defs></svg>"""


def texto(x, y, contenido, tam=20, color=NEGRO, ancla="middle", peso=400, halo=False):
    borde = ' stroke="#fff" stroke-width="6" paint-order="stroke" stroke-linejoin="round"' if halo else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{color}" '
            f'text-anchor="{ancla}" font-weight="{peso}"{borde}>{contenido}</text>')


def linea(x1, y1, x2, y2, color=NEGRO, grosor=2, extra=""):
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{color}" stroke-width="{grosor}" {extra}/>')


def caja(x, y, ancho, alto, relleno="#fff", borde=NEGRO, grosor=2, extra=""):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{ancho:.1f}" height="{alto:.1f}" rx="4" '
            f'fill="{relleno}" stroke="{borde}" stroke-width="{grosor}" {extra}/>')


def svg(ancho, alto, partes, clase=""):
    return (f'<svg class="{clase}" viewBox="0 0 {ancho} {alto}" width="{ancho}" '
            f'height="{alto}" role="img">{"".join(partes)}</svg>')


def muestra(zona):
    """Cuadrito con la trama de la zona, para tablas y leyendas."""
    return (f'<svg class="muestra" width="30" height="22"><rect x="1" y="1" width="28" height="20" '
            f'rx="3" fill="url(#t-{zona})" stroke="{TINTA[zona]}" stroke-width="2"/></svg>')


# --- Mapa ---------------------------------------------------------------------

class Mapa:
    """Mapa de cuadras. El eje y crece hacia arriba, como en un plano."""

    X0, X1, Y0, Y1 = -0.6, 11.0, -0.6, 8.7
    contador = 0

    def __init__(self, ancho):
        self.margen = 28
        self.u = (ancho - self.margen) / (self.X1 - self.X0)
        self.ancho = ancho
        self.alto = (self.Y1 - self.Y0) * self.u + self.margen
        Mapa.contador += 1
        self.recorte = f"recorte{Mapa.contador}"
        self.partes = []

    def px(self, x):
        return self.margen + (x - self.X0) * self.u

    def py(self, y):
        return (self.Y1 - y) * self.u

    def marco(self):
        ancho, alto = self.ancho - self.margen, self.alto - self.margen
        return f'x="{self.margen}" y="0" width="{ancho:.1f}" height="{alto:.1f}"'

    def rombo(self, c, radio, atributos):
        """Con distancia en cuadras, un "círculo" se ve como un rombo."""
        esquinas = [(c.x - radio, c.y), (c.x, c.y + radio),
                    (c.x + radio, c.y), (c.x, c.y - radio)]
        trazo = " ".join(f"{self.px(x):.1f},{self.py(y):.1f}" for x, y in esquinas)
        self.partes.append(f'<polygon points="{trazo}" {atributos} '
                           f'clip-path="url(#{self.recorte})"/>')
        return self

    def zonas(self, pivote, limites, etiquetas):
        li, le = limites
        self.partes.append(f'<rect {self.marco()} fill="url(#t-exterior)"/>')
        self.rombo(pivote, le, f'fill="url(#t-medio)" stroke="{NEGRO}" stroke-width="2"')
        self.rombo(pivote, li, f'fill="url(#t-interior)" stroke="{NEGRO}" stroke-width="2"')
        self.etiquetas = etiquetas
        return self

    def cuadricula(self):
        for x in range(0, 11):
            self.partes.append(linea(self.px(x), 0, self.px(x), self.alto - self.margen, "#0002", 1))
            self.partes.append(texto(self.px(x), self.alto - 7, x, 16, "#444"))
        for y in range(0, 9):
            self.partes.append(linea(self.margen, self.py(y), self.ancho, self.py(y), "#0002", 1))
            self.partes.append(texto(14, self.py(y) + 6, y, 16, "#444"))
        return self

    def consulta(self, q, r):
        self.rombo(q, r, f'fill="#fff" fill-opacity="0.55" stroke="{NEGRO}" '
                         'stroke-width="3" stroke-dasharray="8 5"')
        return self

    def puntos(self, puntos, pivote=None, resultados=(), apagados=()):
        radio = self.u * 0.37
        for p in puntos:
            x, y = self.px(p.x), self.py(p.y)
            relleno, tinta, borde, grosor = "#fff", NEGRO, NEGRO, 2
            if p == pivote:
                relleno, tinta = NEGRO, "#fff"
            if p in apagados:
                tinta, borde, grosor = "#999", "#bbb", 1.5
            if p in resultados:  # doble anillo: se nota sin color
                self.partes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radio + 5:.1f}" '
                                   f'fill="#fff" stroke="{NEGRO}" stroke-width="3"/>')
            self.partes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radio:.1f}" '
                               f'fill="{relleno}" stroke="{borde}" stroke-width="{grosor}"/>')
            self.partes.append(texto(x, y + radio * 0.42, p.nombre, round(radio * 1.2), tinta, peso=700))
        return self

    def especial(self, p):
        """La consulta o el punto por insertar: cuadrado negro."""
        x, y, lado = self.px(p.x), self.py(p.y), self.u * 0.78
        self.partes.append(caja(x - lado / 2, y - lado / 2, lado, lado, NEGRO, "#fff", 2))
        self.partes.append(texto(x, y + lado * 0.2, p.nombre, round(lado * 0.55), "#fff", peso=700))
        return self

    def dibujar(self):
        for zona, (x, y) in getattr(self, "etiquetas", {}).items():
            self.partes.append(texto(self.px(x), self.py(y), zona.capitalize(), 21,
                                     TINTA[zona], peso=700, halo=True))
        recorte = f'<clipPath id="{self.recorte}"><rect {self.marco()}/></clipPath>'
        borde = f'<rect {self.marco()} fill="none" stroke="{NEGRO}" stroke-width="1.5"/>'
        return svg(round(self.ancho), round(self.alto), [recorte, *self.partes, borde])


# --- Distancias ordenadas -------------------------------------------------------

def tira(paso, limites, ancho):
    """Distancias al pivote, de menor a mayor, con la mediana marcada."""
    zona_de = {o: z for z in ZONAS for o in paso[z]}
    orden = sorted(paso["distancias"], key=lambda par: par[1])
    centro = (len(orden) - 1) // 2
    w = min(ancho / len(orden), 74)
    partes = []
    for i, (o, d) in enumerate(orden):
        x, zona = i * w, zona_de[o]
        partes.append(caja(x + 2, 34, w - 4, 76, f"url(#t-{zona})", TINTA[zona],
                           5 if i == centro else 1.5))
        partes.append(texto(x + w / 2, 62, o.nombre, 20, peso=700, halo=True))
        partes.append(texto(x + w / 2, 97, d, 24, peso=700, halo=True))
    partes.append(texto((centro + 0.5) * w, 22, f"mediana m = {paso['m']}", 21, peso=700))
    inicio = 0
    for zona in ZONAS:
        cuantos = len(paso[zona])
        medio = (inicio + cuantos / 2) * w
        partes.append(linea(inicio * w + 5, 121, (inicio + cuantos) * w - 5, 121, TINTA[zona], 4))
        partes.append(texto(medio, 146, zona.capitalize(), 20, TINTA[zona], peso=700))
        inicio += cuantos
    return svg(round(w * len(orden)), 154, partes)


# --- Eje de distancias al pivote --------------------------------------------------

def eje(ancho, paso, maximo, tam=20):
    """Las tres zonas sobre una recta y, encima, el intervalo [x-r, x+r]."""
    li, le = paso["limites"]
    f = ancho / maximo
    y, alto = 62, 46
    partes = []
    for zona, a, b in (("interior", 0, li), ("medio", li, le), ("exterior", le, maximo)):
        partes.append(f'<rect x="{a * f:.1f}" y="{y}" width="{(b - a) * f:.1f}" height="{alto}" '
                      f'fill="url(#t-{zona})" stroke="{NEGRO}" stroke-width="1.5"/>')
        partes.append(texto((a + b) / 2 * f, y + 30, zona.capitalize(), tam,
                            TINTA[zona], peso=700, halo=True))
    for valor in (li, le):
        partes.append(texto(valor * f, y + alto + 23, f"{valor:g}", tam + 1, peso=700))
    a, b = (v * f for v in paso["intervalo"])
    partes += [linea(a, 40, b, 40, NEGRO, 5), linea(a, 28, a, y + alto, NEGRO, 3),
               linea(b, 28, b, y + alto, NEGRO, 3),
               f'<circle cx="{paso["x"] * f:.1f}" cy="40" r="7" fill="{NEGRO}"/>',
               texto(a, 20, f"{paso['intervalo'][0]:g}", tam + 1, peso=700),
               texto(paso["x"] * f, 20, f"x = {paso['x']:g}", tam + 1, peso=700),
               texto(b, 20, f"{paso['intervalo'][1]:g}", tam + 1, peso=700)]
    return svg(ancho, y + alto + 30, partes)


# --- Bosque -------------------------------------------------------------------------

def estado_de(traza, bosque):
    """Qué partes visitó una búsqueda: {(árbol, parte): True o False}."""
    estado = {}
    for numero in range(1, len(bosque.arboles) + 1):
        pasos = [p for p in traza if p["arbol"] == numero]
        estado[numero, "raiz"] = bool(pasos)
        for lado in ("interior", "exterior"):
            estado[numero, lado] = bool(pasos) and pasos[0].get(lado, False)
    return estado


def dibujar_hoja(cx, y, puntos, zona, visitada, nuevos, resultados):
    paso_letra = 32
    ancho = max(len(puntos) * paso_letra + 16, 60)
    x = cx - ancho / 2
    relleno = f"url(#t-{zona})" if zona else "#fff"
    borde = TINTA[zona] if zona else NEGRO
    if not visitada:
        relleno, borde = "#fff", "#aaa"
    partes = [caja(x, y, ancho, 48, relleno, borde, 2.5,
                   "" if visitada else 'stroke-dasharray="6 5"')]
    for i, p in enumerate(puntos):
        px = x + 8 + paso_letra * (i + 0.5)
        color = NEGRO if visitada else "#999"
        if p in resultados or p in nuevos:
            partes.append(f'<circle cx="{px}" cy="{y + 24}" r="16" fill="{NEGRO}"/>')
            color = "#fff"
        partes.append(texto(px, y + 32, p.nombre, 22, color, peso=700, halo=color == NEGRO))
    return partes


def dibujar_bosque(bosque, estado=None, nuevos=(), resultados=(), clase=""):
    """Dibuja el bosque del toy example (árboles de un nivel o una sola hoja)."""
    estado = estado or {}
    partes, x = [], 0
    anchos = [330, 250, 100]
    for numero, arbol in enumerate(bosque.arboles, start=1):
        ancho = anchos[numero - 1]
        cx = x + ancho / 2
        vivo = estado.get((numero, "raiz"), True)
        tinta = NEGRO if vivo else "#999"
        partes.append(texto(cx, 20, f"Árbol {numero}", 21, tinta, peso=700))
        if not vivo:
            partes.append(texto(cx, 194, "podado", 20, "#555", peso=700))
        if isinstance(arbol, Hoja):
            partes += dibujar_hoja(cx, 38, arbol.puntos, None, vivo, nuevos, resultados)
        else:
            li, le = arbol.m - bosque.rho, arbol.m + bosque.rho
            hijos = (("interior", arbol.interior, x + ancho * 0.25, f"d ≤ {li}", -1),
                     ("exterior", arbol.exterior, x + ancho * 0.75, f"d > {le}", 1))
            for lado, hoja, hx, regla, signo in hijos:
                visto = estado.get((numero, lado), True)
                color = NEGRO if visto else "#999"
                partes.append(linea(cx + signo * 20, 84, hx, 124, color, 2.5,
                                    "" if visto else 'stroke-dasharray="6 5"'))
                partes.append(texto(hx + signo * 14, 104, regla, 19, color,
                                    "end" if signo < 0 else "start"))
                partes += dibujar_hoja(hx, 124, hoja.puntos, lado, visto, nuevos, resultados)
                if vivo and not visto:
                    partes.append(texto(hx, 194, "podado", 20, "#555", peso=700))
            relleno = NEGRO if vivo else "#fff"
            partes.append(caja(cx - 62, 38, 124, 46, relleno, tinta))
            partes.append(texto(cx, 69, f"{arbol.pivote.nombre} · m = {arbol.m}", 21,
                                "#fff" if vivo else "#999", peso=700))
        if numero < len(bosque.arboles):
            siguiente = estado.get((numero + 1, "raiz"), True)
            color = TINTA["medio"] if siguiente else "#aaa"
            fin = x + ancho + 30 + (0 if numero == 2 else anchos[numero] / 2 - 62)
            partes.append(linea(cx + 66, 61, fin - 12, 61, color, 3.5,
                                "" if siguiente else 'stroke-dasharray="6 5"'))
            partes.append(f'<path d="M{fin - 14} 53 L{fin - 1} 61 L{fin - 14} 69 Z" fill="{color}"/>')
            partes.append(texto((cx + 66 + fin) / 2 - 4, 52, "medio", 20, color, peso=700))
        x += ancho + 30
    return svg(round(x - 28), 202, partes, clase)


# --- Láminas de teoría -----------------------------------------------------------------

def frontera(con_medio):
    """Recta de distancias al pivote: VPT (dos zonas) o VPF (tres zonas)."""
    partes = []
    zonas = (("interior", 0, 190), ("medio", 190, 350), ("exterior", 350, 540)) if con_medio \
        else (("interior", 0, 270), ("exterior", 270, 540))
    for zona, a, b in zonas:
        partes.append(f'<rect x="{a + 1}" y="70" width="{b - a}" height="74" '
                      f'fill="url(#t-{zona})" stroke="{NEGRO}" stroke-width="1.5"/>')
        partes.append(texto((a + b) / 2, 115, zona.capitalize(), 23, TINTA[zona], peso=700, halo=True))
    marcas = ((190, "m − ρ"), (270, "m"), (350, "m + ρ")) if con_medio else ((270, "m"),)
    for x, nombre in marcas:
        partes.append(linea(x, 144, x, 154))
        partes.append(texto(x, 178, nombre, 23, peso=700))
    a, b = (215, 345) if con_medio else (205, 335)
    partes += [linea(a, 48, b, 48, NEGRO, 5), linea(a, 36, a, 144, NEGRO, 3),
               linea(b, 36, b, 144, NEGRO, 3),
               texto((a + b) / 2, 26, "intervalo de la consulta", 20)]
    return svg(542, 186, partes)


def triangulo(x, d_op, r):
    """Pivote, consulta y punto: los tres lados de la desigualdad triangular."""
    p, q, o = (100, 280), (450, 200), (190, 80)
    partes = [linea(*p, *q, NEGRO, 3), linea(*p, *o, NEGRO, 3),
              linea(*o, *q, NEGRO, 3, 'stroke-dasharray="9 6"')]
    for (cx, cy), nombre in ((p, "A"), (q, "Q1"), (o, "B")):
        partes.append(f'<circle cx="{cx}" cy="{cy}" r="27" fill="{NEGRO if nombre == "A" else "#fff"}" '
                      f'stroke="{NEGRO}" stroke-width="3"/>')
        partes.append(texto(cx, cy + 8, nombre, 24, "#fff" if nombre == "A" else NEGRO, peso=700))
    partes += [texto(300, 288, f"x = d(Q1, A) = {x}", 23, peso=700, halo=True),
               texto(0, 178, f"d(B, A) = {d_op}", 23, ancla="start", peso=700, halo=True),
               texto(325, 108, "d(Q1, B) = ?", 23, ancla="start", peso=700, halo=True),
               texto(100, 336, "pivote", 20), texto(450, 256, "consulta", 20),
               texto(190, 40, "punto que no se mide", 20)]
    return svg(500, 345, partes)
