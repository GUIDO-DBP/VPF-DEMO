"""Genera presentacion.html y presentacion.pdf.   Uso:  python generar_presentacion.py

Las cuentas, zonas y podas de las láminas se leen de la traza de vpf.py.
"""

import base64
import copy
import csv
import html
import re
import statistics
import subprocess
from functools import partial
from pathlib import Path

from dibujos import (DEFINICIONES, TINTA, ZONAS, Mapa, dibujar_bosque, eje,
                     estado_de, frontera, muestra, tira, triangulo)
from fuente import lineas_sin_traza
from toy import (CAPACIDAD, FARMACIAS, Q1, Q2, R, RADIO, RHO, bosque_toy,
                 cuadras, nombres)
from vpf import VPF

CARPETA = Path(__file__).resolve().parent
POR_NOMBRE = {p.nombre: p for p in FARMACIAS}
TOTAL = len(FARMACIAS)
REPOSITORIO = "https://github.com/GUIDO-DBP/VPF-DEMO"

ESTILO = """
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; margin: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { background: #fff; }
body { font-family: "Segoe UI", Calibri, Arial, sans-serif; color: #191919; font-size: 24px; line-height: 1.35; }
.lamina { width: 1280px; height: 720px; padding: 38px 56px 48px; position: relative; overflow: hidden;
          background: #fff; break-after: page; break-inside: avoid; }
.lamina:last-of-type { break-after: auto; }
h1 { font-size: 38px; line-height: 1.15; font-weight: 700; letter-spacing: -.01em; margin-bottom: 20px; text-wrap: balance; }
h2 { font-size: 25px; font-weight: 700; margin-bottom: 6px; }
.pie { position: absolute; left: 56px; right: 56px; bottom: 14px; display: flex; justify-content: space-between;
       font-size: 17px; color: #555; }
.fila { display: flex; gap: 40px; align-items: flex-start; }
.col { flex: 1; min-width: 0; }
.fijo { flex: none; }
svg { display: block; font-family: inherit; max-width: none; }
.muestra { display: inline-block; vertical-align: -4px; margin-right: 9px; }
p + p, .sep { margin-top: 14px; }
.cuenta { font-family: Consolas, "Courier New", monospace; font-variant-numeric: tabular-nums; }
table { border-collapse: collapse; width: 100%; }
th { text-align: left; font-size: 20px; color: #444; font-weight: 600; }
th, td { padding: 8px 12px 8px 0; border-bottom: 1.5px solid #bbb; vertical-align: top; }
tr:last-child td { border-bottom: 0; }
.apretada th, .apretada td { padding-top: 5px; padding-bottom: 5px; font-size: 22px; }
.ajustada { width: 100%; height: auto; }
.compacta th { font-size: 18px; } .compacta th, .compacta td { padding: 2px 10px 2px 0; } .compacta td { font-size: 21px; }
.cierre { border-top: 3px solid #191919; padding-top: 10px; margin-top: 14px; font-size: 26px; }
.nota { font-size: 20px; color: #444; }
ul { padding-left: 24px; } li + li { margin-top: 7px; }
pre { font-family: Consolas, "Courier New", monospace; font-size: 17px; line-height: 1.28; white-space: pre; }
pre .c { color: #555; font-style: italic; }
.captura { display: block; margin: 0 auto; border: 1.5px solid #888; }
.caratula h1 { font-size: 60px; margin: 0 0 10px; }
.enlace { position: absolute; left: 56px; right: 56px; bottom: 34px; padding: 13px 24px; border: 3px solid #191919;
          border-radius: 10px; display: flex; align-items: center; justify-content: space-between; font-size: 25px; }
.enlace a { font-size: 38px; font-weight: 700; color: #0b4fa8; }
.caratula .datos td { border: 0; padding: 4px 22px 4px 0; }
@media print { .lamina { transform: none !important; } }
@media screen {
  body { background: #d9d9d9; overflow: hidden; }
  .lamina { display: none; position: absolute; left: 50%; top: 50%; transform-origin: 0 0; }
  .lamina.activa { display: block; }
  .paso { visibility: hidden; } .paso.visto { visibility: visible; }
}
"""

# En pantalla las partes con clase "paso" aparecen una por una; al imprimir se ven todas.
GUION = """
const laminas = [...document.querySelectorAll('.lamina')];
let actual = Math.min(Math.max((parseInt(location.hash.slice(1)) || 1) - 1, 0), laminas.length - 1);
function escalar() {
  const f = Math.min(innerWidth / 1280, innerHeight / 720);
  laminas.forEach(l => l.style.transform = `scale(${f}) translate(-50%, -50%)`);
}
function mostrar(n, completa) {
  actual = Math.min(Math.max(n, 0), laminas.length - 1);
  laminas.forEach((l, i) => l.classList.toggle('activa', i === actual));
  laminas[actual].querySelectorAll('.paso').forEach(p => p.classList.toggle('visto', completa));
  history.replaceState(null, '', '#' + (actual + 1));
}
function avanzar() {
  const falta = laminas[actual].querySelector('.paso:not(.visto)');
  if (falta) falta.classList.add('visto');
  else if (actual < laminas.length - 1) mostrar(actual + 1, false);
}
function retroceder() {
  const vistos = laminas[actual].querySelectorAll('.paso.visto');
  if (vistos.length) vistos[vistos.length - 1].classList.remove('visto');
  else if (actual > 0) mostrar(actual - 1, true);
}
addEventListener('keydown', e => {
  if (['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter'].includes(e.key)) { e.preventDefault(); avanzar(); }
  if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(e.key)) { e.preventDefault(); retroceder(); }
  if (e.key === 'Home') mostrar(0, false);
  if (e.key === 'End') mostrar(laminas.length - 1, true);
  if (e.key === 'f') document.documentElement.requestFullscreen();
});
addEventListener('click', avanzar);
addEventListener('resize', escalar);
escalar(); mostrar(actual, false);
"""


# --- Piezas que se repiten ------------------------------------------------------

def signos(cuenta):
    """Escribe <= y >= como en los libros."""
    return html.escape(cuenta.replace("<=", "≤").replace(">=", "≥"), quote=False)


def cuenta_cuadras(a, b):
    """La distancia desarrollada, por ejemplo |5−0| + |4−0| = 9."""
    return f"|{a.x}−{b.x}| + |{a.y}−{b.y}| = {cuadras(a, b)}"


def lista(puntos):
    return ", ".join(p.nombre for p in puntos)


def nombre_zona(zona):
    return f'<b style="color:{TINTA[zona]}">{zona.capitalize()}</b>'


def tabla_decision(paso):
    """Las tres condiciones de un nodo con sus números."""
    acciones = {"interior": ("visitar", "podar"), "exterior": ("visitar", "podar"),
                "medio": ("ir al árbol siguiente", "no hace falta otro árbol")}
    filas = ""
    for zona in ZONAS:
        accion = acciones[zona][0 if paso[zona] else 1]
        cuenta = signos(paso["motivo"][zona]).rsplit(":", 1)[0]
        filas += (f"<tr><td>{muestra(zona)}{nombre_zona(zona)}</td>"
                  f'<td class="cuenta">{cuenta}</td>'
                  f'<td><b>{"Sí" if paso[zona] else "No"}</b>: {accion}</td></tr>')
    return f'<table class="apretada">{filas}</table>'


def medidos(paso):
    """Distancias de una hoja; en negrita y con marca las que son resultado."""
    return "&ensp; ".join(f"<b>{o.nombre} = {d} ✓</b>" if d <= RADIO else f"{o.nombre} = {d}"
                          for o, d in paso["medidos"])


# --- Láminas ---------------------------------------------------------------------

def caratula():
    raiz = nodos_construccion()[0]
    mapa = (Mapa(500).zonas(raiz["pivote"], (raiz["m"] - RHO, raiz["m"] + RHO), {})
            .puntos(FARMACIAS, raiz["pivote"]).dibujar())
    return f"""<section class="lamina caratula">
<p>Universidad Nacional del Altiplano<br>Escuela Profesional de Ingeniería de Sistemas</p>
<div class="fila" style="margin-top:24px"><div class="col">
<h1>VPF</h1>
<p style="font-size:33px;line-height:1.2">Excluded Middle<br>Vantage Point Forest</p>
<p class="nota" style="font-size:23px">Bosque de árboles con pivote y medio excluido,<br>para buscar por similitud en espacios métricos</p>
<table class="datos" style="margin-top:36px;font-size:23px">
<tr><td>Curso</td><td><b>Estructura de Datos Avanzadas</b></td></tr>
<tr><td>Docente</td><td><b>José Luis Juárez Ruelas</b></td></tr>
<tr><td>Estudiante</td><td><b>Guido Suaña Hancco</b></td></tr>
<tr><td>Semestre</td><td><b>VII, grupo B</b></td></tr></table>
</div><div class="fijo">{mapa}</div></div>
<div class="enlace"><span>Código y demo en GitHub</span>
<a href="{REPOSITORIO}" target="_blank" onclick="event.stopPropagation()">{REPOSITORIO.removeprefix("https://")}</a></div></section>"""


def problema():
    a, c, f = (POR_NOMBRE[n] for n in "ACF")
    return "Buscar lo parecido sin medir todos los puntos", f"""
<div class="fila"><div class="col" style="flex:.72">
<h2>Consulta por rango</h2>
<p>Dados una consulta <b>q</b> y un radio <b>r</b>, encontrar todo punto <b>o</b> con</p>
<p class="cuenta" style="font-size:30px">d(q, o) ≤ r</p>
<p style="margin-top:26px"><b>Fuerza bruta:</b> mide los n puntos en cada consulta.</p>
<p><b>Índice métrico:</b> usa distancias ya calculadas para descartar grupos completos.</p>
<p style="margin-top:26px">Sirve para mapas, imágenes, palabras o ADN: solo se necesita una distancia d.</p>
</div><div class="col paso">
<h2>Espacio métrico: un conjunto y una distancia d</h2>
<table>
<tr><td><b>1. No negatividad</b><br><span class="cuenta">d(a, b) ≥ 0</span></td></tr>
<tr><td><b>2. Identidad</b><br><span class="cuenta">d(a, b) = 0 solo si a = b</span></td></tr>
<tr><td><b>3. Simetría</b><br><span class="cuenta">d(a, b) = d(b, a)</span></td></tr>
<tr><td><b>4. Desigualdad triangular</b><br><span class="cuenta">d(a, b) ≤ d(a, c) + d(c, b)</span><br>
<span class="nota">En el ejemplo: d(A, F) = {cuadras(a, f)} ≤ d(A, C) + d(C, F) = {cuadras(a, c)} + {cuadras(c, f)}</span></td></tr>
</table>
<p class="cierre">La cuarta propiedad es la que permite podar.</p>
</div></div>"""


def del_vpt_al_vpf():
    return "El VPF saca del árbol los puntos cercanos a la frontera", f"""
<div class="fila" style="gap:56px"><div class="col">
<h2>VPT: dos zonas</h2>{frontera(False)}
<p style="margin-top:10px">Si la consulta cae cerca de <b>m</b>, hay que visitar <b>los dos lados</b>.</p>
</div><div class="col paso">
<h2>VPF: tres zonas</h2>{frontera(True)}
<p style="margin-top:10px">Los puntos del medio pasan a <b>otro árbol</b>. Si r&nbsp;≤&nbsp;ρ, se visita <b>un lado como máximo</b>.</p>
</div></div>
<table class="paso" style="margin-top:22px">
<tr><td style="width:190px"><b>Pivote p</b></td><td>Punto de referencia del nodo: se mide la distancia de los demás hacia él.</td></tr>
<tr><td><b>m</b></td><td>Mediana de esas distancias: reparte los puntos por mitades.</td></tr>
<tr><td><b>ρ (rho)</b></td><td>Margen a cada lado de m. Se fija al construir.</td></tr>
<tr><td><b>Bosque</b></td><td>Lista de árboles. Nodo interno: p, m, interior, exterior. Hoja: pocos puntos.</td></tr>
</table>"""


def el_mapa():
    c, f = POR_NOMBRE["C"], POR_NOMBRE["F"]
    celdas = [f"<td><b>{p.nombre}</b> ({p.x}, {p.y})</td>" for p in FARMACIAS]
    tabla = "".join(f"<tr>{''.join(celdas[i:i + 4])}</tr>" for i in range(0, TOTAL, 4))
    return "Toy example: 16 farmacias en un mapa de cuadras", f"""
<div class="fila"><div class="fijo">{Mapa(640).cuadricula().puntos(FARMACIAS).dibujar()}</div>
<div class="col">
<h2>Distancia: cuadras que se caminan</h2>
<p class="cuenta">d = |x₁ − x₂| + |y₁ − y₂|</p>
<p class="cuenta nota">d(C, F) = {cuenta_cuadras(c, f)}</p>
<table class="apretada" style="margin-top:20px">
<tr><td><b>r = {RADIO}</b></td><td>radio de la consulta</td></tr>
<tr><td><b>ρ = {RHO}</b></td><td>margen del medio</td></tr>
<tr><td style="white-space:nowrap"><b>capacidad = {CAPACIDAD}</b></td><td>máximo de una hoja</td></tr>
<tr><td><b>pivote</b></td><td>el primero de la lista</td></tr></table>
<table class="apretada" style="margin-top:20px">{tabla}</table>
</div></div>"""


def nodos_construccion():
    traza = []
    bosque_toy(traza)
    return [p for p in traza if p["tipo"] == "nodo"]


def arbol_1():
    nodo = nodos_construccion()[0]
    li, le = nodo["m"] - RHO, nodo["m"] + RHO
    mapa = (Mapa(500).zonas(nodo["pivote"], (li, le),
                            {"interior": (1.7, 1.2), "medio": (1.4, 6.2), "exterior": (8.6, 7.4)})
            .cuadricula().puntos(FARMACIAS, nodo["pivote"]).dibujar())
    reglas = {"interior": f"d ≤ {nodo['m']} − {RHO} = {li}", "medio": f"{li} &lt; d ≤ {le}",
              "exterior": f"d > {nodo['m']} + {RHO} = {le}"}
    destino = {"interior": "hoja", "medio": "van al árbol 2", "exterior": "hoja"}
    filas = "".join(f"<tr><td>{muestra(z)}{nombre_zona(z)}</td><td class='cuenta'>{reglas[z]}</td>"
                    f"<td><b>{lista(nodo[z])}</b><br><span class='nota'>{destino[z]}</span></td></tr>"
                    for z in ZONAS)
    return "Árbol 1: el pivote A reparte las otras 15 farmacias", f"""
<div class="fila"><div class="fijo">{mapa}
<p class="nota" style="margin-top:8px;width:500px">Los puntos a igual distancia de A forman<br>diagonales, porque se mide en cuadras.</p></div>
<div class="col">
<h2>1. Distancias a A, ordenadas</h2>{tira(nodo, (li, le), 625)}
<div class="paso" style="margin-top:14px"><h2>2. Reparto con m = {nodo['m']} y ρ = {RHO}</h2>
<table class="apretada">{filas}</table>
<p class="cierre">El medio no se pierde: con él se construye el árbol 2.</p></div>
</div></div>"""


def arboles_2_y_3():
    nodo = nodos_construccion()[1]
    li, le = nodo["m"] - RHO, nodo["m"] + RHO
    presentes = [nodo["pivote"]] + [o for o, _ in nodo["distancias"]]
    mapa = (Mapa(410).zonas(nodo["pivote"], (li, le),
                            {"interior": (8.6, 2.6), "medio": (5.2, 7.9), "exterior": (9.65, 8.0)})
            .cuadricula().puntos(presentes, nodo["pivote"]).dibujar())
    bosque = bosque_toy()
    return "Árboles 2 y 3: el mismo proceso con los excluidos", f"""
<div class="fila"><div class="fijo">{mapa}</div>
<div class="col"><h2>Árbol 2: pivote F, distancias ordenadas</h2>
<div class="fila" style="gap:26px"><div class="fijo">{tira(nodo, (li, le), 400)}</div>
<div class="col" style="padding-top:34px"><p class="cuenta">m − ρ = {li}<br>m + ρ = {le}</p></div></div>
<p>Interior: <b>{lista(nodo['interior'])}</b>. Exterior: <b>{lista(nodo['exterior'])}</b>. Medio: <b>{lista(nodo['medio'])}</b>.</p>
<p><b>Árbol 3:</b> {lista(nodo['medio'])} son {len(nodo['medio'])} puntos y caben en una hoja (capacidad {CAPACIDAD}). El proceso termina.</p>
</div></div>
<div class="paso" style="margin-top:16px;border-top:3px solid #191919;padding-top:12px">
<div class="fila"><div class="fijo">{dibujar_bosque(bosque)}</div>
<div class="col" style="padding-top:26px"><h2>Bosque completo</h2>
<p>{len(bosque.arboles)} árboles y {TOTAL} puntos, cada uno en un solo lugar. Costó {bosque.conteo['construccion']} distancias.</p></div></div></div>"""


def insercion():
    bosque, traza = copy.deepcopy(bosque_toy()), []
    bosque.insertar(R, traza)
    en_a, en_f, hoja = traza
    mapa = (Mapa(410).zonas(en_f["pivote"], (en_f["m"] - RHO, en_f["m"] + RHO),
                            {"interior": (8.6, 2.6), "medio": (5.2, 7.9), "exterior": (9.65, 8.0)})
            .cuadricula().puntos([en_f["pivote"]] + [POR_NOMBRE[n] for n in "GHIJKL"], en_f["pivote"])
            .especial(R).dibujar())
    return f"Inserción: la farmacia R = ({R.x}, {R.y}) entra al árbol 2", f"""
<div class="fila"><div class="fijo">{mapa}<p class="nota" style="margin-top:6px">Zonas del pivote F (árbol 2)</p></div>
<div class="col"><table>
<tr><td style="width:120px"><b>Árbol 1</b></td><td><span class="cuenta">d(R, A) = {cuenta_cuadras(R, en_a['pivote'])}</span><br>
{en_a['m'] - RHO} &lt; {en_a['d']} ≤ {en_a['m'] + RHO}: cae en el {nombre_zona('medio').lower()}, pasa al árbol 2</td></tr>
<tr class="paso"><td><b>Árbol 2</b></td><td><span class="cuenta">d(R, F) = {cuenta_cuadras(R, en_f['pivote'])}</span><br>
{en_f['d']} ≤ {en_f['m'] - RHO}: entra al {nombre_zona('interior').lower()}</td></tr>
<tr class="paso"><td><b>Hoja</b></td><td>[H, J] queda como <b>[{lista(hoja['puntos'])}]</b>: {len(hoja['puntos'])} puntos, no pasa de {CAPACIDAD}</td></tr>
</table>
<p class="cierre paso">Insertar R costó <b>{bosque.conteo['insercion']} distancias</b>. La mediana m no cambia.</p>
</div></div>
<div class="fila paso" style="margin-top:12px"><div class="fijo">{dibujar_bosque(bosque, nuevos=[R])}</div>
<div class="col" style="padding-top:18px"><p><b>Si la hoja se llena,</b> se divide como en la construcción y sus excluidos van al árbol siguiente.</p>
<p class="nota">Con muchas inserciones el bosque se desbalancea y conviene reconstruirlo.</p></div></div>"""


def consultar(q):
    bosque, traza = bosque_toy(), []
    resultado = bosque.buscar(q, RADIO, traza)
    return bosque, traza, resultado


def consulta_1():
    bosque, traza, resultado = consultar(Q1)
    nodo, hoja = traza
    mapa = (Mapa(430).zonas(nodo["pivote"], nodo["limites"],
                            {"interior": (1.7, 1.2), "medio": (1.4, 6.2), "exterior": (7.2, 7.4)})
            .cuadricula().consulta(Q1, RADIO)
            .puntos(FARMACIAS, nodo["pivote"], resultado).especial(Q1).dibujar())
    return f"Consulta Q1 = ({Q1.x}, {Q1.y}): un solo camino y dos árboles sin tocar", f"""
<div class="fila" style="gap:26px"><div class="fijo">{mapa}
<p style="margin-top:12px" class="cuenta">x = d(Q1, A)<br>&ensp;= {cuenta_cuadras(Q1, nodo['pivote'])}</p>
<p class="cuenta" style="margin-top:6px">[x − r, x + r] = [{nodo['intervalo'][0]}, {nodo['intervalo'][1]}]</p></div>
<div class="col">{eje(700, nodo, 16)}
<div class="paso">{tabla_decision(nodo)}</div>
<div class="paso" style="margin-top:8px">{dibujar_bosque(bosque, estado_de(traza, bosque), resultados=resultado, clase="ajustada")}</div>
</div></div>
<p class="cierre paso" style="margin-top:4px">Hoja exterior: {medidos(hoja)}<br>
Resultado: <b>{lista(resultado)}</b> con <b>{bosque.conteo['busqueda']} distancias</b>; la fuerza bruta mide {TOTAL}.</p>"""


def consulta_2():
    bosque, traza, resultado = consultar(Q2)
    nodo_a, hoja_a, nodo_f, hoja_f, hoja_3 = traza
    vpt = VPF(FARMACIAS, cuadras, 0, CAPACIDAD)
    vpt.buscar(Q2, RADIO)

    def columna(numero, nodo, hoja, maximo):
        filas = "".join(f'<tr><td>{muestra(z)}</td><td class="cuenta" style="font-size:20px">'
                        f'{signos(nodo["motivo"][z]).rsplit(":", 1)[0].replace(" y ", "<br>")}</td>'
                        f'<td style="font-size:21px"><b>{accion(nodo, z)}</b></td></tr>' for z in ZONAS)
        return f"""<h2>Árbol {numero}: pivote {nodo['pivote'].nombre}</h2>
<p class="cuenta" style="font-size:20px;margin-bottom:8px">x = {cuenta_cuadras(Q2, nodo['pivote'])}</p>
{eje(400, nodo, maximo, 18)}<table class="apretada">{filas}</table>
<p style="margin-top:8px;font-size:21px;white-space:nowrap">Hoja interior: {medidos(hoja)}</p>"""

    def accion(nodo, zona):
        if zona == "medio":
            return f"Sí: ir al árbol {nodo['arbol'] + 1}" if nodo[zona] else "No: terminar"
        return "Sí: visitar" if nodo[zona] else "No: podar"

    mapa = (Mapa(300).consulta(Q2, RADIO).puntos(FARMACIAS, resultados=resultado).especial(Q2).dibujar())
    return f"Consulta Q2 = ({Q2.x}, {Q2.y}): por qué hace falta un bosque", f"""
<div class="fila" style="gap:30px"><div class="fijo" style="width:400px">{columna(1, nodo_a, hoja_a, 13)}</div>
<div class="fijo paso" style="width:400px">{columna(2, nodo_f, hoja_f, 13)}</div>
<div class="col paso"><h2>Árbol 3: hoja</h2>
<p style="font-size:22px">{medidos(hoja_3)}</p>
<div style="margin-top:20px">{mapa}</div>
<p class="nota" style="margin-top:6px">Rombo: d(Q2, o) ≤ {RADIO}</p></div></div>
<p class="cierre paso">Resultado: <b>{", ".join(nombres(resultado))}</b>, uno de cada árbol, con <b>{bosque.conteo['busqueda']} distancias</b>; la fuerza bruta mide {TOTAL}.<br>
<span style="font-size:23px">Un VPT con pivote A y m = 7 visita los dos lados de la raíz (4 ≤ 7 y 8 > 7): {vpt.conteo['busqueda']} distancias.</span></p>"""


def poda_segura():
    a, b = POR_NOMBRE["A"], POR_NOMBRE["B"]
    x, d_ba = cuadras(Q1, a), cuadras(b, a)
    return "Podar es seguro: la desigualdad triangular da la garantía", f"""
<div class="fila"><div class="fijo">{triangulo(x, d_ba, RADIO)}</div>
<div class="col"><h2>Q1 y la farmacia B</h2>
<p class="cuenta" style="font-size:23px">d(Q1, A) ≤ d(Q1, B) + d(B, A)<br>d(Q1, B) ≥ {x} − {d_ba} = {x - d_ba} > {RADIO}</p>
<p>B queda descartada <b>sin medirla</b>: d(B, A) ya se calculó al construir.</p>
<div class="paso"><h2 style="margin-top:22px">Y todo el interior a la vez</h2>
<p>Ahí todos cumplen d(o, A) ≤ 5, entonces</p>
<p class="cuenta" style="font-size:23px;margin-top:4px">d(Q1, o) ≥ {x} − 5 = {x - 5} > {RADIO}</p></div></div></div>
<div class="fila paso" style="margin-top:22px;border-top:3px solid #191919;padding-top:14px">
<div class="col"><h2>Regla general</h2>
<p>Si d(q, o) ≤ r, entonces <span class="cuenta">x − r ≤ d(o, p) ≤ x + r</span>. Una zona que no toca ese intervalo no tiene resultados.</p></div>
<div class="col"><h2>Por qué ρ evita visitar los dos lados</h2>
<p>El intervalo mide 2r y el medio mide 2ρ. Si r&nbsp;≤&nbsp;ρ, el intervalo no alcanza a tocar interior y exterior a la vez.</p></div></div>"""


def complejidad():
    return "Complejidad: qué se demuestra y qué se mide", f"""
<table class="apretada">
<tr><th style="width:165px">Distancias</th><th>Mejor caso</th><th>Caso promedio</th><th>Peor caso</th></tr>
<tr><td><b>Búsqueda</b></td><td><b>O(log n)</b><br><span class="nota">un camino en un solo árbol</span></td>
<td><b>Medido</b> (lámina 12)<br><span class="nota">depende de ρ, r y la dimensión</span></td>
<td><b>O(n)</b><br><span class="nota">no se poda nada</span></td></tr>
<tr><td><b>Construcción</b></td><td><b>O(n log n)</b><br><span class="nota">pocos excluidos</span></td>
<td><b>Medido</b><br><span class="nota">{construccion_medida()}</span></td>
<td><b>O(n²)</b><br><span class="nota">ρ muy grande: cada árbol separa solo su pivote</span></td></tr>
<tr><td><b>Inserción</b></td><td><b>O(log n)</b><br><span class="nota">queda en el primer árbol</span></td>
<td><b>Medido</b><br><span class="nota">{insercion_medida()}</span></td><td><b>O(n)</b><br><span class="nota">hasta ubicar la hoja</span></td></tr>
<tr><td><b>Espacio</b></td><td colspan="3"><b>O(n)</b> siempre: cada punto está en un solo lugar del bosque</td></tr></table>
<div class="fila paso" style="margin-top:14px;border-top:3px solid #191919;padding-top:12px">
<div class="col"><h2>De dónde sale el logaritmo</h2>
<p>Con ρ > 0, interior y exterior reciben cada uno la mitad de los puntos o menos: la altura no pasa de log₂ n. Si r&nbsp;≤&nbsp;ρ, se baja por un solo camino en cada árbol visitado.</p></div>
<div class="col">{dimensionalidad()}</div></div>
<p class="nota" style="margin-top:10px;font-size:18px">* n = 10 000, dimensión 8, ρ = r = 0.1. Dimensionalidad: n = 1 000. Cotas deducidas del algoritmo, no de Yianilos (1999).</p>"""


# --- Resultados: se leen de los CSV que guarda experimentos.py ---------------------

def leer(nombre):
    ruta = CARPETA / "resultados" / nombre
    if not ruta.exists():
        raise SystemExit("Faltan los resultados. Ejecuta antes: python experimentos.py")
    with open(ruta, encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def promedio(filas, columna, metodo, **filtros):
    """Promedio de una columna. Del VPF se usan las filas con rho igual a r."""
    elegidas = [float(f[columna]) for f in filas if f["metodo"] == metodo
                and (metodo != "VPF" or float(f["rho"]) == float(f["r"]))
                and all(int(f[k]) == v for k, v in filtros.items())]
    return statistics.mean(elegidas)


def miles(valor):
    return f"{valor:,.0f}".replace(",", "&nbsp;")


def construccion_medida():
    filas = leer("experimentos.csv")
    vpf, vpt = (promedio(filas, "dist_construccion", m, n=10_000, dimension=8)
                for m in ("VPF", "VPT"))
    return f"{miles(vpf)}; VPT: {miles(vpt)} *"


def insercion_medida():
    filas = leer("experimentos.csv")
    vpf, vpt = (promedio(filas, "dist_insercion", m, n=10_000, dimension=8)
                for m in ("VPF", "VPT"))
    return f"{miles(vpf)} por punto; VPT: {miles(vpt)} *"


def dimensionalidad():
    filas = leer("dimension.csv")
    filas_tabla = ""
    for d in (2, 4, 8, 16):
        parecido = promedio(filas, "desviacion_sobre_media", "VPF", dimension=d)
        fuera = promedio(filas, "fuera_arbol_1", "VPF", dimension=d)
        medidas = promedio(filas, "dist_consulta", "VPF", dimension=d) / 1000
        filas_tabla += (f"<tr><td><b>{d}</b></td><td>{parecido:.2f}</td>"
                        f"<td>{fuera:.0%}</td><td>{medidas:.0%}</td></tr>")
    return f"""<h2>Dimensionalidad: se poda cada vez menos</h2>
<table class="compacta"><tr><th>Dimensión</th><th>Desv. / media</th><th>Fuera del árbol 1</th><th>Se mide</th></tr>
{filas_tabla}</table>"""


def grafico(nombre):
    datos = base64.b64encode((CARPETA / "resultados" / f"{nombre}.svg").read_bytes()).decode()
    return f'<img src="data:image/svg+xml;base64,{datos}" style="width:100%;display:block" alt="">'


def resultados():
    filas_n, filas_d = leer("experimentos.csv"), leer("dimension.csv")
    vpf_n, vpt_n = (promedio(filas_n, "dist_consulta", m, n=10_000, dimension=8) for m in ("VPF", "VPT"))
    vpf_d, vpt_d = (promedio(filas_d, "dist_consulta", m, dimension=8) for m in ("VPF", "VPT"))
    ms_vpf, ms_fb = (promedio(filas_d, "ms_consulta", m, dimension=8) for m in ("VPF", "Fuerza bruta"))
    return "Resultados: el VPF poda mucho, pero no siempre gana al VPT", f"""
<div class="fila" style="gap:28px"><div class="col">{grafico('grafico_n')}</div>
<div class="col">{grafico('grafico_dimension')}</div></div>
<div class="fila paso" style="margin-top:8px;font-size:21px;line-height:1.3;border-top:3px solid #191919;padding-top:10px">
<div class="col"><h2>Conclusiones</h2><ul>
<li>Mismos resultados que la fuerza bruta en todas las consultas.</li>
<li>n = 10 000, dimensión 8, r = 0.1: el VPF mide {miles(vpf_n)}. El <b>VPT gana</b> con {miles(vpt_n)}.</li>
<li>n = 1 000, dimensión 8, r ≈ 0.57: el <b>VPF gana</b>, {miles(vpf_d)} contra {miles(vpt_d)}.</li></ul></div>
<div class="col"><h2>Limitaciones</h2><ul>
<li>ρ se fija al construir: conviene conocer r.</li>
<li>Muchos árboles encarecen la construcción y la consulta.</li>
<li>Medir menos no siempre es tardar menos: con r ≈ 0.57, {ms_vpf:.1f} ms contra {ms_fb:.1f} ms de la fuerza bruta.</li></ul></div></div>"""


# --- Anexos ------------------------------------------------------------------------

PSEUDO_CONSTRUIR = """construir_bosque(S):
    bosque = []
    mientras S no esté vacío:
        excluidos = []
        agregar construir_arbol(S, excluidos) a bosque
        S = excluidos
    devolver bosque

construir_arbol(S, excluidos):
    si |S| ≤ capacidad: devolver Hoja(S)
    p = elegir_pivote(S); quitar p de S
    m = mediana de d(o, p) para o en S
    interior = { o : d(o, p) ≤ m − ρ }
    exterior = { o : d(o, p) > m + ρ }
    los demás van a excluidos
    devolver Nodo(p, m,
        construir_arbol(interior, excluidos),
        construir_arbol(exterior, excluidos))"""

PSEUDO_BUSCAR = """buscar(q, r):
    para cada árbol del bosque:
        si visitar(raíz) no tocó el medio:
            terminar

visitar(nodo):
    si es hoja: medir cada punto
        devolver "no tocó"
    x = d(q, p)
    si x ≤ r: p es resultado
    si x − r ≤ m − ρ: visitar interior
    si x + r > m + ρ: visitar exterior
    tocó el medio si
        x + r > m − ρ  y  x − r ≤ m + ρ
    devolver si este nodo o algún
        nodo visitado tocó el medio"""


def codigo(*funciones):
    """Código real de vpf.py, sin las líneas que solo anotan la traza."""
    trozos = []
    for funcion in funciones:
        texto = "\n".join(linea for _, linea in lineas_sin_traza(funcion))
        texto = html.escape(texto, quote=False)
        trozos.append(re.sub(r"(#.*)$", r'<span class="c">\1</span>', texto, flags=re.M))
    return "<pre>" + "\n\n".join(trozos) + "</pre>"


def anexo_pseudocodigo():
    return "Anexo A. Pseudocódigo", f"""
<div class="fila"><div class="col"><h2>Construcción</h2><pre style="font-size:19px;line-height:1.35">{PSEUDO_CONSTRUIR}</pre></div>
<div class="col"><h2>Búsqueda por rango</h2><pre style="font-size:19px;line-height:1.35">{PSEUDO_BUSCAR}</pre></div></div>"""


def anexo_construccion():
    return "Anexo B. Construcción en vpf.py", f"""
{codigo(VPF.construir_bosque, VPF.construir_arbol)}
<p class="nota" style="margin-top:10px">En los anexos se omiten las líneas que solo anotan la traza.</p>"""


def anexo_busqueda():
    return "Anexo C. Búsqueda en vpf.py", codigo(VPF.visitar)


def anexo_insercion():
    return "Anexo D. Inserción en vpf.py", f"""<div class="fila" style="gap:24px"><div class="col">
{codigo(VPF.insertar_en_arbol, VPF.zona)}</div>
<div class="col">{codigo(VPF.insertar_desde, VPF.dividir_hoja)}</div></div>"""


# --- Capturas del sistema ------------------------------------------------------------

# Archivo de la carpeta capturas, título y qué se ve. Son fotos de demo.py en marcha.
CAPTURAS_DEMO = [
    ("1_construccion", "construcción",
     "El pivote A reparte los puntos en tres zonas. El contador es de la consulta Q1, no de la construcción."),
    ("2_consulta_q1", "consulta Q1",
     "Resultado: M y N. Se revisa un solo árbol: 5 distancias contra 16 de la fuerza bruta."),
    ("3_consulta_q2_raiz", "consulta Q2, primer paso",
     "En la raíz A se visita el interior, se poda el exterior y, como toca el medio, se irá al árbol 2."),
    ("4_consulta_q2_final", "consulta Q2, final",
     "Resultado: E, G y H. Se revisan los tres árboles: 10 distancias contra 16 de la fuerza bruta."),
    ("5_insercion", "inserción de R",
     "R cae en el medio de A y entra en la hoja H, J del árbol 2: 2 distancias. El contador es de la consulta Q2."),
    ("6_200_puntos", "búsqueda con 200 puntos",
     "Un bosque de 30 árboles: 91 distancias contra 200 de la fuerza bruta, con los mismos 19 resultados."),
]


def foto(archivo, ancho):
    datos = base64.b64encode((CARPETA / "capturas" / f"{archivo}.png").read_bytes()).decode()
    return f'<img class="captura" style="width:{ancho}px" alt="" src="data:image/png;base64,{datos}">'


def captura_demo(archivo, titulo, texto):
    return f"Capturas del sistema: {titulo}", f'{foto(archivo, 925)}<p style="margin-top:9px;font-size:21px">{texto}</p>'


def captura_pruebas():
    return "Capturas del sistema: pruebas", f"""{foto("7_pruebas", 1168)}
<p class="sep">Salida de <b>python pruebas.py</b>: el toy example y 120 bosques al azar dan lo mismo que la fuerza bruta.</p>"""


def captura_experimentos():
    return "Capturas del sistema: experimentos", f"""
<div class="fila"><div class="fijo">{foto("8_experimentos", 680)}</div><div class="col" style="font-size:21px">
<p>Final de la salida de <b>python experimentos.py</b>.</p>
<h2 style="margin-top:18px">Columnas, de izquierda a derecha</h2>
<p>n, dimensión, r, método, ρ, árboles, distancias promedio, peor consulta, milisegundos por consulta y distancias de construcción.</p>
<p style="margin-top:18px">En dimensión 8, el VPF con ρ = r mide menos que el VPT. En dimensión 16, ninguno evita medir casi todo.</p>
<p class="nota" style="margin-top:18px">Los milisegundos cambian en cada corrida; las distancias no.</p>
</div></div>"""


# --- Armado -------------------------------------------------------------------------

LAMINAS = [problema, del_vpt_al_vpf, el_mapa, arbol_1, arboles_2_y_3, insercion,
           consulta_1, consulta_2, poda_segura, complejidad, resultados,
           anexo_pseudocodigo, anexo_construccion, anexo_busqueda, anexo_insercion,
           *[partial(captura_demo, *captura) for captura in CAPTURAS_DEMO],
           captura_pruebas, captura_experimentos]


def armar_html():
    secciones = [caratula()]
    for numero, lamina in enumerate(LAMINAS, start=2):
        titulo, cuerpo = lamina()
        secciones.append(f'<section class="lamina"><h1>{titulo}</h1>{cuerpo}'
                         f'<div class="pie"><span>VPF · Guido Suaña Hancco</span><span>{numero}</span></div></section>')
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>VPF, presentación</title>'
            f"<style>{ESTILO}</style></head><body>{DEFINICIONES}{''.join(secciones)}"
            f"<script>{GUION}</script></body></html>")


def buscar_navegador():
    for ruta in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                 r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                 r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if Path(ruta).exists():
            return ruta
    raise SystemExit("No se encontró Edge ni Chrome. Abre presentacion.html e imprime a PDF.")


def generar_pdf(origen, destino):
    subprocess.run([buscar_navegador(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={destino}", origen.as_uri()],
                   check=True, capture_output=True, timeout=120)


if __name__ == "__main__":
    pagina, pdf = CARPETA / "presentacion.html", CARPETA / "presentacion.pdf"
    pagina.write_text(armar_html(), encoding="utf-8")
    pdf.unlink(missing_ok=True)
    generar_pdf(pagina, pdf)
    print(f"Listo: {pagina.name} y {pdf.name} ({pdf.stat().st_size // 1024} KB, {len(LAMINAS) + 1} láminas)")
