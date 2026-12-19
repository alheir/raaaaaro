const NS = "http://www.w3.org/2000/svg";
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const nro = (x, d = 0) => x == null ? "s/d" : x.toLocaleString("es-AR", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = x => x == null ? "s/d" : x.toLocaleString("es-AR", { maximumFractionDigits: 2 }) + "%";
const plata = x => x == null ? "s/d" : "$ " + x.toLocaleString("es-AR", { maximumFractionDigits: 2 });
const mesDe = p => p.f.slice(0, 7);
const nombreMes = mes => new Date(mes + "-01T12:00").toLocaleDateString("es-AR", { month: "long", year: "numeric" });
const cantidad = n => n === 1 ? "1 aviso" : `${nro(n)} avisos`;
const norm = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const titulo = s => s.toLowerCase().replace(/(^|\s|\()(\p{L})/gu, (_, a, b) => a + b.toUpperCase())
  .replace(/\b(S\.?a\.?u?\.?|S\.?r\.?l\.?)$/i, m => m.toUpperCase());

// Cada rubro tiene una sola magnitud de comparación. Los demás datos son descriptivos.
const RUBROS = {
  prestamos: {
    valor: p => p.cft, log: true, unidad: "CFT máximo", plazo: "plazo",
    termino: n => `${nro(n)} ${n === 1 ? "mes" : "meses"}`,
    fmt: pct, ver: v => "CFT máx. " + pct(v),
    detalle: p => `TEA máx. ${pct(p.tea)}${p.monto > 0 ? ` · hasta ${plata(p.monto)}` : ""}`,
  },
  plazos: {
    valor: p => p.tea, log: false, unidad: "TEA mínima", plazo: "dias",
    termino: n => `Valor ${nro(n)}`,
    fmt: pct, ver: v => "TEA mín. " + pct(v),
    detalle: p => [p.monto > 0 ? `desde ${plata(p.monto)}` : "", esc(p.canal)].filter(Boolean).join(" · "),
  },
  tarjetas: {
    valor: p => p.com, log: true, unidad: "Comisión máxima mensual de mantenimiento",
    fmt: plata, ver: v => plata(v) + " /mes",
    detalle: p => `${esc(p.seg || "")}${p.adel ? ` · adelanto en efectivo hasta ${pct(p.adel)} TEA` : ""}`,
  },
  paquetes: {
    valor: p => p.com, log: true, unidad: "Comisión máxima mensual de mantenimiento",
    fmt: plata, ver: v => plata(v) + " /mes",
    detalle: p => `${esc(p.seg || "")}${p.ingreso ? ` · ingreso mínimo ${plata(p.ingreso)}` : ""}`,
  },
};

// Valores ordenados de mayor a menor. Mismo percentil exclusivo que en bancos.py.
function resumen(vals) {
  const n = vals.length, medio = Math.floor(n / 2);
  const mediana = n % 2 ? vals[medio] : (vals[medio - 1] + vals[medio]) / 2;
  const i = (n + 1) / 20 - 1, j = Math.floor(i);
  const p95 = n >= 20 ? vals[j] + (i - j) * (vals[j + 1] - vals[j]) : Infinity;
  // Si hay muchos empates, el percentil puede coincidir con la propia mediana.
  return { mediana, max: vals[0], min: vals[n - 1], destacar: v => v > mediana && v >= p95 };
}

function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  parent?.appendChild(e);
  return e;
}

function distribucion(cont, vals, cfg, r) {
  const W = 640, H = 90;
  const lo = cfg.log ? Math.log10(r.min) : 0, hi = cfg.log ? Math.log10(r.max) : r.max;
  const x = v => 10 + (W - 20) * ((cfg.log ? Math.log10(v) : v) - lo) / (hi - lo || 1);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: "dist-svg", role: "img",
    "aria-label": `${cfg.unidad}: ${cantidad(vals.length)}; mediana ${cfg.fmt(r.mediana)}` });
  el("line", { x1: 10, x2: W - 10, y1: 44, y2: 44, class: "raya" }, svg);
  vals.forEach((v, i) => el("circle", { cx: x(v), cy: 44 + ((i * 53) % 23 - 11), r: 1.8,
    class: r.destacar(v) ? "esta" : "punto" }, svg));
  el("line", { x1: x(r.mediana), x2: x(r.mediana), y1: 26, y2: 62, class: "mediana" }, svg);
  el("text", { x: Math.max(130, Math.min(W - 130, x(r.mediana))), y: 86, "text-anchor": "middle" }, svg).textContent = "mediana " + cfg.fmt(r.mediana);
  el("text", { x: 10, y: 20 }, svg).textContent = cfg.fmt(r.min);
  el("text", { x: W - 10, y: 20, "text-anchor": "end" }, svg).textContent = cfg.fmt(r.max);
  cont.replaceChildren(svg);
}

function aviso(p, cfg, r) {
  const v = cfg.valor(p), raro = r.destacar(v);
  const etiqueta = r.max === r.min ? "" : v === r.max ? "Valor más alto" : v === r.min ? "Valor más bajo" : "";
  return `<div class="aviso${raro ? " raro" : ""}">
    ${etiqueta ? `<span class="etiqueta">${etiqueta}</span>` : ""}
    <strong>${esc(titulo(p.e))}</strong>
    <span class="producto">${esc(p.n.replace(/[-_]+/g, " "))}</span>
    <span class="cifra-aviso">${cfg.ver(v)}</span>
    ${cfg.plazo ? `<span class="detalle">${cfg.plazo === "plazo" ? "Plazo máximo" : "Plazo mínimo informado"}: ${cfg.termino(p[cfg.plazo])}</span>` : ""}
    <span class="detalle">${cfg.detalle(p)}</span>
    <span class="fecha-aviso">Informado el ${new Date(p.f + "T12:00").toLocaleDateString("es-AR")}</span>
  </div>`;
}

const mes = document.getElementById("mes"), buscar = document.getElementById("buscar");
const encontrados = document.getElementById("encontrados");
const datos = {};
const coincide = (p, q) => !q || norm(p.e).includes(q) || norm(p.n).includes(q);

// El buscador de la tapa puede enlazar una entidad que solo aparece en un mes o plazo anterior.
function opciones(select, filas, clave, texto, q, esMes = false) {
  const grupos = new Map();
  for (const p of filas) {
    const k = clave(p);
    if (!grupos.has(k)) grupos.set(k, { n: 0, hits: 0 });
    const grupo = grupos.get(k);
    grupo.n++;
    if (coincide(p, q)) grupo.hits++;
  }
  const claves = [...grupos.keys()].sort(esMes ? (a, b) => b.localeCompare(a) : (a, b) => a - b);
  const anterior = select.value;
  select.replaceChildren(...claves.map(k => {
    const { n, hits } = grupos.get(k);
    return new Option(`${texto(k)} · ${q ? `${hits} de ` : ""}${cantidad(n)}`, k);
  }));
  select.disabled = !claves.length;
  if (!claves.length) return;
  // Conservá la selección explícita; al entrar, el mes más reciente y el plazo con más avisos.
  if (claves.some(k => String(k) === anterior)) select.value = anterior;
  else {
    const conHits = claves.filter(k => grupos.get(k).hits > 0);
    const candidatas = conHits.length ? conHits : claves;
    select.value = esMes ? candidatas[0] : candidatas.reduce((a, b) =>
      (grupos.get(b).hits || grupos.get(b).n) > (grupos.get(a).hits || grupos.get(a).n) ? b : a);
  }
}

function pintar() {
  const q = norm(buscar.value.trim());
  opciones(mes, Object.values(datos).flat(), mesDe, nombreMes, q, true);
  let total = 0;
  for (const [id, cfg] of Object.entries(RUBROS)) {
    const sec = document.getElementById(id), intro = sec.querySelector(".rubro-intro");
    const dist = sec.querySelector(".dist"), avisos = sec.querySelector(".avisos");
    let grupo = datos[id].filter(p => mesDe(p) === mes.value);
    if (cfg.plazo) {
      const select = document.getElementById(`plazo-${id}`);
      opciones(select, grupo, p => p[cfg.plazo], cfg.termino, q);
      grupo = grupo.filter(p => p[cfg.plazo] === Number(select.value));
    }
    if (!grupo.length) {
      intro.textContent = "Sin avisos comparables para este mes.";
      dist.replaceChildren();
      avisos.replaceChildren();
      continue;
    }
    grupo.sort((a, b) => cfg.valor(b) - cfg.valor(a));
    const vals = grupo.map(cfg.valor), r = resumen(vals);
    intro.textContent = `${nombreMes(mes.value)} · ${cantidad(grupo.length)}. ${cfg.unidad}: mediana ${cfg.fmt(r.mediana)}.`;
    if (r.min !== r.max) distribucion(dist, vals, cfg, r);
    else dist.replaceChildren();

    const hits = grupo.filter(p => coincide(p, q));
    total += hits.length;
    const mostrar = q ? hits.slice(0, 30) : grupo.length <= 9 ? grupo : [...grupo.slice(0, 6), ...grupo.slice(-3)];
    avisos.innerHTML = mostrar.map(p => aviso(p, cfg, r)).join("")
      || `<p class="meta">Sin coincidencias en este grupo.</p>`;
    if (q && hits.length > 30) avisos.innerHTML += `<p class="meta">y ${cantidad(hits.length - 30)} más.</p>`;
  }
  encontrados.textContent = !mes.value ? "No hay avisos para comparar." : q
    ? `${cantidad(total)} en la selección. Los selectores indican las coincidencias en cada opción.` : "";
}

fetch("/data/bancos.json").then(r => {
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}).then(d => {
  for (const [id, cfg] of Object.entries(RUBROS)) {
    datos[id] = d[id].filter(p => Number.isFinite(cfg.valor(p)) && cfg.valor(p) > 0 &&
      /^\d{4}-(0[1-9]|1[0-2])-\d{2}$/.test(p.f) &&
      (!cfg.plazo || (Number.isInteger(p[cfg.plazo]) && p[cfg.plazo] > 0)));
    if (cfg.plazo) document.getElementById(`plazo-${id}`).addEventListener("change", pintar);
  }
  mes.addEventListener("change", pintar);
  function desdeEnlace() {
    buscar.value = new URLSearchParams(location.hash.slice(1)).get("q") || "";
    for (const selector of [mes, ...document.querySelectorAll('select[id^="plazo-"]')]) selector.value = "";
    pintar();
    if (buscar.value) mes.scrollIntoView({ block: "center" });
  }
  desdeEnlace();
  addEventListener("hashchange", () => {
    if (!location.hash || location.hash.startsWith("#q=")) desdeEnlace();
  });
  buscar.disabled = !mes.value;
  let t;
  buscar.addEventListener("input", () => { clearTimeout(t); t = setTimeout(pintar, 150); });
  document.getElementById("generado").textContent =
    `Datos del BCRA consultados el ${new Date(d.generado + "T12:00").toLocaleDateString("es-AR", { dateStyle: "long" })}. Avisos informados desde el ${new Date(d.vigente_desde + "T12:00").toLocaleDateString("es-AR")}.`;
}).catch(() => {
  encontrados.textContent = "No se pudieron cargar los avisos. Probá recargar la página.";
});
