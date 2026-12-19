const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const nro = (x, d = 0) => x.toLocaleString("es-AR", { maximumFractionDigits: d });
const dia = (f, o = { weekday: "long", day: "numeric", month: "long" }) => new Date(f + "T12:00").toLocaleDateString("es-AR", o);
const titulo = s => s.toLowerCase().replace(/(^|\s|\()(\p{L})/gu, (_, a, b) => a + b.toUpperCase());

const nombre = r => r.nombre;
const lugar = r => r.lugar;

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
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Viajes diarios con SUBE en el país">${ticks}<path d="${diario}" class="trazo-dia"/><path d="${prom}" class="trazo"/>${marcas}</svg>`;
}

function barras(r) {
  const max = Math.max(...r.dias, ...r.base, 1), W = 7 * 14;
  const b = (v, i, cls, dx) => `<rect x="${i * 14 + dx}" y="${30 - 30 * v / max}" width="5" height="${30 * v / max}" class="${cls}"/>`;
  return `<svg class="barritas" viewBox="0 0 ${W} 30" role="img" aria-label="Viajes por día: esta semana contra lo habitual">
    ${r.base.map((v, i) => b(v, i, "habitual", 0)).join("")}${r.dias.map((v, i) => b(v, i, "estas", 6)).join("")}</svg>`;
}

function linea(r) {
  const cambio = r.real === 0 ? "sin registros en la semana" : r.rel == null ? "línea nueva o sin historia"
    : `${r.rel > 1 ? "+" : ""}${nro((r.rel - 1) * 100)}% respecto de lo esperado`;
  return `<li><div><strong>${esc(nombre(r))}</strong> <span class="meta">${esc(lugar(r))}</span>
    <span class="empresa">${esc(titulo(r.empresa))}</span></div>
    ${barras(r)}
    <div class="cifras"><b class="${r.rel < 1 ? "rojo" : ""}">${cambio}</b><span class="chico">${nro(r.real)} viajes; lo habitual, ${nro(r.esperado)}</span></div></li>`;
}

fetch("/data/sube.json").then(r => r.json()).then(d => {
  document.getElementById("bajada").textContent =
    `Entre el ${dia(d.semana[0])} y el ${dia(d.semana[6])} se pagaron ${nro(d.viajes_semana / 1e6, 1)} millones de viajes con SUBE en ${nro(d.lineas_activas)} líneas de colectivo, tren y subte. Algunas se salieron de su libreto.`;
  document.getElementById("serie").innerHTML = serie(d.serie, d.dias_raros);
  const r0 = d.dias_raros[0];
  document.getElementById("serie-pie").textContent =
    `La línea gruesa es el promedio de 7 días; la fina, cada día. En rojo, los días con menos viajes en relación con lo habitual para su día de la semana. El más bajo: ${dia(r0.fecha, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}, con ${nro(r0.viajes)} viajes, ${nro(r0.rel * 100)}% de un día normal.`;
  document.getElementById("caidas").innerHTML = d.caidas.map(linea).join("");
  document.getElementById("subas").innerHTML = d.subas.map(linea).join("");
  const tabla = rs => rs.map(r => `<tr><td>${esc(nombre(r))} <span class="meta">${esc(lugar(r))}</span></td><td class="num">${nro(r.por_dia, r.por_dia < 10 ? 1 : 0)}</td></tr>`).join("");
  document.getElementById("mas").innerHTML = tabla(d.mas_usadas);
  document.getElementById("menos").innerHTML = tabla(d.menos_usadas);
  document.getElementById("generado").textContent =
    `Datos del Ministerio de Transporte al ${dia(d.semana[6], { day: "numeric", month: "long", year: "numeric" })}${d.preliminar.length ? "; los de la última semana son preliminares" : ""}. Se actualiza todas las noches.`;
});

// ficha de una línea: /transporte/#linea=<id>
function ficha() {
  const id = decodeURIComponent((location.hash.match(/^#linea=(.+)$/) || [])[1] || "");
  const caja = document.getElementById("ficha");
  if (!id) { caja.hidden = true; return; }
  fetch("/data/sube_lineas.json").then(r => r.json()).then(d => {
    const r = d.lineas.find(x => x.id === id);
    if (!r) { caja.hidden = true; return; }
    caja.innerHTML = `<p class="volanta">Tu línea</p><ol class="lineas">${linea(r)}</ol>
      <p class="chico">Por día, del ${dia(d.semana[0], { day: "numeric", month: "short" })} al ${dia(d.semana[6], { day: "numeric", month: "short" })}: ${r.dias.map(v => nro(v)).join(" · ")}.</p>`;
    caja.hidden = false;
    caja.scrollIntoView({ behavior: "smooth", block: "center" });
  });
}
// buscador: datalist nativo con "nombre · lugar"; el form lleva al hash de la ficha
fetch("/data/sube_lineas.json").then(r => r.json()).then(d => {
  const ids = new Map(d.lineas.map(r => [`${r.nombre} · ${r.lugar}`, r.id]));
  const lista = document.getElementById("lineas-lista");
  for (const k of ids.keys()) lista.append(new Option(k));
  const q = document.getElementById("linea-q");
  document.getElementById("tu-linea").addEventListener("submit", e => {
    e.preventDefault();
    const v = q.value.trim(), n = v.toLowerCase();
    const busca = pre => [...ids].find(([k]) => pre.some(x => k.toLowerCase().startsWith(x)))?.[1];
    const id = ids.get(v) || busca([n + " ·", "línea " + n + " ·"]) || busca([n, "línea " + n]);
    if (id) location.hash = "linea=" + encodeURIComponent(id); else q.setCustomValidity("No encontré esa línea"), q.reportValidity(), q.setCustomValidity("");
  });
});
addEventListener("hashchange", ficha);
ficha();
