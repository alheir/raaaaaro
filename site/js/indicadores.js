const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const nro = (x, d) => x.toLocaleString("es-AR", { maximumFractionDigits: d ?? (Math.abs(x) >= 100 ? 0 : 2) });
const signo = (x, d = 2) => (x > 0 ? "+" : "") + nro(x, d);
const trimestre = f => ["primer", "segundo", "tercer", "cuarto"][Math.floor((+f.slice(5, 7) - 1) / 3)] + " trimestre";
const fecha = (f, frec) => frec === "trimestral" ? `${trimestre(f)} de ${f.slice(0, 4)}`
  : new Date(f + "T12:00").toLocaleDateString("es-AR", frec === "mensual"
    ? { month: "long", year: "numeric" } : { day: "numeric", month: "long", year: "numeric" });

function linea(serie, W = 320, H = 60) {
  if (!serie || serie.length < 2) return "";
  const lo = Math.min(...serie), hi = Math.max(...serie), span = hi - lo || 1;
  const x = i => (W - 8) * i / (serie.length - 1) + 2, y = v => H - 5 - (H - 10) * (v - lo) / span;
  const d = serie.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join("");
  const n = serie.length - 1;
  return `<svg class="linea" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Últimos ${serie.length} valores">
    <path d="${d}"/><circle cx="${x(n)}" cy="${y(serie[n])}" r="4"/></svg>`;
}

// el mismo mes (o trimestre) de cada año: compara como compara la variación interanual, el último en rojo
function barras(pares, W = 320, H = 64) {
  const hi = Math.max(...pares.map(p => p[1])) || 1, n = pares.length, paso = W / n, ancho = paso * .62;
  return `<svg class="barras" viewBox="0 0 ${W} ${H + 14}" role="img" aria-label="${pares.map(([a, v]) => `${a}: ${nro(v)}`).join(", ")}">` +
    pares.map(([anio, v], i) => {
      const h = Math.max(1, (H - 12) * v / hi), x = i * paso + (paso - ancho) / 2, ult = i === n - 1;
      return `<g${ult ? ' class="ultima"' : ""}><title>${anio}: ${nro(v)}</title>
        <rect x="${x.toFixed(1)}" y="${(H - h).toFixed(1)}" width="${ancho.toFixed(1)}" height="${h.toFixed(1)}"/>
        <text x="${(x + ancho / 2).toFixed(1)}" y="${H + 11}">${anio}</text>
        ${ult || i === 0 ? `<text class="valor" x="${(x + ancho / 2).toFixed(1)}" y="${(H - h - 3).toFixed(1)}">${nro(v)}</text>` : ""}</g>`;
    }).join("") + `<path d="M0 ${H}H${W}"/></svg>`;
}
const periodo = (f, frec) => frec === "trimestral" ? trimestre(f)
  : new Date(f + "T12:00").toLocaleDateString("es-AR", { month: "long" });

// qué mide cada cosa: definiciones generales de los términos que más aparecen (INDEC, BCRA, EPH).
// Si una serie no coincide con ninguno, no se muestra nada.
const GLOSARIO = [
  [/subocupaci[oó]n no demandante/i, "Ocupados que trabajan menos de 35 horas por semana, querrían trabajar más y no están buscando activamente otro empleo (Encuesta Permanente de Hogares)."],
  [/subocupaci[oó]n demandante/i, "Ocupados que trabajan menos de 35 horas por semana, querrían trabajar más y están buscando otro empleo (Encuesta Permanente de Hogares)."],
  [/subocupaci[oó]n/i, "Ocupados que trabajan menos de 35 horas por semana por razones involuntarias y querrían trabajar más (Encuesta Permanente de Hogares)."],
  [/tasa de empleo/i, "Porcentaje de la población que tiene trabajo (Encuesta Permanente de Hogares)."],
  [/tasa de actividad/i, "Porcentaje de la población que trabaja o busca trabajo (Encuesta Permanente de Hogares)."],
  [/saldo comercial/i, "Exportaciones menos importaciones con ese país o región: positivo si Argentina le vende más de lo que le compra."],
  [/liquidaci[oó]n de divisas/i, "Dólares que las cerealeras y aceiteras ingresan al mercado de cambios por sus exportaciones. Anticipa cuánto vende el agro al exterior."],
  [/cobros (anticipados )?de exportaciones/i, "Dólares que los exportadores efectivamente cobraron por sus ventas, según el balance cambiario del Banco Central."],
  [/exportaciones|importaciones/i, "Valor de lo que Argentina vende (exportaciones) o compra (importaciones) al exterior. FOB: puesto a bordo en el puerto de salida, sin flete ni seguro; CIF: con flete y seguro hasta destino."],
  [/valor de los pr[eé]stamos|activos de reservas|activos\./i, "Parte de la posición de inversión internacional: lo que residentes en el país tienen frente al resto del mundo (acá, préstamos o reservas)."],
  [/tasas? de inter[eé]s activas?/i, "Interés que cobran los bancos por cada tipo de préstamo, en porcentaje nominal anual. Promedio mensual publicado por el Banco Central."],
  [/plazo fijo/i, "Depósitos a plazo fijo del sector privado en los bancos, según el Banco Central."],
  [/captura pesquera/i, "Toneladas de pescado y mariscos desembarcadas por la flota en puertos argentinos. Entre los crustáceos, casi todo es langostino, que tiene temporada."],
  [/solventes alif[aá]ticos/i, "Derivados livianos del petróleo, como el hexano, que se usan en pinturas, adhesivos y para extraer aceite de la soja y el girasol."],
  [/emae/i, "Estimador Mensual de Actividad Económica del INDEC: una aproximación mes a mes del producto bruto, total y por sector."],
  [/\bipi\b|producci[oó]n industrial/i, "Índice de Producción Industrial manufacturera del INDEC: cuánto produce la industria, por rama."],
  [/actividad de la construcci[oó]n/i, "Indicador Sintético de la Actividad de la Construcción (ISAC) del INDEC: sigue la construcción a través de lo que se despacha de sus insumos."],
  [/industria manufacturera/i, "Cuánto se produce de cada producto industrial, en sus propias unidades (toneladas, litros, unidades), según el Ministerio de Economía con base en datos del INDEC y de cámaras empresarias."],
  [/biodi[eé]sel/i, "Biodiésel vendido a las petroleras para mezclarlo con el gasoil, como exige la ley de biocombustibles."],
  [/agua de red/i, "Agua potable entregada por las redes de las prestadoras relevadas por el INDEC, en miles de metros cúbicos."],
];
const queEs = s => (GLOSARIO.find(([re]) => re.test(s.titulo)) || GLOSARIO.find(([re]) => re.test(s.dataset)) || [])[1];

async function json(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

json("/data/indicadores.json").then(d => {
  const resumen = d.top.length ? `${d.top.length} seleccionadas, hasta dos por conjunto de datos.`
    : "No hay series para destacar en esta edición.";
  document.getElementById("resumen").textContent = `${nro(d.analizadas, 0)} series analizadas. ${resumen}`;
  document.getElementById("lista").innerHTML = d.top.map(s => {
    const diaria = s.frecuencia === "diaria", u = s.pct ? "%" : "";
    const base = diaria ? "del dato anterior disponible"
      : `${s.frecuencia === "trimestral" ? "del" : "de"} ${periodo(s.fecha, s.frecuencia)} de ${Number(s.fecha.slice(0, 4)) - 1}`;
    const decimales = Math.abs(s.var) < 1 ? 2 : Math.abs(s.var) < 100 ? 1 : 0;
    const previa = !diaria && Number.isFinite(s.var_previa)
      ? ` En el período anterior, la variación interanual fue ${signo(s.var_previa)}${u}.` : "";
    const rango = s.habitual?.length === 2
      ? `<p><b>Rango histórico</b> (percentiles 10 a 90): de ${signo(s.habitual[0])}${u} a ${signo(s.habitual[1])}${u}.</p>` : "";
    const grafico = s.mismo_periodo?.length ? `<p class="meta">${periodo(s.fecha, s.frecuencia)} de cada año</p>${barras(s.mismo_periodo)}` : linea(s.serie);
    return `<li class="indicador">
      <span class="veces"><span class="cifra-chica">${signo(s.var, decimales)}${u}</span><small>${diaria ? "vs. dato anterior" : "interanual"}</small></span>
      <div>
        <p class="volanta">${esc(s.fuente)} · ${esc(s.frecuencia)}</p>
        <h3>${esc(s.titulo)}</h3>
        <p class="dataset">${esc(s.dataset)}</p>
        ${queEs(s) ? `<p class="que-es"><b>Qué mide.</b> ${queEs(s)}</p>` : ""}
        ${grafico}
        <p>Último dato (${fecha(s.fecha, s.frecuencia)}): <b>${nro(s.valor)}</b> ${esc(s.unidades)}. Variación respecto ${base}: <b>${signo(s.var)}${u}</b>.${previa}</p>
        ${rango}
        <p class="meta"><a href="https://datos.gob.ar/series/${encodeURIComponent(s.id)}" target="_blank" rel="noopener">Ver la serie completa en datos.gob.ar</a></p>
      </div>
    </li>`;
  }).join("");
  document.getElementById("generado").textContent =
    `Calculado el ${new Date(d.generado).toLocaleDateString("es-AR", { dateStyle: "long" })}. Frecuencia de cálculo: semanal.`;
}).catch(() => {
  document.getElementById("resumen").textContent = "No se pudieron cargar los indicadores. Probá recargar la página.";
});

// ficha de una serie: /indicadores/#serie=<id>, con los datos en vivo de la API
async function ficha() {
  const hash = location.hash, id = new URLSearchParams(hash.slice(1)).get("serie");
  const caja = document.getElementById("ficha");
  if (!id) { caja.hidden = true; return; }
  caja.hidden = false;
  caja.innerHTML = `<p class="volanta">La serie que buscaste</p><p class="meta">Consultando la API de Series de Tiempo…</p>`;
  caja.scrollIntoView({ behavior: "smooth", block: "center" });
  try {
    const [d, idx] = await Promise.all([
      json(`https://apis.datos.gob.ar/series/api/series/?ids=${encodeURIComponent(id)}&sort=desc&limit=5000&metadata=full`),
      json("/data/series.json").catch(() => null),
    ]);
    if (hash !== location.hash) return;
    const datos = d.data.filter(x => Number.isFinite(x[1])).sort((a, b) => a[0].localeCompare(b[0]));
    if (!datos.length) {
      caja.innerHTML = `<p class="meta">La serie consultada no tiene datos disponibles.</p>`;
      return;
    }
    const m = d.meta[1], ult = datos.at(-1), frec = idx?.series?.find(x => x[0] === id)?.[4];
    caja.innerHTML = `<p class="volanta">Consulta en vivo · ${esc(m.dataset.source || m.dataset.publisher?.name || "")}${frec ? " · " + esc(frec) : ""}</p>
      <h3>${esc(m.field.description || m.field.title)}</h3>
      <p class="dataset">${esc(m.dataset.title)}</p>
      ${linea(datos.slice(-60).map(x => x[1]))}
      <p>Último dato (${fecha(ult[0], frec)}): <b>${nro(ult[1])}</b> ${esc(m.field.units || "")}.</p>
      <p class="meta"><a href="https://datos.gob.ar/series/${encodeURIComponent(id)}" target="_blank" rel="noopener">Ver la serie completa en datos.gob.ar</a></p>`;
  } catch {
    if (hash === location.hash) caja.innerHTML = `<p class="meta">No se pudo cargar la serie. Probá de nuevo en un rato.</p>`;
  }
}
addEventListener("hashchange", ficha);
ficha();
