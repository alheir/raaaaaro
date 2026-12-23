// Búsqueda y nodos que comparten los registros: /regalos/, /regalos/viajes/ y /autos/.
const registro = (() => {
  const nro = x => x.toLocaleString("es-AR");
  const plano = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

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
    const formas = w => [...new Set([w, w.replace(/s$/, ""), w.replace(/es$/, "")])].filter(f => f.length > 1 || f === w).join("|");
    const con = fin => {
      const res = palabras.map(w => new RegExp(`\\b(?:${fin ? formas(w) : w})${fin}`));
      return filas.filter(f => res.every(r => r.test(f.texto)));
    };
    const enteras = con("(?:e?s)?\\b");
    return enteras.length ? enteras : con("");
  }

  return { nro, plano, nodo, datos, buscar };
})();
