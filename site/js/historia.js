// Compara la última altura de una estación con el mismo mes de años anteriores (/data/rios_historia.json).
// Lo usan la tapa y Fuego y agua. Si falta el archivo o la estación no tiene diez años de datos, no dice nada.
const historiaRio = (() => {
  const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  let pedido;
  const cargar = () => pedido ??= fetch("/data/rios_historia.json", { signal: AbortSignal.timeout?.(20000) })
    .then(r => { if (!r.ok) throw Error("historia"); return r.json(); })
    .then(d => d.estaciones ?? {})
    .catch(() => { pedido = null; return {}; });

  function frase(estaciones, e) {
    const n = Number(e.fecha.slice(5, 7)), m = estaciones?.[e.id]?.[n];
    if (!m || m.q?.length !== 9 || !m.q.every(Number.isFinite)) return "";
    const [min, p5, p10, p25, , p75, p90, p95, max] = m.q, h = e.altura, mes = MESES[n - 1];
    const cierre = `de ${mes} entre ${m.desde} y ${m.hasta} (${m.anios} años con datos)`;
    if (h < min) return `Por debajo de todos los promedios diarios ${cierre}.`;
    if (h > max) return `Por encima de todos los promedios diarios ${cierre}.`;
    const baja = h < p5 ? "19 de cada 20" : h < p10 ? "9 de cada 10" : h < p25 ? "3 de cada 4" : "";
    const alta = h > p95 ? "19 de cada 20" : h > p90 ? "9 de cada 10" : h > p75 ? "3 de cada 4" : "";
    if (baja) return `Más baja que en ${baja} días ${cierre}.`;
    if (alta) return `Más alta que en ${alta} días ${cierre}.`;
    return `Dentro de la franja central de los días ${cierre}.`;
  }
  return { cargar, frase };
})();
