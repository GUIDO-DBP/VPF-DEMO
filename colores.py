"""Colores y tramas de las zonas del VPF, que usa la demo."""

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
