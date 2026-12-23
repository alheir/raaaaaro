// /nombres/: la curva de cada nombre de pila (nombres.json, en décimos por cada 10.000).
(() => {
  const el = id => document.getElementById(id);
  const { nodo, datos } = registro;
  const sinTilde = t => t.toLowerCase().replace(/ñ/g, "\0").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\0/g, "ñ");
  const titulo = n => n[0].toUpperCase() + n.slice(1);
  const uno = x => (x / 10).toLocaleString("es-AR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const TRAZOS = [["var(--rojo)", ""], ["var(--tinta)", ""], ["var(--gris)", "5 3"]];
  const NS = "http://www.w3.org/2000/svg";
  const s = (t, attrs, ...hijos) => {
    const n = document.createElementNS(NS, t);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    n.append(...hijos);
    return n;
  };
  const cargado = datos("/data/nombres.json");

  function curva(d, lista) {
    const W = 460, H = 200, IZQ = 40, n = d.nombres[lista[0]].length, max = Math.max(...lista.flatMap(x => d.nombres[x]));
    const x = i => IZQ + i * (W - IZQ - 8) / (n - 1), y = v => 14 + (H - 14) * (1 - v / max);
    const guias = [0, max / 2, max].flatMap(v => [s("path", { d: `M${IZQ} ${y(v)}H${W - 8}`, stroke: "var(--filete)", "stroke-width": .6 }),
      s("text", { x: IZQ - 5, y: y(v) + 3, style: "text-anchor:end;font-size:11px" }, uno(v))]);
    const lineas = lista.map((nombre, k) => {
      const v = d.nombres[nombre], [color, guion] = TRAZOS[k];
      return s("path", { d: "M" + v.map((p, i) => `${x(i).toFixed(1)} ${y(p).toFixed(1)}`).join("L"), style: `fill:none;stroke:${color};stroke-width:2;stroke-dasharray:${guion || "none"}` });
    });
    const anios = [];
    for (let a = Math.ceil(d.desde / 20) * 20; a < d.desde + n; a += 20) anios.push(s("text", { x: x(a - d.desde), y: H + 14, style: "font-size:11px" }, String(a)));
    return s("svg", { viewBox: `0 0 ${W} ${H + 18}`, class: "barras", role: "img", style: "max-width:none", "aria-label": `Curva anual de ${lista.map(titulo).join(", ")}` }, ...guias, ...lineas, ...anios);
  }

  function mostrar(d, q) {
    const caja = el("nom-res"), pedidos = [...new Set(sinTilde(q).split(/[\s,]+/).filter(Boolean))].slice(0, 3);
    const lista = pedidos.filter(p => Object.hasOwn(d.nombres, p)), faltan = pedidos.filter(p => !lista.includes(p));
    caja.hidden = false;
    const aviso = faltan.length ? [nodo("p", "", `${faltan.map(f => `«${titulo(f)}»`).join(" y ")} ${faltan.length > 1 ? "no llegan a 200 casos en el siglo o figuran" : "no llega a 200 casos en el siglo o figura"} con otra grafía.`)] : [];
    if (!lista.length) { caja.replaceChildren(...aviso); return; }
    const textos = lista.map((nombre, k) => {
      const v = d.nombres[nombre], alto = Math.max(...v), marca = nodo("strong", "", titulo(nombre));
      marca.style.color = TRAZOS[k][0];
      return nodo("p", "", marca, `: su año más alto fue ${d.desde + v.indexOf(alto)}, con ${uno(alto)} de cada 10.000. En ${d.desde + v.length - 1} fue ${v.at(-1) ? uno(v.at(-1)) : "casi cero"}.`);
    });
    caja.replaceChildren(...textos, ...aviso, curva(d, lista), nodo("p", "chico", "De cada 10.000 nombres de pila anotados en el año."));
  }

  function top(d) {
    const i = Number(el("nom-anio").value) - d.desde, todos = Object.entries(d.nombres);
    if (!Number.isInteger(i) || i < 0 || i >= todos[0][1].length) return;
    const elegidos = todos.filter(([, v]) => v[i]).sort((a, b) => b[1][i] - a[1][i]).slice(0, 10);
    const propios = todos.filter(([, v]) => v[i] >= 100 && v[i] === Math.max(...v)).sort((a, b) => b[1][i] - a[1][i]).slice(0, 10);
    const enlace = par => {
      if (!par) return "";
      const a = nodo("a", "", titulo(par[0]));
      a.href = `#nombre=${encodeURIComponent(titulo(par[0]))}`;
      return a;
    };
    el("nom-top").replaceChildren(nodo("thead", "", nodo("tr", "", nodo("th", "", "Más elegidos"), nodo("th", "num", "c/10.000"), nodo("th", "", "Más propios del año"))),
      nodo("tbody", "", ...elegidos.map((e, k) => nodo("tr", "", nodo("td", "", enlace(e)), nodo("td", "num", uno(e[1][i])), nodo("td", "", enlace(propios[k]))))));
  }

  cargado.then(d => {
    const ejemplos = ["Malvina", "Eva", "Diego", "Kevin, Brian", "Thiago", "Ramona", "Carlos, Benjamin"];
    el("nom-vitrina").replaceChildren("Por ejemplo: ", ...ejemplos.flatMap((v, i) => {
      const a = nodo("a", "", v.replace(", ", " y "));
      a.href = `#nombre=${encodeURIComponent(v)}`;
      return [i ? " · " : "", a];
    }));
    el("nom-anio").max = d.desde + d.nombres.eva.length - 1;
    el("nom-anio").addEventListener("input", () => top(d));
    top(d);
  }).catch(() => { el("nom-vitrina").textContent = "No se pudo cargar el registro. Volvé a intentar más tarde."; });

  // La búsqueda queda en la dirección, después del #, para compartirla.
  async function abrir() {
    const hash = location.hash, q = new URLSearchParams(hash.slice(1)).get("nombre")?.trim().slice(0, 60);
    if (!q) { el("nom-res").hidden = true; return; }
    el("nom-q").value = q;
    try {
      const d = await cargado;
      if (hash !== location.hash) return;
      mostrar(d, q);
    } catch {
      el("nom-res").hidden = false;
      el("nom-res").textContent = "No se pudo cargar el registro. Volvé a intentar más tarde.";
    }
    el("nom-busca").scrollIntoView({ block: "start" });
  }
  el("nom-busca").addEventListener("submit", e => {
    e.preventDefault();
    const hash = `#nombre=${encodeURIComponent(el("nom-q").value.trim())}`;
    if (hash === location.hash) abrir(); else location.hash = hash;
  });
  addEventListener("hashchange", abrir);
  abrir();
})();
