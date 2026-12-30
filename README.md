# VPF: Excluded Middle Vantage Point Forest

Proyecto final de Estructura de Datos Avanzadas, Universidad Nacional del Altiplano.
Estudiante: Guido Suaña Hancco, semestre VII, grupo B. Docente: José Luis Juárez Ruelas.

Índice para buscar por similitud en espacios métricos, hecho desde cero en Python.

## Cómo ejecutarlo

Se necesita Python 3. Las pruebas y la demo no usan librerías externas.

```
git clone https://github.com/GUIDO-DBP/VPF-DEMO.git
cd VPF-DEMO
python pruebas.py
python demo.py
```

Sin Git: botón **Code**, **Download ZIP**, descomprimir y abrir la terminal en esa carpeta.

![Demo con la consulta Q2](capturas/4_consulta_q2_final.png)

Solo los gráficos de `experimentos.py` necesitan `pip install matplotlib`.

| Comando | Qué hace |
|---|---|
| `python pruebas.py` | Comprueba el toy example y 120 bosques al azar contra fuerza bruta |
| `python demo.py` | Abre la demo en el navegador (sin internet). Se cierra con Ctrl + C |
| `python experimentos.py` | Mide VPF, VPT y fuerza bruta; tarda alrededor de un minuto |

## Archivos

| Archivo | Contenido |
|---|---|
| `vpf.py` | La estructura: construcción, búsqueda por rango e inserción |
| `toy.py` | Las 16 farmacias, Q1, Q2 y R |
| `pruebas.py` | Pruebas |
| `experimentos.py`, `graficos.py` | Mediciones y gráficos, en la carpeta `resultados` |
| `demo.py`, carpeta `demo` | Servidor local y página de la demo |
| `colores.py`, `fuente.py` | Los usa la demo: colores de las zonas y lectura del código de `vpf.py` |
| `presentacion.pdf` | Diapositivas |
| Carpeta `capturas` | Capturas de la demo, las pruebas y los experimentos |

## Resultados principales

Distancias por consulta, con puntos uniformes y distancia euclidiana:

| Caso | VPF (rho = r) | VPT | Fuerza bruta |
|---|---|---|---|
| Toy, Q1 | 5 | 4 | 16 |
| Toy, Q2 | 10 | 14 | 16 |
| n = 10 000, dimensión 8, r = 0.1 | 429 | 168 | 10 000 |
| n = 1 000, dimensión 8, r ≈ 0.57 | 627 | 862 | 1 000 |

El toy example usa la distancia en cuadras. El VPF no siempre gana: con radios chicos, el VPT midió menos en casi todos los casos.

## Presentación

Las diapositivas están en [presentacion.pdf](presentacion.pdf).

## Límites

- `rho` se fija al construir. Si se consulta con `r > rho`, el resultado es correcto, pero se poda menos.
- Muchas inserciones pueden desbalancear el bosque; conviene reconstruirlo.
- No incluye búsqueda de k vecinos más cercanos.

## Referencia

P. N. Yianilos, "Excluded Middle Vantage Point Forests for Nearest Neighbor Search", ALENEX 1999. No se pudo consultar el texto completo, por eso no se citan sus cotas.
