const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const nro = (x, d = 0) => Number.isFinite(x) ? x.toLocaleString("es-AR", { maximumFractionDigits: d }) : "—";
const dia = (f, o = { weekday: "long", day: "numeric", month: "long" }) => new Date(f + "T12:00").toLocaleDateString("es-AR", o);
const titulo = s => s.toLowerCase().replace(/(^|\s|\()(\p{L})/gu, (_, a, b) => a + b.toUpperCase());

const el = id => document.getElementById(id);
const semanaValida = d => Array.isArray(d?.semana) && d.semana.length === 7 && d.semana.every(f => Number.isFinite(Date.parse(f)));
const enlace = (a, b) => `#linea=${encodeURIComponent(a.id)}` + (b ? `&comparar=${encodeURIComponent(b.id)}` : "");
const nombre = r => r.id ? `<a href="${enlace(r)}">${esc(r.nombre)}</a>` : esc(r.nombre);
const porcentaje = ratio => `${ratio > 1 ? "+" : ""}${nro((ratio - 1) * 100, 1)}%`;

function serie(puntos, raros) {
  const W = 760, H = 220, P = 34;
  const max = Math.max(...puntos.map(p => p[1]));
  const x = i => P + (W - P - 6) * i / (puntos.length - 1), y = v => H - 22 - (H - 40) * v / max;
  const camino = vs => vs.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join("");
  const diario = camino(puntos.map(p => p[1]));
  // promedio móvil de 7 días: la línea que se lee; el diario queda de fondo
  const prom = camino(puntos.map((_, i) => { const w = puntos.slice(Math.max(0, i - 3), i + 4); return w.reduce((a, p) => a + p[1], 0) / w.length; }));
  const idx = Object.fromEntries(puntos.map((p, i) => [p[0], i]));
  const usados = [];
  const marcas = raros.filter(r => r.fecha in idx).slice(0, 6).map(r => {
    const i = idx[r.fecha], cx = x(i), libre = usados.every(u => Math.abs(u - cx) > 48);
    if (libre) usados.push(cx);
    return `<circle cx="${cx}" cy="${y(r.viajes)}" r="4" class="esta"/>` +
      (libre ? `<text x="${cx}" y="${H - 6}" text-anchor="middle">${dia(r.fecha, { day: "numeric", month: "short" })}</text>` : "");
  }).join("");
  const ticks = [0.25, 0.5, 0.75, 1].map(f => `<line x1="${P}" x2="${W}" y1="${y(max * f)}" y2="${y(max * f)}" class="raya"/><text x="${P - 4}" y="${y(max * f) + 4}" text-anchor="end">${nro(max * f / 1e6, 0)} M</text>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Usos diarios de SUBE en el país">${ticks}<path d="${diario}" class="trazo-dia"/><path d="${prom}" class="trazo"/>${marcas}</svg>`;
}

function barras(r) {
  if (!r.dias?.length || !r.base?.length) return "<span></span>";
  const max = Math.max(...r.dias, ...r.base, 1), W = 7 * 14;
  const b = (v, i, cls, dx) => `<rect x="${i * 14 + dx}" y="${30 - 30 * v / max}" width="5" height="${30 * v / max}" class="${cls}"/>`;
  return `<svg class="barritas" viewBox="0 0 ${W} 30" role="img" aria-label="Usos por día: esta semana contra lo habitual">
    ${r.base.map((v, i) => b(v, i, "habitual", 0)).join("")}${r.dias.map((v, i) => b(v, i, "estas", 6)).join("")}</svg>`;
}

function linea(r, prefijo = "", enlazar = true) {
  const cruda = r.rel_cruda ?? (r.esperado > 0 ? r.real / r.esperado : null);
  let cifras;
  if (!r.real) {
    cifras = `<b>Sin registros esta semana</b><span class="chico">Lo habitual: ${nro(r.esperado)} usos</span>`;
  } else {
    cifras = `<span>${nro(r.real)} usos · habitual: ${nro(r.esperado)}</span>`;
    cifras += cruda == null ? `<span class="chico">Sin base histórica para comparar</span>` :
      `<span>Variación sin ajuste: ${porcentaje(cruda)}</span>
       <b class="${r.rel != null && r.rel < 1 ? "rojo" : ""}">Con ajuste provincial: ${r.rel == null ? "sin dato" : porcentaje(r.rel)}</b>`;
  }
  return `<li><div><strong>${prefijo}${enlazar ? nombre(r) : esc(r.nombre)}</strong> <span class="meta">${esc(r.lugar)}</span>
    <span class="empresa">${esc(titulo(r.empresa || ""))}</span></div>
    ${barras(r)}
    <div class="cifras">${cifras}</div></li>`;
}

function rankings(d, lineas) {
  // El resumen viejo mezclaba ausencias y caídas antes de recortar. Solo las
  // fichas completas de esa misma semana permiten reconstruir los totales.
  if (!d.totales && lineas.length) {
    const base = lineas.filter(r => r.esperado >= 7000);
    const activas = base.filter(r => r.real > 0 && r.rel != null);
    const caidas = activas.filter(r => r.rel < 0.8).sort((a, b) => a.rel - b.rel);
    const subas = activas.filter(r => r.rel > 1.25).sort((a, b) => b.rel - a.rel);
    const sin_registros = base.filter(r => r.real === 0).sort((a, b) => b.esperado - a.esperado);
    return { caidas, subas, sin_registros, totales: {
      caidas: caidas.length, subas: subas.length, sin_registros: sin_registros.length
    } };
  }
  const caidas = d.caidas || [];
  return {
    totales: d.totales,
    caidas: caidas.filter(r => r.real > 0),
    subas: d.subas || [],
    sin_registros: d.sin_registros || caidas.filter(r => r.real === 0)
  };
}

function resumen(d, lineas) {
  if (!semanaValida(d) || !d.viajes_semana) {
    el("bajada").textContent = d ? "Todavía no hay datos de SUBE para esta semana." : "No se pudo cargar el resumen de SUBE. Volvé a intentar más tarde.";
    return;
  }
  el("bajada").textContent =
    `Entre el ${dia(d.semana[0])} y el ${dia(d.semana[6])} se registraron ${nro(d.viajes_semana)} usos de la SUBE en ${nro(d.lineas_activas)} líneas de todo el país.`;
  const grupos = rankings(d, lineas), t = grupos.totales;
  el("totales").textContent = t
    ? `Con ajuste provincial: ${nro(t.caidas)} caídas y ${nro(t.subas)} subas. Líneas sin registros: ${nro(t.sin_registros)}.`
    : "Solo hay ejemplos disponibles; faltan los totales de la semana.";
  for (const k of ["caidas", "subas", "sin_registros"]) {
    el(k).innerHTML = grupos[k].slice(0, 15).map(r => linea(r, "", lineas.length > 0)).join("") || `<li>Sin casos para mostrar.</li>`;
  }

  const raros = d.dias_raros || [], r0 = raros[0];
  if (d.serie?.length >= 2 && d.serie.some(p => p[1] > 0)) {
    el("serie").innerHTML = serie(d.serie, raros);
    el("serie-pie").textContent = "La línea gruesa es el promedio de 7 días; la fina, cada día." +
      (r0 ? ` En rojo se destacan las mayores bajas. Para calcularlas se comparan los lunes con otros lunes, los martes con otros martes y así sucesivamente. La mayor caída se registró el ${dia(r0.fecha, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}, con ${nro(r0.viajes)} usos, el ${nro(r0.rel * 100)}% de lo habitual.` : "");
  } else {
    el("serie-pie").textContent = "No hay datos suficientes para dibujar la serie.";
  }
  // Las tablas de promedios no traen id; la clave de origen incluye la empresa.
  const clave = r => JSON.stringify([r.empresa, r.linea, r.provincia, r.municipio]);
  const fichas = new Map(lineas.map(r => [clave(r), r]));
  const tabla = rs => (rs || []).map(r => `<tr><td>${nombre(fichas.get(clave(r)) || r)} <span class="meta">${esc(r.lugar)}</span></td><td class="num">${nro(r.por_dia, r.por_dia < 10 ? 1 : 0)}</td></tr>`).join("") || `<tr><td colspan="2">Sin datos.</td></tr>`;
  el("mas").innerHTML = tabla(d.mas_usadas);
  el("menos").innerHTML = tabla(d.menos_usadas);
  el("generado").textContent =
    `Datos del Ministerio de Transporte al ${dia(d.semana[6], { day: "numeric", month: "long", year: "numeric" })}${d.preliminar?.length ? "; los de la última semana son preliminares" : ""}. Se actualiza todas las noches.`;
  document.querySelectorAll("[data-resumen]").forEach(s => { s.hidden = false; });
}

function ficha(semana, a, b) {
  const caja = el("ficha");
  caja.hidden = !a;
  if (!a) return;
  const filas = b ? [a, b] : [a];
  const usos = (r, i) => r.dias?.[i] ? nro(r.dias[i]) : "—";
  caja.innerHTML = `<p class="volanta">${b ? "Comparación" : "Tu línea"} · ${dia(semana[0])} al ${dia(semana[6])}</p>
    <ol class="lineas">${filas.map((r, i) => linea(r, b ? (i ? "B · " : "A · ") : "")).join("")}</ol>
    <table><thead><tr><th>Día</th><th class="num">Usos${b ? " A" : ""}</th>${b ? '<th class="num">Usos B</th>' : ""}</tr></thead>
    <tbody>${semana.map((f, i) => `<tr><td>${dia(f, { weekday: "short", day: "numeric", month: "short" })}</td>${filas.map(r => `<td class="num">${usos(r, i)}</td>`).join("")}</tr>`).join("")}</tbody></table>
    <p class="chico">— Sin usos registrados.</p>
    <a href="${esc(enlace(a, b))}">${b ? "Enlace a la comparación" : "Enlace a la ficha"}</a>
    ${b ? ` · <a href="${enlace(a)}">Quitar comparación</a>` : ""}`;
  el("tu-linea").scrollIntoView({ block: "start" });
}

function buscador(d, distinta) {
  const estado = el("estado-lineas");
  if (!semanaValida(d) || !d.lineas?.length) {
    estado.textContent = d ? "No hay fichas de líneas para esta semana." : "No se pudieron cargar las fichas. Volvé a intentar más tarde.";
    return;
  }
  const q = el("linea-q"), otra = el("comparar-q");
  const porId = new Map(d.lineas.map(r => [r.id, r]));
  const etiquetas = new Map(), opciones = new Map();
  const etiqueta = r => `${r.nombre} · ${r.lugar}`;
  const repetidas = new Set(), vistas = new Set();
  for (const r of d.lineas) {
    if (vistas.has(etiqueta(r))) repetidas.add(etiqueta(r));
    vistas.add(etiqueta(r));
  }
  for (const r of d.lineas) {
    let texto = etiqueta(r);
    if (repetidas.has(texto)) texto += ` · ${r.empresa}`;
    if (opciones.has(texto)) texto += ` · ${r.id}`;
    opciones.set(texto, r);
    etiquetas.set(r.id, texto);
    el("lineas-lista").append(new Option(texto, texto));
  }
  q.disabled = otra.disabled = el("ver-lineas").disabled = false;
  const aviso = distinta ? "El resumen y las fichas tienen fechas distintas. La comparación usa la semana indicada en la ficha." : "";
  function mostrar() {
    const hash = new URLSearchParams(location.hash.slice(1));
    const a = porId.get(hash.get("linea")), b = porId.get(hash.get("comparar"));
    q.value = etiquetas.get(a?.id) || "";
    otra.value = b && b !== a ? etiquetas.get(b.id) : "";
    estado.textContent = hash.has("linea") && !a ? "No encontré esa línea para esta semana."
      : hash.has("comparar") && (!b || b === a) ? "Elegí una segunda línea distinta y disponible esta semana." : aviso;
    ficha(d.semana, a, a !== b ? b : null);
  }
  function error(campo, mensaje) {
    campo.setCustomValidity(mensaje);
    campo.reportValidity();
    campo.setCustomValidity("");
  }
  function buscar(campo) {
    const v = campo.value.trim();
    if (opciones.has(v)) return opciones.get(v);
    const n = v.toLowerCase();
    const coincide = texto => texto && [n, `línea ${n}`].includes(texto.toLowerCase());
    const candidatas = n ? d.lineas.filter(r => coincide(r.nombre) || coincide(etiqueta(r))) : [];
    if (candidatas.length === 1) return candidatas[0];
    error(campo, candidatas.length ? "Hay varias líneas con ese nombre. Elegí una de la lista." : "No encontré esa línea. Elegí una de la lista.");
  }
  el("tu-linea").addEventListener("submit", e => {
    e.preventDefault();
    const a = buscar(q);
    if (!a) return;
    const b = otra.value.trim() ? buscar(otra) : null;
    if (b === undefined) return;
    if (a === b) return error(otra, "Elegí una línea distinta para comparar.");
    const hash = enlace(a, b);
    if (location.hash === hash) mostrar();
    else location.hash = hash;
  });
  addEventListener("hashchange", mostrar);
  mostrar();
}

const cargar = url => fetch(url).then(r => r.ok ? r.json() : null).catch(() => null);
Promise.all([cargar("/data/sube.json"), cargar("/data/sube_lineas.json")]).then(([d, fichas]) => {
  const distinta = semanaValida(d) && semanaValida(fichas) && d.semana.join() !== fichas.semana.join();
  resumen(d, !distinta && semanaValida(fichas) ? fichas.lineas || [] : []);
  buscador(fichas, distinta);
});
