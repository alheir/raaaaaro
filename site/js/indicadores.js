const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const nro = (x, d) => x.toLocaleString("es-AR", { maximumFractionDigits: d ?? (Math.abs(x) >= 100 ? 0 : 2) });
const signo = x => (x > 0 ? "+" : "") + nro(x, 1);
const fecha = (f, frec) => new Date(f + "T12:00").toLocaleDateString("es-AR",
  frec === "diaria" ? { day: "numeric", month: "long", year: "numeric" } : { month: "long", year: "numeric" });

function linea(serie, W = 320, H = 60) {
  const lo = Math.min(...serie), hi = Math.max(...serie), span = hi - lo || 1;
  const x = i => (W - 8) * i / (serie.length - 1) + 2, y = v => H - 5 - (H - 10) * (v - lo) / span;
  const d = serie.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join("");
  const n = serie.length - 1;
  return `<svg class="linea" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Últimos ${serie.length} valores">
    <path d="${d}"/><circle cx="${x(n)}" cy="${y(serie[n])}" r="4"/></svg>`;
}

fetch("/data/indicadores.json").then(r => r.json()).then(d => {
  document.getElementById("resumen").textContent = `${nro(d.analizadas, 0)} series analizadas. Las ${d.top.length} que más se apartaron, como máximo dos por conjunto de datos:`;
  document.getElementById("lista").innerHTML = d.top.map(s => {
    const u = s.pct ? "%" : "";
    const mov = s.frecuencia === "diaria"
      ? `Variación contra el dato anterior: <b>${signo(s.var)}${u}</b>`
      : `Variación interanual: <b>${signo(s.var)}${u}</b>; en el período anterior era ${signo(s.var_previa)}${u}`;
    return `<li class="indicador">
      <span class="veces">${nro(Math.abs(s.z), 0)}<small>veces lo habitual</small></span>
      <div>
        <p class="volanta">${esc(s.fuente)} · ${esc(s.frecuencia)}</p>
        <h3>${esc(s.titulo)}</h3>
        <p class="dataset">${esc(s.dataset)}</p>
        ${linea(s.serie)}
        <p>Último dato (${fecha(s.fecha, s.frecuencia)}): <b>${nro(s.valor)}</b> ${esc(s.unidades)}. ${mov}.</p>
        <p class="meta"><a href="https://apis.datos.gob.ar/series/api/series/?ids=${encodeURIComponent(s.id)}&format=csv&limit=5000">Datos crudos (CSV)</a></p>
      </div>
    </li>`;
  }).join("");
  document.getElementById("generado").textContent =
    `Calculado el ${new Date(d.generado).toLocaleDateString("es-AR", { dateStyle: "long" })}. Se actualiza una vez por semana.`;
});

// ficha de una serie: /indicadores/#serie=<id>, con los datos en vivo de la API
function ficha() {
  const id = decodeURIComponent((location.hash.match(/^#serie=(.+)$/) || [])[1] || "");
  const caja = document.getElementById("ficha");
  if (!id) { caja.hidden = true; return; }
  caja.hidden = false;
  caja.innerHTML = `<p class="volanta">La serie que buscaste</p><p class="meta">Consultando la API de Series de Tiempo…</p>`;
  caja.scrollIntoView({ behavior: "smooth", block: "center" });
  Promise.all([
    fetch(`https://apis.datos.gob.ar/series/api/series/?ids=${encodeURIComponent(id)}&limit=5000&metadata=full`).then(r => r.json()),
    fetch("/data/series.json").then(r => r.json()).catch(() => null),
  ]).then(([d, idx]) => {
    const m = d.meta[1], datos = d.data.filter(x => x[1] != null), serie = datos.slice(-60).map(x => x[1]);
    const fila = idx?.series.find(x => x[0] === id);
    const ult = datos[datos.length - 1];
    const z = fila?.[6];
    caja.innerHTML = `<p class="volanta">${esc(m.dataset.source || m.dataset.publisher?.name || "")} · ${esc(fila?.[4] || "")}</p>
      <h3>${esc(m.field.description || m.field.title)}</h3>
      <p class="dataset">${esc(m.dataset.title)}</p>
      ${linea(serie)}
      <p>Último dato (${fecha(ult[0], fila?.[4])}): <b>${nro(ult[1])}</b> ${esc(m.field.units || "")}.
        ${z == null ? "" : Math.abs(z) >= 3 ? `<b class="rojo">Su último movimiento fue ${nro(Math.abs(z), 0)} veces más grande que lo habitual.</b>` : "Su último movimiento está dentro de lo habitual."}</p>
      <p class="meta"><a href="https://apis.datos.gob.ar/series/api/series/?ids=${encodeURIComponent(id)}&format=csv&limit=5000">Datos crudos (CSV)</a></p>`;
  }).catch(() => { caja.innerHTML = `<p class="meta">La API de Series de Tiempo no respondió. Probá de nuevo en un rato.</p>`; });
}
addEventListener("hashchange", ficha);
ficha();
