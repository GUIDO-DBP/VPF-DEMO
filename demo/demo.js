// Solo dibuja. Árboles, distancias, decisiones y textos llegan calculados por vpf.py.
const $ = id => document.getElementById(id);
const ZONAS = ['interior', 'medio', 'exterior'];
const NOMBRE = { interior: 'Interior', medio: 'Medio', exterior: 'Exterior' };
const MAPA = { x0: -0.7, x1: 11.2, y0: -0.7, y1: 9.2, u: 60 };

const estado = { modo: 'busqueda', datos: 'toy', r: 2, rho: 2, q: INICIO.q1, con_r: false };
let vista = null;      // última respuesta del servidor
let paso = 0;          // cuántos pasos se muestran (0 = ninguno)
let reloj = null;      // reproducción automática
let ocupado = false, pendiente = null;

// --- Comunicación -------------------------------------------------------------

// Si llegan pedidos mientras se espera otro, se conserva solo el último.
async function actualizar(pasoInicial) {
  if (ocupado) { pendiente = pasoInicial; return; }
  ocupado = true;
  try {
    const respuesta = await fetch('/api', { method: 'POST', body: JSON.stringify(estado) });
    if (!respuesta.ok) throw new Error(await respuesta.text());
    vista = await respuesta.json();
    paso = pasoInicial === 'final' ? vista.pasos.length : pasoInicial;
    dibujar();
  } catch (error) {
    $('contador').textContent = 'Sin conexión con demo.py. Vuelve a ejecutarlo.';
  } finally {
    ocupado = false;
    if (pendiente !== null) { const p = pendiente; pendiente = null; actualizar(p); }
  }
}

// --- Qué se sabe hasta el paso actual --------------------------------------------

const mostrados = () => vista.pasos.slice(0, paso);
const pasoActual = () => vista.pasos[paso - 1];
const puntosDe = nodo => nodo.hoja ? nodo.hoja
  : [nodo.pivote, ...puntosDe(nodo.interior), ...puntosDe(nodo.exterior)];

function resumir() {
  const pasos = mostrados();
  const s = { nodos: new Map(), hojas: new Set(), medidos: new Set(), podados: new Set(),
              terminado: paso === vista.pasos.length, arbol: pasoActual()?.arbol ?? 0 };
  for (const p of pasos) {
    if (p.pivote) s.nodos.set(p.pivote, p);
    if (p.hoja) s.hojas.add(p.hoja.join());
    (p.medidos || []).forEach(n => s.medidos.add(n));
  }
  vista.arboles.forEach((arbol, i) => marcarPodados(arbol, i + 1, s));
  return s;
}

function marcarPodados(nodo, numero, s) {
  if (estado.modo !== 'busqueda') return;
  if (s.terminado && numero > s.arbol) { puntosDe(nodo).forEach(n => s.podados.add(n)); return; }
  if (nodo.hoja) return;
  const visita = s.nodos.get(nodo.pivote);
  for (const lado of ['interior', 'exterior']) {
    if (visita && !visita.decision[lado]) puntosDe(nodo[lado]).forEach(n => s.podados.add(n));
    else marcarPodados(nodo[lado], numero, s);
  }
}

// --- Dibujo ---------------------------------------------------------------------------

const px = x => (x - MAPA.x0) * MAPA.u;
const py = y => (MAPA.y1 - y) * MAPA.u;

function rombo([x, y], radio, atributos) {
  if (radio <= 0) return '';
  const e = [[x - radio, y], [x, y + radio], [x + radio, y], [x, y - radio]];
  return `<polygon points="${e.map(([a, b]) => px(a) + ',' + py(b)).join(' ')}" ${atributos}/>`;
}

function dibujarMapa(s) {
  const ancho = (MAPA.x1 - MAPA.x0) * MAPA.u, alto = (MAPA.y1 - MAPA.y0) * MAPA.u;
  const actual = pasoActual();
  const donde = new Map(vista.puntos.map(([n, x, y]) => [n, [x, y]]));
  let g = '';
  if (actual?.pivote) {
    const c = donde.get(actual.pivote), [li, le] = actual.limites;
    g = `<rect width="${ancho}" height="${alto}" fill="url(#t-exterior)"/>`
      + rombo(c, le, 'fill="url(#t-medio)" stroke="#191919" stroke-width="2"')
      + rombo(c, li, 'fill="url(#t-interior)" stroke="#191919" stroke-width="2"');
  }
  for (let x = 0; x <= 11; x++) g += `<path d="M${px(x)} 0V${alto}" stroke="#0002"/><text x="${px(x)}" y="${alto - 6}" class="eje">${x}</text>`;
  for (let y = 0; y <= 9; y++) g += `<path d="M0 ${py(y)}H${ancho}" stroke="#0002"/><text x="13" y="${py(y) + 6}" class="eje">${y}</text>`;
  if (estado.modo === 'busqueda')
    g += rombo(estado.q, estado.r, 'fill="#fff" fill-opacity=".5" stroke="#191919" stroke-width="3.5" stroke-dasharray="10 6"');

  const grande = vista.puntos.length > 20;
  const radio = grande ? 13 : 22, letra = grande ? 13 : 25;
  const resultado = new Set(estado.modo === 'busqueda' ? vista.resultado : []);
  const activos = actual?.activos && new Set(actual.activos);
  for (const [nombre, x, y] of vista.puntos) {
    const pivote = nombre === actual?.pivote, nuevo = nombre === 'R';
    const hallado = resultado.has(nombre) && (s.medidos.has(nombre) || s.terminado);
    const apagado = s.podados.has(nombre) || (activos && !activos.has(nombre));
    const relleno = pivote ? '#191919' : s.medidos.has(nombre) ? '#ffe08a' : '#fff';
    g += `<g ${apagado ? 'opacity=".32"' : ''}>`
      + (hallado ? `<circle cx="${px(x)}" cy="${py(y)}" r="${radio + 6}" fill="#fff" stroke="#191919" stroke-width="4"/>` : '')
      + (nuevo ? `<rect x="${px(x) - radio}" y="${py(y) - radio}" width="${2 * radio}" height="${2 * radio}" rx="4" fill="${relleno}" stroke="#191919" stroke-width="3.5"/>`
               : `<circle cx="${px(x)}" cy="${py(y)}" r="${radio}" fill="${relleno}" stroke="#191919" stroke-width="2"/>`)
      + `<text x="${px(x)}" y="${py(y) + letra * .36}" font-size="${letra}" text-anchor="middle" font-weight="700" fill="${pivote ? '#fff' : '#191919'}">${nombre}</text></g>`;
  }
  if (estado.modo === 'busqueda') {
    const [x, y] = estado.q;
    g += `<rect x="${px(x) - 17}" y="${py(y) - 17}" width="34" height="34" rx="5" fill="#191919" stroke="#fff" stroke-width="3"/>`
      + `<text x="${px(x)}" y="${py(y) + 8}" font-size="24" text-anchor="middle" font-weight="700" fill="#fff">q</text>`;
  }
  $('mapa').setAttribute('viewBox', `0 0 ${ancho} ${alto}`);
  $('mapa').innerHTML = `<clipPath id="marco"><rect width="${ancho}" height="${alto}"/></clipPath><g clip-path="url(#marco)">${g}</g>`
    + `<rect width="${ancho}" height="${alto}" fill="none" stroke="#191919" stroke-width="2"/>`;
}

// Tamaño y posición de cada nodo: el padre va centrado sobre sus dos hijos.
function medir(nodo) {
  if (nodo.hoja) {
    const texto = vista.puntos.length > 20 ? (nodo.hoja.length || '–') + '' : nodo.hoja.join(' ') || 'vacía';
    return { nodo, texto, ancho: Math.max(texto.length * 11 + 18, 34) };
  }
  const a = medir(nodo.interior), b = medir(nodo.exterior);
  const texto = `${nodo.pivote} · m = ${nodo.m}`;
  return { nodo, texto, a, b, ancho: Math.max(a.ancho + b.ancho + 14, texto.length * 9 + 22) };
}

function dibujarNodo(t, x, y, zona, s, visible) {
  const cx = x + t.ancho / 2;
  const alcanzado = t.nodo.hoja ? s.hojas.has(t.nodo.hoja.join()) : s.nodos.has(t.nodo.pivote);
  const actual = pasoActual();
  const activo = actual && (t.nodo.hoja ? actual.hoja?.join() === t.nodo.hoja.join() : actual.pivote === t.nodo.pivote);
  const w = t.nodo.hoja ? t.ancho - 4 : t.texto.length * 9 + 18;
  const resultado = t.nodo.hoja && alcanzado && estado.modo === 'busqueda'
    && t.nodo.hoja.some(n => vista.resultado.includes(n));
  let g = '';
  if (!t.nodo.hoja) {
    const visita = estado.modo === 'busqueda' ? s.nodos.get(t.nodo.pivote) : null;
    const inicio = x + (t.ancho - t.a.ancho - t.b.ancho - 14) / 2;
    const lados = [['interior', t.a, inicio, -1], ['exterior', t.b, inicio + t.a.ancho + 14, 1]];
    for (const [lado, hijo, hx, signo] of lados) {
      const vivo = visible && !(visita && !visita.decision[lado]);
      const tomado = vivo && visita;
      g += `<g ${visible && !vivo ? 'class="apagado"' : ''}><path d="M${cx + signo * 12} ${y + 30}L${hx + hijo.ancho / 2} ${y + 62}" stroke="#191919" stroke-width="${tomado ? 4 : 1.8}" ${vivo ? '' : 'stroke-dasharray="5 4"'}/>`
        + dibujarNodo(hijo, hx, y + 62, lado, s, vivo) + '</g>';
    }
  }
  const relleno = t.nodo.hoja ? (zona ? `url(#t-${zona})` : '#fff') : alcanzado ? '#191919' : '#fff';
  g += `<rect x="${cx - w / 2}" y="${y}" width="${w}" height="30" rx="4" fill="${relleno}" stroke="${zona && t.nodo.hoja ? `var(--${zona}-tinta)` : '#191919'}" stroke-width="${activo ? 5 : resultado ? 3.5 : 1.8}"/>`
    + `<text x="${cx}" y="${y + 21}" text-anchor="middle" font-size="16" font-weight="700" ${t.nodo.hoja ? 'stroke="#fff" stroke-width="5" paint-order="stroke"' : ''} fill="${alcanzado && !t.nodo.hoja ? '#fff' : '#191919'}">${t.texto}</text>`;
  return g;
}

const altura = t => t.nodo.hoja ? 34 : 62 + Math.max(altura(t.a), altura(t.b));

function dibujarBosque(s) {
  const construyendo = estado.modo === 'construccion';
  const escala = vista.puntos.length > 20 ? 1 : 1.42;  // el toy example cabe más grande
  $('resumen-bosque').textContent = `(${vista.arboles.length} ${vista.arboles.length === 1 ? 'árbol' : 'árboles'})`;
  $('bosque').innerHTML = vista.arboles.map((arbol, i) => {
    const t = medir(arbol), numero = i + 1;
    const podado = estado.modo === 'busqueda' && s.terminado && numero > s.arbol;
    const futuro = construyendo && numero > s.arbol;
    return `<div class="arbol ${podado || futuro ? 'apagado' : ''}" id="arbol-${numero}">
      <h3>Árbol ${numero}${podado ? ': podado' : ''}</h3>
      <svg viewBox="-3 -3 ${t.ancho + 6} ${altura(t) + 6}" width="${(t.ancho + 6) * escala}">${dibujarNodo(t, 0, 0, null, s, !podado)}</svg></div>`;
  }).join('');
  const caja = $('bosque'), activo = $('arbol-' + s.arbol);
  if (activo) caja.scrollTop = Math.max(0, activo.offsetTop - caja.offsetTop - 30);
}

function dibujarExplicacion() {
  const p = pasoActual();
  if (!p) {
    $('explicacion').innerHTML = `<h2>Inicio</h2><p>${estado.modo === 'busqueda'
      ? 'Haz clic o arrastra en el mapa para mover la consulta q, o usa Siguiente para ver cada paso.'
      : 'Usa Siguiente para ver cada paso.'}</p>`;
    $('codigo').innerHTML = '';
    return;
  }
  const filas = (p.lineas || []).map(l => `<tr class="${l.si ? '' : 'no'}"><td><svg class="muestra" width="28" height="20"><rect x="1" y="1" width="26" height="18" rx="3" fill="url(#t-${l.zona})" stroke="var(--${l.zona}-tinta)" stroke-width="2"/></svg>${NOMBRE[l.zona]}</td>
    <td>${l.cuenta.replace(/</g, '&lt;')}</td><td><b>${estado.modo === 'construccion' ? '' : l.si ? 'Sí: ' : 'No: '}${l.accion}</b></td></tr>`).join('');
  $('explicacion').innerHTML = `<h2>${p.titulo}</h2><p>${p.texto}</p><table>${filas}</table>`;
  const lineas = INICIO.fragmentos[p.codigo].map(l =>
    `<span class="linea ${l.marcada ? 'marcada' : ''}"><i>${l.numero}</i>${l.texto.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</span>`);
  $('codigo').innerHTML = `<h2>vpf.py</h2><pre>${lineas.join('')}</pre>`;
}

function dibujar() {
  const s = resumir();
  dibujarMapa(s);
  dibujarBosque(s);
  dibujarExplicacion();
  const total = vista.pasos.length;
  $('avance').textContent = `Paso ${paso} de ${total}`;
  $('contador').innerHTML = `<b>VPF: ${vista.distancias_vpf} distancias</b>, fuerza bruta: ${vista.distancias_fuerza_bruta}. `
    + (vista.coincide ? `✓ Resultados iguales (${vista.resultado.length})` : '✗ RESULTADOS DISTINTOS');
  $('anterior').disabled = $('reiniciar').disabled = paso === 0;
  $('siguiente').disabled = paso === total;
  $('reproducir').textContent = reloj ? 'Pausar' : 'Reproducir';
  $('insertar').textContent = estado.con_r ? 'Quitar R' : 'Insertar R';
  $('modo-construccion').classList.toggle('activo', estado.modo === 'construccion');
  $('modo-busqueda').classList.toggle('activo', estado.modo === 'busqueda');
  $('insertar').classList.toggle('activo', estado.modo === 'insercion');
  for (const id of ['r', 'rho']) { $(id).value = estado[id]; $('valor-' + id).textContent = estado[id]; }
}

// --- Controles ------------------------------------------------------------------------

function pausar() { clearInterval(reloj); reloj = null; }
function cambiar(nuevo, pasoInicial) { pausar(); Object.assign(estado, nuevo); actualizar(pasoInicial); }
function mover(n) { if (vista) { paso = Math.min(Math.max(paso + n, 0), vista.pasos.length); dibujar(); } }
function reproducir() {
  if (reloj) { pausar(); dibujar(); return; }
  if (paso === vista.pasos.length) paso = 0;
  reloj = setInterval(() => { if (paso >= vista.pasos.length) pausar(); mover(1); }, 1800);
  mover(1);
}

$('siguiente').onclick = () => { pausar(); mover(1); };
$('anterior').onclick = () => { pausar(); mover(-1); };
$('reiniciar').onclick = () => { pausar(); paso = 0; dibujar(); };
$('reproducir').onclick = reproducir;
$('modo-construccion').onclick = () => cambiar({ modo: 'construccion', con_r: false }, 0);
$('modo-busqueda').onclick = () => cambiar({ modo: 'busqueda' }, 0);
$('q1').onclick = () => cambiar({ modo: 'busqueda', q: INICIO.q1 }, 0);
$('q2').onclick = () => cambiar({ modo: 'busqueda', q: INICIO.q2 }, 0);
$('insertar').onclick = () => cambiar(estado.con_r ? { modo: 'busqueda', con_r: false }
                                                   : { modo: 'insercion', con_r: true }, 0);
$('datos').onchange = e => cambiar({ datos: e.target.value }, 0);
for (const id of ['r', 'rho'])
  $(id).oninput = e => cambiar({ [id]: Number(e.target.value) }, estado.modo === 'busqueda' ? 'final' : 0);

// La consulta se mueve de cuarto en cuarto de cuadra para que las cuentas sean exactas.
function llevarConsulta(e) {
  const p = new DOMPoint(e.clientX, e.clientY).matrixTransform($('mapa').getScreenCTM().inverse());
  const limitar = (v, max) => Math.round(Math.min(Math.max(v, 0), max) * 4) / 4;
  const q = [limitar(p.x / MAPA.u + MAPA.x0, 11), limitar(MAPA.y1 - p.y / MAPA.u, 9)];
  if (estado.modo !== 'busqueda' || q.join() !== estado.q.join()) cambiar({ modo: 'busqueda', q }, 'final');
}
$('mapa').onpointerdown = e => { $('mapa').setPointerCapture(e.pointerId); llevarConsulta(e); };
$('mapa').onpointermove = e => { if (e.buttons & 1) llevarConsulta(e); };

addEventListener('keydown', e => {
  if (e.target.matches('input, select')) return;
  if (e.key === 'ArrowRight') { pausar(); mover(1); }
  if (e.key === 'ArrowLeft') { pausar(); mover(-1); }
});

actualizar(0);
