"""Lee el código real de vpf.py para mostrarlo en las láminas y en la demo."""

import inspect


def sangria(linea):
    return len(linea) - len(linea.lstrip())


def lineas_sin_traza(funcion):
    """[(número de línea en vpf.py, texto)], sin los bloques que solo anotan la traza."""
    lineas, primera = inspect.getsourcelines(funcion)
    margen = sangria(lineas[0])
    resultado, bloque = [], None  # bloque: sangría del "if traza" que se está saltando
    for numero, linea in enumerate(lineas, start=primera):
        linea = linea.rstrip()
        if bloque is not None and linea and sangria(linea) <= bloque:
            bloque = None
        if linea.strip() == "if traza is not None:":
            bloque = sangria(linea)
        repetida = not linea and resultado and not resultado[-1][1]
        if bloque is None and not repetida:
            resultado.append((numero, linea[margen:]))
    return resultado
