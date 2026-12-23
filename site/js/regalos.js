// Lo usan /regalos/ (regalos.json) y /regalos/viajes/ (viajes.json): cada página carga solo su registro. Todo el texto de los registros entra como nodo, nunca como HTML.
(() => {
  const el = id => document.getElementById(id);
  const nro = x => x.toLocaleString("es-AR");
  const plano = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const fecha = f => f ? new Date(f + "T12:00").toLocaleDateString("es-AR", { day: "numeric", month: "short", year: "numeric" }) : "sin fecha válida";
  const LOTE = 20;

  function nodo(tipo, clase, ...contenido) {
    const n = document.createElement(tipo);
    if (clase) n.className = clase;
    n.append(...contenido);
    return n;
  }

  async function datos(url) {
    const r = await fetch(url, { signal: AbortSignal.timeout?.(20000) });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }

  // Palabra entera, en singular o plural («mate» no trae «material»); si no hay nada, por comienzo de palabra.
  function buscar(filas, q) {
    const palabras = plano(q).match(/[a-z0-9]+/g) ?? [];
    if (!palabras.length) return [];
    const formas = w => [...new Set([w, w.replace(/s$/, ""), w.replace(/es$/, "")])].filter(f => f.length > 1).join("|");
    const con = fin => {
      const res = palabras.map(w => new RegExp(`\\b(?:${fin ? formas(w) : w})${fin}`));
      return filas.filter(f => res.every(r => r.test(f.texto)));
    };
    const enteras = con("(?:e?s)?\\b");
    return enteras.length ? enteras : con("");
  }

  const tarjetaRegalo = f => nodo("li", "", nodo("strong", "", f.que), nodo("br"),
    nodo("span", "meta", `${fecha(f.dia)} · Recibió: ${f.nombre ? `${f.nombre}, ` : ""}${f.cargo} (${f.organismo}) · Regaló: ${f.donante} · Destino: ${f.destino}`));
  const tarjetaViaje = f => nodo("li", "", nodo("strong", "", f.pais), f.evento ? ` · ${f.evento}` : "", nodo("br"),
    nodo("span", "meta", `${fecha(f.dia)} · Viajó: ${f.nombre ? `${f.nombre}, ` : ""}${f.cargo} (${f.organismo}) · Pagó: ${f.fuente}`));

  function mostrar(caja, filas, q, tarjeta) {
    caja.hidden = false;
    if (!filas.length) {
      caja.replaceChildren(nodo("p", "", `Ningún registro menciona «${q}».`));
      return;
    }
    const lista = nodo("ul", "arboles"), mas = nodo("button", "pastilla", "Mostrar más");
    mas.type = "button";
    let n = 0;
    const lote = () => {
      lista.append(...filas.slice(n, n + LOTE).map(tarjeta));
      n = Math.min(n + LOTE, filas.length);
      mas.hidden = n >= filas.length;
    };
    mas.addEventListener("click", lote);
    lote();
    caja.replaceChildren(nodo("p", "", nodo("span", "cifra-chica", nro(filas.length)),
      ` ${filas.length === 1 ? "registro menciona" : "registros mencionan"} «${q}». Primero, los más recientes.`), lista, mas);
  }

  function tabla(id, titulo, valores, tope) {
    const cuenta = new Map();
    for (const v of valores) cuenta.set(v, (cuenta.get(v) ?? 0) + 1);
    const filas = [...cuenta].sort((a, b) => b[1] - a[1]).slice(0, tope);
    const cab = nodo("tr", "", nodo("th", "", titulo), nodo("th", "num", "Registros"));
    el(id).replaceChildren(nodo("thead", "", cab),
      nodo("tbody", "", ...filas.map(([v, n]) => nodo("tr", "", nodo("td", "", v), nodo("td", "num", nro(n))))));
  }

  const REGALOS = {
    clave: "regalo", id: "reg", url: "/data/regalos.json", tarjeta: tarjetaRegalo,
    vitrina: ["mate", "poncho", "vino", "cuadro", "camiseta", "cuchillo", "ajedrez", "peluche"],
    leer: d => d.filas.map(([dia, que, n, c, o, g, s, t]) => {
      const f = { dia, que, nombre: d.nombres[n], cargo: d.cargos[c], organismo: d.organismos[o], donante: d.donantes[g], destino: d.destinos[s] };
      f.texto = plano([que, f.nombre ?? "", f.cargo, f.organismo, f.donante, d.tipos[t], dia?.slice(0, 4) ?? ""].join(" · "));
      return f;
    }),
    armar(filas) {
      el("reg-corte").textContent = `${nro(filas.length)} registros; el último regalo se recibió el ${fecha(filas[0].dia)}.`;
      tabla("reg-destinos", "Destino", filas.map(f => f.destino));
      el("reg-azar").addEventListener("click", () =>
        el("reg-paquete").replaceChildren(nodo("ul", "arboles", tarjetaRegalo(filas[Math.floor(Math.random() * filas.length)]))));
    }
  };
  const VIAJES = {
    clave: "viaje", id: "via", url: "/data/viajes.json", tarjeta: tarjetaViaje,
    vitrina: ["Austria", "Japón", "Corea", "clima", "nuclear", "turismo"],
    leer: d => d.filas.map(([dia, , p, evento, n, c, o, q]) => {
      const f = { dia, evento, pais: d.paises[p], nombre: d.nombres[n], cargo: d.cargos[c], organismo: d.organismos[o], fuente: d.fuentes[q] };
      f.texto = plano([f.pais, evento, f.nombre ?? "", f.cargo, f.organismo, f.fuente, dia?.slice(0, 4) ?? ""].join(" · "));
      return f;
    }),
    armar(filas) {
      el("via-corte").textContent = `${nro(filas.length)} registros; el último viaje empezó el ${fecha(filas[0].dia)}.`;
      tabla("via-paises", "País", filas.map(f => f.pais), 12);
      tabla("via-fuentes", "Quién pagó", filas.map(f => f.fuente), 12);
    }
  };

  const { clave, id, url, tarjeta, vitrina, leer, armar } = el("via-busca") ? VIAJES : REGALOS;
  const registro = datos(url).then(leer);
  registro.then(filas => {
    armar(filas);
    el(`${id}-vitrina`).replaceChildren("Por ejemplo: ", ...vitrina.flatMap((v, i) => {
      const a = nodo("a", "", v);
      a.href = `#${clave}=${encodeURIComponent(v)}`;
      return [i ? " · " : "", a, ` (${nro(buscar(filas, v).length)})`];
    }));
  }).catch(() => { el(`${id}-vitrina`).textContent = "No se pudo cargar el registro. Volvé a intentar más tarde."; });

  // La búsqueda queda en la dirección, después del #, para compartirla.
  async function abrir() {
    const hash = location.hash, caja = el(`${id}-res`);
    const q = new URLSearchParams(hash.slice(1)).get(clave)?.trim().slice(0, 80);
    if (!q) { caja.hidden = true; return; }
    el(`${id}-q`).value = q;
    try {
      const filas = await registro;
      if (hash !== location.hash) return;
      mostrar(caja, buscar(filas, q), q, tarjeta);
    } catch {
      caja.hidden = false;
      caja.textContent = "No se pudo cargar el registro. Volvé a intentar más tarde.";
    }
    el(`${id}-busca`).scrollIntoView({ block: "start" });
  }
  el(`${id}-busca`).addEventListener("submit", e => {
    e.preventDefault();
    const hash = `#${clave}=${encodeURIComponent(el(`${id}-q`).value.trim())}`;
    if (hash === location.hash) abrir(); else location.hash = hash;
  });
  addEventListener("hashchange", abrir);
  abrir();
})();
