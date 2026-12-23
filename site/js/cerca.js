// Cargar antes de buscador.js para compartir el índice de la BAHRA con Geografía.
(() => {
  const input = document.getElementById("cerca-q"), salida = document.getElementById("cerca-resultado");
  if (!input || !salida) return;
  const RADIO = 50; // km en línea recta, como el radio de Fuego y agua
  const zona = f => [f.depto, f.provincia].filter(Boolean).join(", ");
  const registro = f => `${encodeURIComponent(f.base)}&registro=${f.id + 1}`;
  const punto = f => Number.isFinite(f?.lat) && Math.abs(f.lat) <= 90 && Number.isFinite(f.lon) && Math.abs(f.lon) <= 180;

  function nodo(tipo, ...contenido) {
    const el = document.createElement(tipo);
    el.append(...contenido);
    return el;
  }

  function enlace(url, ...contenido) {
    const a = nodo("a", ...contenido);
    a.href = url;
    return a;
  }

  function km(a, b) {
    const r = Math.PI / 180;
    const h = Math.sin((a.lat - b.lat) * r / 2) ** 2 +
      Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((a.lon - b.lon) * r / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(Math.min(h, 1)));
  }
  const distancia = d => d < 1 ? `${Math.round(d * 1000)} m` : `${d.toLocaleString("es-AR", { maximumFractionDigits: 1 })} km`;

  let pedido;
  async function estaciones() {
    const r = await fetch("/data/rios.json", { signal: AbortSignal.timeout?.(20000) });
    if (!r.ok) throw Error("INA");
    const { estaciones } = await r.json();
    return estaciones.filter(e => punto(e) && e.nombre && Number.isFinite(e.altura) &&
      /^\d{4}-\d{2}-\d{2}$/.test(e.fecha) && Number.isFinite(Date.parse(e.fecha)) &&
      new Date(e.fecha).toISOString().startsWith(e.fecha));
  }

  // Cada búsqueda tiene su propio panel: una respuesta tardía no pisa otra localidad.
  async function rios(f, panel) {
    let datos;
    try {
      datos = await (pedido ??= estaciones());
    } catch {
      pedido = null;
      panel.textContent = "No se pudieron cargar las mediciones del INA. Volvé a buscar para reintentar.";
      return;
    }
    const cerca = datos.map(e => ({ e, d: km(f, e) })).filter(x => x.d <= RADIO).sort((a, b) => a.d - b.d);
    if (!cerca.length) {
      panel.textContent = datos.length ? "No hay mediciones en ese radio según el parte disponible."
        : "El parte del INA no tiene mediciones utilizables.";
      return;
    }
    const lista = nodo("ul");
    const historia = await historiaRio.cargar();
    for (const { e, d } of cerca.slice(0, 3)) {
      const fecha = nodo("time", e.fecha.split("-").reverse().join("/"));
      fecha.dateTime = e.fecha;
      const altura = e.altura.toLocaleString("es-AR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      const percentil = Number.isFinite(e.pct) && e.pct >= 0 && e.pct <= 1
        ? ` · percentil ${Math.round(e.pct * 100)} del último año` : "";
      const item = nodo("li", nodo("strong", e.nombre), ` · a ${distancia(d)}`,
        nodo("small", `Altura media: ${altura} m el `, fecha, percentil));
      const frase = historiaRio.frase(historia, e);
      if (frase) item.append(nodo("small", frase));
      lista.append(item);
    }
    panel.replaceChildren(lista);
    if (cerca.length > 3) panel.append(nodo("small", `Las tres más cercanas de ${cerca.length} con datos en ese radio.`));
  }

  let pedidoNafta;
  async function surtidores() {
    const r = await fetch("/data/surtidores.json", { signal: AbortSignal.timeout?.(20000) });
    if (!r.ok) throw Error("Energía");
    // El archivo se renueva con cada publicación, no cada noche: acá se vuelve a controlar la antigüedad.
    const desde = new Date(Date.now() - 90 * 864e5).toISOString().slice(0, 10);
    return (await r.json()).estaciones
      .map(([bandera, direccion, localidad, lat, lon, precio, fecha]) => ({ bandera, direccion, localidad, lat, lon, precio, fecha }))
      .filter(e => punto(e) && e.precio > 0 && /^\d{4}-\d{2}-\d{2}$/.test(e.fecha) && e.fecha >= desde);
  }

  async function nafta(f, panel) {
    let datos;
    try {
      datos = await (pedidoNafta ??= surtidores());
    } catch {
      pedidoNafta = null;
      panel.textContent = "No se pudieron cargar los precios de la Secretaría de Energía. Volvé a buscar para reintentar.";
      return;
    }
    const cerca = datos.map(e => ({ e, d: km(f, e) })).filter(x => x.d <= RADIO).sort((a, b) => a.d - b.d);
    if (!cerca.length) {
      panel.textContent = "Ninguna estación de servicio de ese radio informó precios en los últimos 90 días.";
      return;
    }
    const barata = cerca.reduce((a, b) => b.e.precio < a.e.precio ? b : a);
    const item = (rotulo, { e, d }) => {
      const fecha = nodo("time", e.fecha.split("-").reverse().join("/"));
      fecha.dateTime = e.fecha;
      return nodo("li", nodo("strong", `$ ${e.precio.toLocaleString("es-AR")}`), ` · ${rotulo}, a ${distancia(d)}`,
        nodo("small", `${e.bandera}, ${e.direccion}, ${e.localidad}. Precio vigente desde el `, fecha));
    };
    panel.replaceChildren(barata === cerca[0]
      ? nodo("ul", item(cerca.length > 1 ? "la más cercana y la de menor precio" : "la única con datos", barata))
      : nodo("ul", item("la más cercana", cerca[0]), item("la de menor precio", barata)));
    panel.append(nodo("small", `${cerca.length === 1 ? "Una estación informó" : `${cerca.length} estaciones informaron`} precios en los últimos 90 días; no son todas las que hay. Pueden haber cambiado.`));
  }

  function ficha(f, grupo) {
    const titulo = nodo("h3", f.original);
    const lugar = nodo("div", titulo, nodo("p", zona(f)),
      nodo("small", `${f.tipo} · registro ${f.id + 1} de esta copia de la BAHRA`));
    const otros = grupo.filter(g => g.provincia !== f.provincia);
    const n = new Set(otros.map(g => g.provincia)).size;
    if (n) {
      const texto = nodo("p", `El mismo nombre base figura en ${n === 1 ? "otra provincia" : `otras ${n} provincias`}.`);
      const vecino = punto(f) && otros.filter(punto).sort((a, b) => km(f, a) - km(f, b))[0];
      if (vecino) texto.append(" El registro más cercano de esas provincias está en ",
        enlace(`#cerca=${registro(vecino)}`, zona(vecino)), `, a ${distancia(km(f, vecino))}.`);
      lugar.append(texto);
    } else {
      lugar.append(nodo("p", "En la BAHRA este nombre no figura en otras provincias."));
    }
    lugar.append(enlace(`/geografia/#lugar=${registro(f)}`, "Ver ficha en Geografía"));
    const columnas = nodo("div", lugar);
    columnas.className = "cerca-ficha";
    if (punto(f)) {
      const panel = nodo("div", "Buscando mediciones del INA…");
      const precios = nodo("div", "Buscando precios de la nafta…"), titulo = nodo("h4", `Nafta súper a ${RADIO} km o menos`);
      titulo.className = "cerca-nafta";
      columnas.append(nodo("div", nodo("h4", `Estaciones del INA a ${RADIO} km o menos`), panel,
        enlace(`/fuego-y-agua/#${f.lat.toFixed(3)},${f.lon.toFixed(3)}`, "Ver la zona en Fuego y agua"),
        titulo, precios,
        nodo("small", "Distancias en línea recta desde el punto de la BAHRA.")));
      rios(f, panel);
      nafta(f, precios);
    } else {
      columnas.append(nodo("p", "Sin coordenadas válidas para buscar estaciones."));
    }
    salida.replaceChildren(columnas);
    return titulo;
  }

  function opciones(filas, invalido) {
    const titulo = nodo("h3", invalido ? "Ese registro no coincide. Elegí uno de la lista." :
      `${filas.length.toLocaleString("es-AR")} registros. ¿Cuál buscás?`);
    const lista = nodo("ul"), mas = nodo("button", "Mostrar más registros");
    lista.className = "cerca-opciones";
    let inicio = 0;
    function mostrar() {
      const lote = filas.slice(inicio, inicio + 40);
      for (const f of lote) {
        lista.append(nodo("li", enlace(`#cerca=${registro(f)}`, nodo("strong", f.original), ` · ${zona(f)}`,
          nodo("small", `${f.tipo} · ${f.fuente} · registro ${f.id + 1}`))));
      }
      if (inicio) lista.children[inicio].firstChild.focus();
      inicio += lote.length;
      mas.hidden = inicio >= filas.length;
    }
    mas.addEventListener("click", mostrar);
    mostrar();
    salida.replaceChildren(titulo, nodo("small", "Podés sumar la provincia o el departamento a la búsqueda. Los números corresponden a esta copia de la BAHRA."), lista, mas);
    return titulo;
  }

  document.addEventListener("raaaaaro:indices", ({ detail: { lugares } }) => {
    async function buscar() {
      const hash = location.hash, params = new URLSearchParams(hash.slice(1));
      const q = params.get("cerca")?.trim(), id = params.get("registro");
      if (!q) { salida.replaceChildren(); return; }
      input.value = q;
      salida.textContent = "Buscando en la BAHRA…";
      let indice;
      try { indice = await lugares(); }
      catch {
        if (hash === location.hash) {
          salida.textContent = "No se pudo cargar el índice de localidades. Volvé a buscar para reintentar.";
          input.focus();
        }
        return;
      }
      if (hash !== location.hash) return;
      const filas = indice.buscar(q);
      let titulo;
      if (!filas.length) {
        titulo = nodo("h3", "Sin coincidencias. Probá con otro nombre.");
        salida.replaceChildren(titulo);
      } else {
        const f = id === null ? (filas.length === 1 && filas[0]) : filas.find(f => String(f.id + 1) === id);
        titulo = f ? ficha(f, indice.grupo(f)) : opciones(filas, id !== null);
      }
      titulo.tabIndex = -1;
      titulo.focus({ preventScroll: true });
      titulo.scrollIntoView({ block: "start" });
    }
    input.form.addEventListener("submit", e => {
      e.preventDefault();
      const q = input.value.trim();
      if (!q) { input.value = ""; input.reportValidity(); return; }
      const hash = `#cerca=${encodeURIComponent(q)}`;
      if (hash === location.hash) buscar();
      else location.hash = hash;
    });
    addEventListener("hashchange", buscar);
    buscar();
  }, { once: true });
})();
