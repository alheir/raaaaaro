const NS = "http://www.w3.org/2000/svg";
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const nro = (x, d = 0) => x == null ? "s/d" : x.toLocaleString("es-AR", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = x => nro(x, x < 10 ? 1 : 0) + "%";
const plata = x => x == null ? "s/d" : "$ " + nro(x);
const norm = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const titulo = s => s.toLowerCase().replace(/(^|\s|\()(\p{L})/gu, (_, a, b) => a + b.toUpperCase())
  .replace(/\b(S\.?a\.?u?\.?|S\.?r\.?l\.?)$/i, m => m.toUpperCase());

// Cada rubro: qué número se compara, si más alto es peor, y cómo se escribe el aviso.
const RUBROS = {
  prestamos: {
    valor: p => p.cft, peorSiAlto: true, log: true, unidad: "CFT",
    fmt: pct, ver: v => "CFT " + pct(v),
    detalle: p => `TEA ${pct(p.tea)} · hasta ${plata(p.monto)} · ${nro(p.plazo)} ${p.plazo === 1 ? "mes" : "meses"}`,
    intro: (r, n) => `${nro(n)} avisos vigentes. El costo financiero total máximo mediano es de ${pct(r.mediana)} anual; el 5% más caro supera el ${pct(r.p95)}.`,
  },
  plazos: {
    valor: p => p.tea, peorSiAlto: false, log: false, unidad: "TEA",
    fmt: pct, ver: v => "TEA " + pct(v),
    detalle: p => `desde ${plata(p.monto)} · ${nro(p.dias)} días · ${esc(p.canal || "")}`,
    intro: (r, n) => `${nro(n)} avisos vigentes. La tasa mínima mediana es de ${pct(r.mediana)} anual; la más alta informada, ${pct(r.max)}.`,
  },
  tarjetas: {
    valor: p => p.com, peorSiAlto: true, log: true, unidad: "comisión",
    fmt: plata, ver: v => plata(v) + " /mes",
    detalle: p => `${esc(p.seg || "")}${p.adel ? ` · adelanto en efectivo hasta ${pct(p.adel)} TEA` : ""}`,
    intro: (r, n) => `${nro(n)} avisos vigentes. La comisión máxima mensual de mantenimiento mediana es de ${plata(r.mediana)}; la más alta, ${plata(r.max)}.`,
  },
  paquetes: {
    valor: p => p.com, peorSiAlto: true, log: true, unidad: "comisión",
    fmt: plata, ver: v => plata(v) + " /mes",
    detalle: p => `${esc(p.seg || "")}${p.ingreso ? ` · ingreso mínimo ${plata(p.ingreso)}` : ""}`,
    intro: (r, n) => `${nro(n)} avisos vigentes. La comisión máxima mensual mediana es de ${plata(r.mediana)}; la más alta, ${plata(r.max)}.`,
  },
};
const RESUMEN = { prestamos: "cft", plazos: "plazo_tea", tarjetas: "tarjeta_com", paquetes: "paquete_com" };

function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  parent?.appendChild(e);
  return e;
}

// Todos los avisos del rubro como puntos, con la mediana y el corte del 95%.
function distribucion(cont, filas, cfg, r) {
  const W = 640, H = 90, vals = filas.map(cfg.valor).filter(v => v > 0);
  const lo = cfg.log ? Math.log10(Math.min(...vals)) : 0, hi = cfg.log ? Math.log10(Math.max(...vals)) : Math.max(...vals);
  const x = v => 10 + (W - 20) * ((cfg.log ? Math.log10(v) : v) - lo) / (hi - lo || 1);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: "dist-svg", role: "img",
    "aria-label": `Distribución de ${vals.length} avisos; mediana ${cfg.fmt(r.mediana)}` });
  el("line", { x1: 10, x2: W - 10, y1: 44, y2: 44, class: "raya" }, svg);
  vals.forEach((v, i) => el("circle", { cx: x(v), cy: 44 + ((i * 53) % 23 - 11), r: 1.8,
    class: v >= r.p95 ? "esta" : "punto" }, svg));
  el("line", { x1: x(r.mediana), x2: x(r.mediana), y1: 26, y2: 62, class: "mediana" }, svg);
  el("text", { x: x(r.mediana), y: 86, "text-anchor": "middle" }, svg).textContent = "mediana " + cfg.fmt(r.mediana);
  el("text", { x: 10, y: 20 }, svg).textContent = cfg.fmt(Math.min(...vals));
  el("text", { x: W - 10, y: 20, "text-anchor": "end" }, svg).textContent = cfg.fmt(Math.max(...vals));
  cont.replaceChildren(svg);
}

function aviso(p, cfg, r, etiqueta = "") {
  const v = cfg.valor(p), raro = v >= r.p95;
  return `<div class="aviso${raro ? " raro" : ""}">
    ${etiqueta ? `<span class="etiqueta">${etiqueta}</span>` : ""}
    <strong>${esc(titulo(p.e))}</strong>
    <span class="producto">${esc(p.n.replace(/[-_]+/g, " "))}</span>
    <span class="cifra-aviso">${cfg.ver(v)}</span>
    <span class="detalle">${cfg.detalle(p)}</span>
    <span class="fecha-aviso">Informado el ${new Date(p.f + "T12:00").toLocaleDateString("es-AR")}</span>
  </div>`;
}

let datos;

function pintar(filtro = "") {
  const q = norm(filtro.trim());
  let total = 0;
  for (const [id, cfg] of Object.entries(RUBROS)) {
    const sec = document.getElementById(id), r = datos.resumen[RESUMEN[id]];
    const todas = datos[id];
    const orden = [...todas].sort((a, b) => cfg.valor(b) - cfg.valor(a));
    let html;
    if (q) {
      const hits = orden.filter(p => norm(p.e).includes(q) || norm(p.n).includes(q));
      total += hits.length;
      html = hits.length ? hits.slice(0, 30).map(p => aviso(p, cfg, r)).join("")
        + (hits.length > 30 ? `<p class="meta">y ${hits.length - 30} avisos más.</p>` : "")
        : `<p class="meta">Sin avisos para "${esc(filtro)}" en este rubro.</p>`;
    } else {
      // por defecto: los extremos de cada punta
      const malos = cfg.peorSiAlto ? orden.slice(0, 6) : orden.slice(-3).reverse();
      const buenos = cfg.peorSiAlto ? orden.slice(-3).reverse() : orden.slice(0, 6);
      html = (cfg.peorSiAlto
        ? malos.map((p, i) => aviso(p, cfg, r, i ? "" : "El más caro")).join("") + buenos.map((p, i) => aviso(p, cfg, r, i ? "" : "El más bajo informado")).join("")
        : buenos.map((p, i) => aviso(p, cfg, r, i ? "" : "La tasa más alta")).join("") + malos.map((p, i) => aviso(p, cfg, r, i ? "" : "La más baja informada")).join(""));
    }
    sec.querySelector(".avisos").innerHTML = html;
  }
  document.getElementById("encontrados").textContent = q ? `${nro(total)} avisos encontrados` : "";
}

fetch("/data/bancos.json").then(r => r.json()).then(d => {
  datos = d;
  for (const [id, cfg] of Object.entries(RUBROS)) {
    const sec = document.getElementById(id), r = d.resumen[RESUMEN[id]];
    sec.querySelector(".rubro-intro").textContent = cfg.intro(r, d[id].length);
    distribucion(sec.querySelector(".dist"), d[id], cfg, r);
  }
  // /clasificados/#q=<entidad>: llega desde el buscador de la tapa
  const q = decodeURIComponent((location.hash.match(/^#q=(.+)$/) || [])[1] || "");
  if (q) { document.getElementById("buscar").value = q; pintar(q); document.getElementById("buscar").scrollIntoView({ block: "start" }); }
  else pintar();
  let t;
  document.getElementById("buscar").addEventListener("input", e => { clearTimeout(t); t = setTimeout(() => pintar(e.target.value), 150); });
  document.getElementById("generado").textContent =
    `Datos del BCRA consultados el ${new Date(d.generado + "T12:00").toLocaleDateString("es-AR", { dateStyle: "long" })}. Avisos informados desde el ${new Date(d.vigente_desde + "T12:00").toLocaleDateString("es-AR")}.`;
});
