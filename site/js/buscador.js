// Buscador compartido por la tapa y las notas. Ningún índice se baja al abrir el menú.
(() => {
  const norm = s => String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const clave = s => norm(s).replace(/[^a-z0-9]+/g, " ").trim();
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const nro = x => x.toLocaleString("es-AR", { maximumFractionDigits: 0 });
  const titulo = s => s.toLowerCase().replace(/(^|\s|\()(\p{L})/gu, (_, a, b) => a + b.toUpperCase());

  // Compartir tanto el resultado como una descarga en curso; un error no queda cacheado.
  function indice(ruta, preparar) {
    let pedido;
    return () => pedido ??= fetch(`/data/${ruta}.json`).then(r => {
      if (!r.ok) throw new Error(ruta);
      return r.json();
    }).then(preparar).catch(e => { pedido = null; throw e; });
  }

  const lugares = indice("lugares", d => {
    const grupos = new Map();
    const registros = d.lugares.map(([original, zona, tipo, fuente, lat, lon], id) => {
      const [provincia, depto] = d.zonas[zona], base = d.variantes[original] || original;
      const k = clave(base);
      if (!grupos.has(k)) grupos.set(k, []);
      const f = { id, original, base, provincia, depto, lat, lon, tipo: d.tipos[tipo], fuente: d.fuentes[fuente],
        cercanos: d.cercanos[id] || [], n: clave(original), zona: clave(`${provincia} ${depto}`) };
      grupos.get(k).push(f);
      return f;
    });
    // Dar prioridad a los registros cercanos sin descartar homónimos lejanos.
    for (const grupo of grupos.values()) grupo.sort((a, b) => b.cercanos.length - a.cercanos.length);
    const grupo = f => grupos.get(clave(f.base));
    function buscar(q) {
      const k = clave(q);
      if (!k) return [];
      if (grupos.has(k)) return grupos.get(k);
      const toks = k.split(" ");
      return registros.filter(f => toks.some(t => f.n.includes(t)) && toks.every(t => f.n.includes(t) || f.zona.includes(t)))
        .sort((a, b) => Number(b.n.includes(k)) - Number(a.n.includes(k)) || b.cercanos.length - a.cercanos.length || a.n.length - b.n.length);
    }
    return { registros, grupo, buscar };
  });

  const comunes = {
    "Fraxinus pennsylvanica": "fresno americano", "Platanus x acerifolia": "plátano", "Ficus benjamina": "ficus",
    "Tilia x moltkei": "tilo", "Melia azedarach": "paraíso", "Anacardium occidentale": "castaño de cajú",
    "Roystonea regia": "palma real cubana", "Quercus rubra": "roble rojo", "Cajanus cajana": "guandú",
    "Eucalyptus globulus var. globulus": "eucalipto blanco", "Alnus glutinosa": "aliso negro", "Carica Papaya": "papaya"
  };
  const arboles = indice("arboles", d => {
    const ejemplares = d.ejemplares.map(e => {
      const comun = comunes[e.especie] || "", ancla = "arbol=" + clave(e.especie).replace(/ /g, "-");
      const nombre = comun ? `${comun[0].toUpperCase() + comun.slice(1)} · ${e.especie}` : e.especie;
      return { ...e, ancla, tipo: "Árbol", nombre, url: `/arboles/#${ancla}`,
        detalle: `${e.direccion}, comuna ${e.comuna} · Censo 2017–18`,
        n: clave(`árbol ${nombre} ${e.direccion} comuna ${e.comuna}`), nn: clave(nombre) };
    });
    return { ...d, comunes, ejemplares, clave };
  });

  // Los scripts de las notas escuchan este evento antes del pie, sin variables globales.
  document.dispatchEvent(new CustomEvent("raaaaaro:indices", { detail: { lugares, arboles } }));

  function fichas(filas) {
    return filas.map(i => ({ ...i, n: norm(i.texto), nn: norm(i.nombre) }));
  }
  const fuentes = {
    transporte: indice("sube_lineas", d => fichas(d.lineas.map(r => ({
      tipo: "Transporte", nombre: r.nombre, detalle: `${r.lugar} · ${titulo(r.empresa)} · ${r.real ? nro(r.real) + " usos" : "sin registros"} en la semana al ${d.semana[6]}`,
      texto: `${r.nombre} ${r.lugar} ${r.empresa}`, url: `/transporte/#linea=${encodeURIComponent(r.id)}`
    })))),
    ríos: indice("rios", d => fichas(d.estaciones.filter(e => Number.isFinite(e.lat) && Number.isFinite(e.lon)).map(e => ({
      tipo: "Río", nombre: `${e.rio || "Río"} en ${e.nombre}`,
      detalle: `${e.fecha || "Sin fecha"}${e.pct == null ? "" : ` · percentil ${nro(e.pct * 100)} del último año`}`,
      texto: `${e.rio} ${e.nombre}`, url: `/fuego-y-agua/#${e.lat.toFixed(3)},${e.lon.toFixed(3)}`
    })))),
    bancos: indice("bancos", d => {
      const n = Object.create(null);
      for (const k of ["prestamos", "plazos", "tarjetas", "paquetes"]) for (const p of d[k]) n[p.e] = (n[p.e] || 0) + 1;
      return fichas(Object.entries(n).map(([e, c]) => ({ tipo: "Banco", nombre: titulo(e), detalle: `${c} ${c === 1 ? "aviso" : "avisos"} en el BCRA`,
        texto: e, url: `/clasificados/#q=${encodeURIComponent(e)}` })));
    }),
    indicadores: indice("series", d => fichas(d.series.map(([id, t, ds, , frec, , z]) => ({
      tipo: "Cifra oficial", nombre: t, detalle: `${ds} · ${frec}`, texto: `${t} ${ds}`,
      url: `/indicadores/#serie=${encodeURIComponent(id)}`, raro: z != null && Math.abs(z) >= 3
    })))),
    árboles: () => arboles().then(d => d.ejemplares),
    lugares,
    mesas: indice("mesas/indice", ix => ix.map(a => ({
      ...a, ds: Object.entries(a.distritos).map(([id, d]) => ({ id, distrito: d, n: norm(d) }))
    })))
  };

  // "mesa 1249 formosa 2019": un número de mesa y, opcionalmente, la provincia y el año (si no, 2023)
  function mesas(toks, anios) {
    const a = anios.find(x => toks.includes(String(x.anio))) || anios.find(x => x.anio === 2023);
    const n = toks.find(t => /^\d{1,5}$/.test(t) && t !== String(a?.anio));
    if (!a || !n) return [];
    const resto = toks.filter(t => t !== n && t !== "mesa" && t !== String(a.anio));
    const ds = resto.length ? a.ds.filter(d => resto.every(t => d.n.includes(t))) : a.ds;
    return ds.slice(0, 4).map(d => [resto.length || toks.includes("mesa") ? 5 : 0.5, {
      tipo: "Tu mesa", nombre: `Mesa ${+n}, ${d.distrito}`, detalle: `Elecciones ${a.anio}: resultados de la mesa y comparación con su circuito`,
      url: `/elecciones/#mesa=${a.anio}-${d.id}-${+n}` }]);
  }

  function sugerirLugares(indice, q) {
    const coincidencias = indice.buscar(q);
    if (!coincidencias.length) return [];
    const primero = coincidencias[0], grupo = indice.grupo(primero);
    const unNombre = coincidencias.every(f => indice.grupo(f) === grupo);
    const todos = unNombre ? grupo : coincidencias;
    const url = nombre => `/geografia/#lugar=${encodeURIComponent(nombre)}`;
    const res = coincidencias.slice(0, 3).map(f => ({
      tipo: "Lugar", nombre: titulo(f.original),
      detalle: `${[f.depto, f.provincia].filter(Boolean).join(", ")} · ${f.tipo} · ${f.fuente} · registro ${f.id + 1}`,
      url: `${url(titulo(f.base))}&registro=${f.id + 1}`
    }));
    const provincias = new Set(todos.map(f => f.provincia)).size;
    if (todos.length > 1) res.push({
      tipo: "Geografía", nombre: "Ver los otros", url: url(unNombre ? titulo(primero.base) : q),
      detalle: `${nro(todos.length)} registros en ${provincias} ${provincias === 1 ? "provincia" : "provincias"} · ${unNombre ? titulo(primero.base) : q}`
    });
    const puntos = clave(q) === clave(primero.base) ? 10 : clave(q).split(" ").reduce((s, t) => s + (primero.n.includes(t) ? 2 : 0), 0);
    return res.map(i => [puntos, i]);
  }

  async function buscar(q) {
    const toks = norm(q).split(/\s+/).filter(Boolean);
    const usar = toks.includes("mesa") && /\d/.test(q) ? ["mesas"] : Object.keys(fuentes).filter(k =>
      (k !== "mesas" || /\d/.test(q)) && (k !== "lugares" || /[a-z]/.test(norm(q))));
    const datos = await Promise.allSettled(usar.map(k => fuentes[k]()));
    const res = [], errores = [];
    for (const [j, dato] of datos.entries()) {
      const k = usar[j];
      if (dato.status === "rejected") { errores.push(k); continue; }
      if (k === "mesas") { res.push(...mesas(toks, dato.value)); continue; }
      if (k === "lugares") { res.push(...sugerirLugares(dato.value, q)); continue; }
      const terminos = k === "árboles" ? clave(q).split(" ").filter(Boolean) : toks;
      for (const i of dato.value) {
        if (!terminos.length || !terminos.every(t => i.n.includes(t))) continue;
        // Primero palabras enteras ("60" -> Línea 60 antes que Línea 160).
        const palabras = i.nn.split(/[^a-z0-9]+/);
        const calle = k === "árboles" && clave(i.direccion).startsWith(terminos.join(" ") + " ");
        const puntos = calle ? 11 : terminos.reduce((s, t) => s + (palabras.includes(t) ? 3 : i.nn.includes(t) ? 1 : 0), 0) - i.nn.length / 200;
        res.push([puntos, i]);
      }
    }
    res.sort((a, b) => b[0] - a[0]);
    // como mucho cuatro de cada tipo, para que una búsqueda no la copen las series
    const por = {}, out = [];
    for (const [, i] of res) {
      if ((por[i.tipo] = (por[i.tipo] || 0) + 1) <= 4) out.push(i);
      if (out.length === 12) break;
    }
    return { out, errores };
  }

  let plegable;
  if (!document.getElementById("busqueda")) {
    const cab = document.querySelector("nav.indice") || document.querySelector(".cabezal");
    if (!cab) return;
    plegable = document.createElement("details");
    plegable.className = "buscador-notas";
    plegable.innerHTML = `<summary class="meta">Buscar en el diario <kbd>/</kbd></summary>
      <form class="buscador-tapa" role="search">
        <label for="busqueda" class="meta">Buscá lo tuyo</label>
        <input id="busqueda" type="search" autocomplete="off" placeholder="Lugar, árbol, mesa, colectivo, río, banco…">
        <ul id="resultados" class="resultados"></ul>
      </form>`;
    cab.after(plegable);
  }
  const input = document.getElementById("busqueda"), lista = document.getElementById("resultados");
  const form = input.form;
  input.setAttribute("role", "combobox");
  input.setAttribute("aria-controls", lista.id);
  input.setAttribute("aria-autocomplete", "list");
  input.setAttribute("aria-expanded", "false");
  lista.setAttribute("role", "listbox");
  lista.setAttribute("aria-label", "Sugerencias");
  const estado = document.createElement("span");
  estado.className = "estado-busqueda";
  estado.setAttribute("role", "status");
  form.append(estado);
  const ejemplos = [
    { tipo: "Lugar", nombre: "Las Palmitas", detalle: "Catamarca y Santiago del Estero · Ver los otros", url: "/geografia/#lugar=Las%20Palmitas" },
    { tipo: "Lugar", nombre: "Bella Vista", detalle: "32 registros en 16 provincias", url: "/geografia/#lugar=Bella%20Vista" },
    { tipo: "Árbol", nombre: "Castaño de cajú", detalle: "Gaona Av. 3242 · Censo 2017–18", url: "/arboles/#arbol=anacardium-occidentale" }
  ];
  let activo = -1, turno = 0, demora;
  function pintar(filas, mensaje = "") {
    activo = -1;
    input.removeAttribute("aria-activedescendant");
    input.setAttribute("aria-expanded", String(!!(filas.length || mensaje)));
    lista.innerHTML = filas.map((i, j) => `<li role="presentation"><a id="sugerencia-${j}" href="${esc(i.url)}" role="option" aria-selected="false" tabindex="-1">
      <span class="tipo">${esc(i.tipo)}</span><strong>${esc(i.nombre)}${i.raro ? ' <span class="rojo">· inusual en el último cálculo</span>' : ""}</strong>
      <span class="chico">${esc(i.detalle)}</span></a></li>`).join("") +
      (mensaje ? `<li class="chico" role="presentation">${esc(mensaje)}</li>` : "");
    lista.scrollTop = 0;
    estado.textContent = [filas.length ? `${filas.length} sugerencias.` : "", mensaje].join(" ");
  }
  function cerrar() {
    clearTimeout(demora);
    turno++;
    pintar([]);
  }
  async function actualizar(abrir = false) {
    clearTimeout(demora);
    const actual = ++turno, q = input.value.trim();
    if (!q) return pintar(ejemplos, "Escribí para buscar · ↑ ↓ para elegir · Intro para abrir");
    if (!abrir && q.length === 1 && !/\d/.test(q)) return pintar([], "Seguí escribiendo o presioná Intro para buscar.");
    pintar([], "Buscando…");
    const { out, errores } = await buscar(q);
    if (actual !== turno) return;
    const aviso = errores.length ? `No se pudo consultar: ${errores.join(", ")}.` : "";
    pintar(out, out.length || aviso ? aviso : `Nada con «${q}». Probá con un lugar, una calle, una línea o un banco.`);
    if (abrir) lista.querySelector("a")?.click();
  }
  input.addEventListener("focus", () => actualizar());
  input.addEventListener("input", () => {
    cerrar();
    demora = setTimeout(actualizar, 140);
  });
  input.addEventListener("keydown", e => {
    if (e.isComposing) return;
    if (e.key === "Escape") {
      e.preventDefault();
      if (!lista.firstChild && plegable) {
        plegable.open = false;
        plegable.querySelector("summary").focus();
      }
      cerrar();
    } else if (e.key === "ArrowUp" || e.key === "ArrowDown") {
      e.preventDefault();
      const opciones = lista.querySelectorAll("a");
      if (!opciones.length) return actualizar();
      opciones[activo]?.setAttribute("aria-selected", "false");
      activo = e.key === "ArrowDown" ? (activo + 1) % opciones.length : (activo <= 0 ? opciones.length : activo) - 1;
      const a = opciones[activo];
      a.setAttribute("aria-selected", "true");
      input.setAttribute("aria-activedescendant", a.id);
      a.scrollIntoView({ block: "nearest" });
    }
  });
  form.addEventListener("submit", e => {
    e.preventDefault();
    if (activo < 0 && !input.value.trim()) return;
    const a = lista.querySelectorAll("a")[Math.max(activo, 0)];
    if (a) a.click(); else actualizar(true);
  });
  lista.addEventListener("mousedown", e => { if (e.target.closest("a")) e.preventDefault(); });
  lista.addEventListener("click", e => {
    const a = e.target.closest("a");
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    const destino = a.href;
    cerrar();
    if (plegable) plegable.open = false;
    if (destino === location.href) window.dispatchEvent(new HashChangeEvent("hashchange"));
    else location.href = destino;
  });
  form.addEventListener("focusout", e => { if (!form.contains(e.relatedTarget)) cerrar(); });
  document.addEventListener("keydown", e => {
    if (e.key !== "/" || e.ctrlKey || e.altKey || e.metaKey || e.isComposing ||
        e.target.isContentEditable || e.target.closest("input,textarea,select")) return;
    e.preventDefault();
    if (plegable) plegable.open = true;
    input.focus();
  });
  plegable?.addEventListener("toggle", () => {
    if (plegable.open) input.focus(); else cerrar();
  });
})();
