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
