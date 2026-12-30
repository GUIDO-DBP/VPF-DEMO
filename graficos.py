"""Gráficos de los experimentos, legibles en blanco y negro (matplotlib)."""

import statistics

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DIMENSION_GRAFICO = 8  # dimensión que se muestra en el gráfico de n
# Cada método se distingue por color, trazo y marca.
ESTILO = {"Fuerza bruta": dict(color="#777777", linestyle=":", marker="^"),
          "VPT": dict(color="#9a3c08", linestyle="--", marker="s"),
          "VPF": dict(color="#134f96", linestyle="-", marker="o")}


def preparar(titulo, eje_x, eje_y):
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 15,
                         "svg.fonttype": "path"})
    figura, ejes = plt.subplots(figsize=(7.4, 4.1))
    ejes.set_title(titulo, loc="left", fontsize=16, fontweight="bold")
    ejes.set_xlabel(eje_x)
    ejes.set_ylabel(eje_y)
    ejes.spines[["top", "right"]].set_visible(False)
    ejes.grid(axis="y", color="#dddddd", linewidth=0.8)
    ejes.set_axisbelow(True)
    return figura, ejes


def dibujar_linea(ejes, metodo, xs, ys):
    nombre = "VPF (ρ = r)" if metodo == "VPF" else metodo
    ejes.plot(xs, ys, linewidth=2.4, markersize=8, label=nombre, **ESTILO[metodo])


def elegir(filas, metodo):
    """Filas de un método; del VPF, solo las de rho igual al radio."""
    return [f for f in filas if f["metodo"] == metodo
            and (metodo != "VPF" or f["rho"] == f["r"])]


def guardar(figura, carpeta, nombre):
    figura.tight_layout()
    figura.savefig(carpeta / f"{nombre}.svg")
    figura.savefig(carpeta / f"{nombre}.png", dpi=150)
    plt.close(figura)


def grafico_cantidad(filas, carpeta):
    figura, ejes = preparar(f"Al crecer n (dimensión {DIMENSION_GRAFICO}, r = 0.1)",
                            "Puntos (n)", "Distancias por consulta")
    for metodo in ESTILO:
        serie = [f for f in elegir(filas, metodo) if f["dimension"] == DIMENSION_GRAFICO]
        dibujar_linea(ejes, metodo, [f["n"] for f in serie],
                      [f["dist_consulta"] for f in serie])
    ejes.set_xscale("log")
    ejes.set_yscale("log")
    ejes.set_xticks([100, 1_000, 10_000], ["100", "1 000", "10 000"])
    ejes.set_yticks([10, 100, 1_000, 10_000], ["10", "100", "1 000", "10 000"])
    ejes.minorticks_off()
    ejes.legend(frameon=False)
    guardar(figura, carpeta, "grafico_n")


def grafico_dimension(filas, carpeta):
    figura, ejes = preparar("Al crecer la dimensión (n = 1 000, unos 10 resultados)",
                            "Dimensión", "% de puntos medidos")
    dimensiones = sorted({f["dimension"] for f in filas})
    for metodo in ESTILO:
        ys = [statistics.mean(100 * f["dist_consulta"] / f["n"]
                              for f in elegir(filas, metodo) if f["dimension"] == d)
              for d in dimensiones]
        dibujar_linea(ejes, metodo, dimensiones, ys)
    ejes.set_xticks(dimensiones)
    ejes.set_ylim(0, 106)
    ejes.legend(frameon=False, loc="lower right")
    guardar(figura, carpeta, "grafico_dimension")


def graficar(por_cantidad, por_dimension, carpeta):
    grafico_cantidad(por_cantidad, carpeta)
    grafico_dimension(por_dimension, carpeta)
