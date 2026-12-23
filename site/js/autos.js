// /autos/: inscripciones y denuncias de robo por modelo (autos.json). Todo el texto del Registro entra como nodo, nunca como HTML.
(() => {
  const el = id => document.getElementById(id);
  const { nro, plano, nodo, datos, buscar } = registro;
  const suma = v => v ? v.reduce((a, b) => a + b, 0) : 0;
  const palabras = t => plano(t).match(/[a-z0-9]+/g) ?? [];
  const VERSIONES = 12, LOTE = 20;
  let mes = "";  // «noviembre»: el último año está incompleto hasta diciembre

  const cargado = datos("/data/autos.json").then(d => {
    d.filas = d.modelos.map(([m, modelo, ins, robos]) => ({ marca: d.marcas[m], modelo, ins, robos, texto: plano(`${d.marcas[m]} ${modelo}`) }));
    mes = d.hasta.endsWith("-12") ? "" : new Date(d.hasta + "-15T12:00").toLocaleDateString("es-AR", { month: "long" });
    return d;
  });
  // las fotos son un agregado: si no cargan, la nota sigue igual
  const fotos = fetch("/data/autos_fotos.json").then(r => r.ok ? r.json() : {}).catch(() => ({}));

  const enlace = (texto, href) => {
    const a = nodo("a", "", texto);
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener";
    return a;
  };

  function foto(todas, texto, abierta) {
    const nombre = palabras(texto.replace(/\b([a-z])(\d{4})\b/gi, "$1 $2")).join(" ") + " ";  // «T1916» es un Ford T
    const clave = Object.keys(todas).find(k => nombre.startsWith(k + " "));
    if (!clave) return "";
    const f = todas[clave], img = nodo("img");
    Object.assign(img, { src: f.foto, alt: f.que, loading: "lazy", width: 420, height: 236 });
    const caja = nodo("details", "foto", nodo("summary", "", "Foto"), nodo("figure", "", img,
      nodo("figcaption", "chico", `${f.que}. Foto de archivo, no es el vehículo inscripto.${f.tapada ? " Tapamos la patente." : ""} ${f.autor} · `,
        enlace(f.licencia, f.licencia_url || f.fuente), " · ", enlace("Wikimedia Commons", f.fuente))));
    caja.open = abierta;
    return caja;
  }

  const tabla = (cabeza, filas) => nodo("table", "", nodo("thead", "", nodo("tr", "", ...cabeza.map((c, i) => nodo("th", i ? "num" : "", c)))),
    nodo("tbody", "", ...filas.map(f => nodo("tr", "", ...f.map((c, i) => nodo("td", i ? "num" : "", c))))));

  function mostrar(d, todas, q) {
    const caja = el("aut-res"), filas = buscar(d.filas, q);
    caja.hidden = false;
    if (!filas.length) {
      caja.replaceChildren(nodo("p", "", `El Registro no tiene «${q}» desde 2018. Probá con menos palabras.`));
      return;
    }
    const inscriptos = filas.filter(f => f.ins).map(f => [f, suma(f.ins)]).sort((a, b) => b[1] - a[1]);
    const total = inscriptos.reduce((t, [, n]) => t + n, 0), robos = filas.reduce((t, f) => t + suma(f.robos), 0);
    const porAnio = d.anios.map((a, i) => [a === d.anios.at(-1) && mes ? `${a}, hasta ${mes}` : String(a),
      nro(filas.reduce((t, f) => t + (f.ins ? f.ins[i] : 0), 0)), nro(filas.reduce((t, f) => t + (f.robos ? f.robos[i] : 0), 0))]);
    const principal = inscriptos[0]?.[0] ?? filas[0];
    const resto = inscriptos.length - VERSIONES;
    caja.replaceChildren(
      nodo("p", "", nodo("span", "cifra-chica", nro(total)), ` ${total === 1 ? "vehículo inscripto" : "vehículos inscriptos"} desde ${d.anios[0]} con «${q}» en la marca o el modelo.`),
      foto(todas, principal.texto, true),
      tabla(["Año", "Inscriptos", "Robos"], porAnio),
      nodo("p", "chico", `${robos === 1 ? "Hubo una denuncia" : `Hubo ${nro(robos)} denuncias`} de robo, hurto o retención indebida, de vehículos de cualquier antigüedad. No sirven para comparar modelos: no se sabe cuántos hay en la calle.`),
      ...(inscriptos.length ? [nodo("h4", "", "Con qué nombre figuran"),
        tabla(["Marca y modelo", "Inscriptos"], inscriptos.slice(0, VERSIONES).map(([f, n]) => [`${f.marca} · ${f.modelo}`, nro(n)]))] : []),
      resto > 0 ? nodo("p", "chico", resto === 1 ? "Y una versión más." : `Y ${nro(resto)} versiones más.`) : "");
  }

  function anios(d) {
    const { desde, totales } = d.provincias, prov = el("aut-prov").value;
    const v = prov ? totales[prov] : Object.values(totales).reduce((a, b) => a.map((x, i) => x + b[i]));
    const W = 540, H = 150, ancho = W / v.length, max = Math.max(...v), completos = mes ? v.slice(0, -1) : v;
    const alto = Math.max(...completos), bajo = Math.min(...completos);
    const NS = "http://www.w3.org/2000/svg";
    const s = (t, attrs, ...hijos) => {
      const n = document.createElementNS(NS, t);
      for (const k in attrs) n.setAttribute(k, attrs[k]);
      n.append(...hijos);
      return n;
    };
    const texto = `${prov || "Todo el país"}: el año con más inscripciones fue ${desde + v.indexOf(alto)}, con ${nro(alto)}; el de menos, ${desde + v.indexOf(bajo)}, con ${nro(bajo)}.`;
    el("aut-anios").replaceChildren(s("svg", { viewBox: `0 0 ${W} ${H + 18}`, class: "barras", role: "img", "aria-label": texto },
      ...v.map((n, i) => {
        const h = n / max * H;
        return s("g", i === v.length - 1 ? { class: "ultima" } : {}, s("title", {}, `${desde + i}: ${nro(n)}`),
          s("rect", { x: i * ancho + 1.5, y: H - h, width: ancho - 3, height: h }),
          ...((i !== v.length - 1 && ((desde + i) % 5 || i > v.length - 3)) ? [] : [s("text", { x: (i + .5) * ancho, y: H + 13 }, String(desde + i))]));
      })));
    el("aut-anios-texto").textContent = texto + (mes ? ` ${d.anios.at(-1)} suma ${nro(v.at(-1))} hasta ${mes}.` : "");
  }

  Promise.all([cargado, fotos]).then(([d, todas]) => {
    const total = suma(d.origen.nacional) + suma(d.origen.importado);
    el("aut-corte").textContent = `${nro(total)} vehículos hasta ${new Date(d.hasta + "-15T12:00").toLocaleDateString("es-AR", { month: "long", year: "numeric" })}.`;
    el("aut-vitrina").replaceChildren("Por ejemplo: ", ...["Anasagasti", "Hilux", "Fiat Cronos", "Ferrari", "Rolls Royce", "BYD", "Tesla Cybertruck"].flatMap((v, i) => {
      const a = nodo("a", "", v);
      a.href = `#auto=${encodeURIComponent(v)}`;
      return [i ? " · " : "", a];
    }));
    el("aut-prov").append(...Object.keys(d.provincias.totales).map(p => new Option(p, p)));
    el("aut-prov").addEventListener("change", () => anios(d));
    anios(d);
    el("aut-origen").replaceChildren(...tabla(["Año", "Nacionales", "Importados", "% nacional"], d.anios.map((a, i) => {
      const n = d.origen.nacional[i], m = d.origen.importado[i];
      return [String(a), nro(n), nro(m), `${Math.round(100 * n / (n + m))} %`];
    })).children);
    let visto = 0;
    const lote = () => {
      el("aut-antiguos").append(...d.antiguos.slice(visto, visto + LOTE).map(([anio, marca, modelo, inscripto, nacional]) =>
        nodo("li", "", nodo("strong", "", `${anio} · ${marca}`), modelo === String(anio) ? "" : ` ${modelo}`, nodo("br"),
          nodo("span", "meta", `Inscripto en ${inscripto} · Origen: ${nacional ? "nacional" : "importado"}`), foto(todas, `${marca} ${modelo}`, false))));
      visto += LOTE;
      el("aut-mas").hidden = visto >= d.antiguos.length;
    };
    el("aut-mas").addEventListener("click", lote);
    lote();
  }).catch(() => { el("aut-vitrina").textContent = "No se pudo cargar el registro. Volvé a intentar más tarde."; });

  // La búsqueda queda en la dirección, después del #, para compartirla.
  async function abrir() {
    const hash = location.hash, q = new URLSearchParams(hash.slice(1)).get("auto")?.trim().slice(0, 60);
    if (!q) { el("aut-res").hidden = true; return; }
    el("aut-q").value = q;
    try {
      const [d, todas] = await Promise.all([cargado, fotos]);
      if (hash !== location.hash) return;
      mostrar(d, todas, q);
    } catch {
      el("aut-res").hidden = false;
      el("aut-res").textContent = "No se pudo cargar el registro. Volvé a intentar más tarde.";
    }
    el("aut-busca").scrollIntoView({ block: "start" });
  }
  el("aut-busca").addEventListener("submit", e => {
    e.preventDefault();
    const hash = `#auto=${encodeURIComponent(el("aut-q").value.trim())}`;
    if (hash === location.hash) abrir(); else location.hash = hash;
  });
  addEventListener("hashchange", abrir);
  abrir();
})();
