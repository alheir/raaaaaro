// Buscador de la tapa: líneas, ríos, bancos y cifras oficiales. Los índices se bajan recién al usarlo.
(() => {
  const input = document.getElementById("busqueda"), lista = document.getElementById("resultados");
  if (!input) return;
  const norm = s => String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const nro = x => x.toLocaleString("es-AR", { maximumFractionDigits: 0 });
  const titulo = s => s.toLowerCase().replace(/(^|\s|\()(\p{L})/gu, (_, a, b) => a + b.toUpperCase());
  let items, anios = [];

  const json = u => fetch(u).then(r => r.ok ? r.json() : null).catch(() => null);
  async function cargar() {
    if (items) return items;
    const [lin, rios, ban, ser, ix] = await Promise.all(["/data/sube_lineas.json", "/data/rios.json", "/data/bancos.json", "/data/series.json", "/data/mesas/indice.json"].map(json));
    anios = (ix || []).map(a => ({ ...a, ds: Object.entries(a.distritos).map(([id, d]) => ({ id, distrito: d, n: norm(d) })) }));
    items = [];
    lin?.lineas.forEach(r => items.push({ tipo: "Transporte", nombre: r.nombre, detalle: `${r.lugar} · ${titulo(r.empresa)} · ${nro(r.real)} viajes en la semana`,
      texto: `${r.nombre} ${r.lugar} ${r.empresa}`, url: `/transporte/#linea=${encodeURIComponent(r.id)}` }));
    rios?.estaciones.forEach(e => items.push({ tipo: "Río", nombre: `${e.rio || "Río"} en ${e.nombre}`,
      detalle: e.pct == null ? "" : `hoy, más alto que el ${nro(e.pct * 100)}% de los días del último año`,
      texto: `${e.rio} ${e.nombre}`, url: `/fuego-y-agua/#${e.lat.toFixed(3)},${e.lon.toFixed(3)}` }));
    if (ban) {
      const n = {};
      for (const k of ["prestamos", "plazos", "tarjetas", "paquetes"]) for (const p of ban[k]) n[p.e] = (n[p.e] || 0) + 1;
      Object.entries(n).forEach(([e, c]) => items.push({ tipo: "Banco", nombre: titulo(e), detalle: `${c} ${c === 1 ? "aviso" : "avisos"} en el BCRA`,
        texto: e, url: `/clasificados/#q=${encodeURIComponent(e)}` }));
    }
    ser?.series.forEach(([id, t, ds, , frec, , z]) => items.push({ tipo: "Cifra oficial", nombre: t, detalle: `${ds} · ${frec}`,
      texto: `${t} ${ds}`, url: `/indicadores/#serie=${encodeURIComponent(id)}`, raro: z != null && Math.abs(z) >= 3 }));
    items.forEach(i => { i.n = norm(i.texto); i.nn = norm(i.nombre); });
    return items;
  }

  // "mesa 1249 formosa 2019": un número de mesa y, opcionalmente, la provincia y el año (si no, 2023)
  function mesas(toks) {
    const a = anios.find(x => toks.includes(String(x.anio))) || anios.find(x => x.anio === 2023);
    const n = toks.find(t => /^\d{1,5}$/.test(t) && t !== String(a?.anio));
    if (!a || !n) return [];
    const resto = toks.filter(t => t !== n && t !== "mesa" && t !== String(a.anio));
    const ds = resto.length ? a.ds.filter(d => resto.every(t => d.n.includes(t))) : a.ds;
    return ds.slice(0, 4).map(d => [resto.length || toks.includes("mesa") ? 5 : 0.5, {
      tipo: "Tu mesa", nombre: `Mesa ${+n}, ${d.distrito}`, detalle: `Elecciones ${a.anio}: cómo votó contra las mesas de su circuito`,
      url: `/elecciones/#mesa=${a.anio}-${d.id}-${+n}` }]);
  }

  function buscar(q) {
    const toks = norm(q).split(/\s+/).filter(Boolean);
    if (!toks.length) return [];
    const res = mesas(toks);
    for (const i of items) {
      if (toks.includes("mesa")) break;
      if (!toks.every(t => i.n.includes(t))) continue;
      // primero lo que coincide con palabras enteras del nombre ("60" -> Línea 60 antes que Línea 160)
      const palabras = i.nn.split(/[^a-z0-9]+/);
      const puntos = toks.reduce((s, t) => s + (palabras.includes(t) ? 3 : i.nn.includes(t) ? 1 : 0), 0) - i.nn.length / 200;
      res.push([puntos, i]);
    }
    res.sort((a, b) => b[0] - a[0]);
    // como mucho cuatro de cada tipo, para que una búsqueda no la copen las series
    const por = {}, out = [];
    for (const [, i] of res) {
      if ((por[i.tipo] = (por[i.tipo] || 0) + 1) <= 4) out.push(i);
      if (out.length === 12) break;
    }
    return out;
  }

  let t;
  input.addEventListener("focus", cargar, { once: true });
  input.addEventListener("input", () => {
    clearTimeout(t);
    t = setTimeout(async () => {
      await cargar();
      const r = buscar(input.value);
      lista.innerHTML = r.map(i => `<li><a href="${i.url}"><span class="tipo">${i.tipo}</span>
        <strong>${esc(i.nombre)}</strong>${i.raro ? ' <span class="rojo">· rara esta semana</span>' : ""}
        <span class="chico">${esc(i.detalle)}</span></a></li>`).join("")
        || (input.value.trim() ? `<li class="chico">Nada con "${esc(input.value)}". Probá con el número de línea, una ciudad, un banco o un indicador.</li>` : "");
    }, 120);
  });
  input.form?.addEventListener("submit", e => {
    e.preventDefault();
    const a = lista.querySelector("a");
    if (a) location.href = a.href;
  });
})();
