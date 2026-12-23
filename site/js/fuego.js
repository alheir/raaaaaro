const CONAE = "https://focosdecalor.conae.gov.ar/geoserver/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=FocosDeCalor:FocosGOES_24hs&outputFormat=application/json";
const INA = "https://alerta.ina.gob.ar/a5/obs/puntual/observaciones";
const RADIO_KM = 50;

const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const num = (x, d = 2) => x.toLocaleString("es-AR", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = x => Math.round(x * 100) + "%";
const gmaps = (lat, lon) => `https://www.google.com/maps/search/?api=1&query=${lat},${lon}`;
const formatoFecha = new Intl.DateTimeFormat("es-AR", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const fecha = iso => formatoFecha.format(new Date(iso));
const diaValido = iso => /^\d{4}-\d{2}-\d{2}$/.test(iso) && Number.isFinite(Date.parse(iso)) && new Date(iso).toISOString().startsWith(iso);
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const el = id => document.getElementById(id);
const coordenadas = (lat, lon) => Number.isFinite(lat) && Math.abs(lat) <= 90 && Number.isFinite(lon) && Math.abs(lon) <= 180;

async function datos(url) {
  const r = await fetch(url, { signal: AbortSignal.timeout?.(20000) });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

function km(a, b) {
  const R = 6371, r = Math.PI / 180, dLat = (b[0] - a[0]) * r, dLon = (b[1] - a[1]) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

// Línea de un año con el último valor en rojo.
function linea(serie, W = 220, H = 36) {
  if (!Array.isArray(serie) || serie.length < 2 || !serie.every(Number.isFinite)) return "";
  const lo = Math.min(...serie), hi = Math.max(...serie), span = hi - lo || 1;
  const x = i => (W - 6) * i / (serie.length - 1) + 1, y = v => H - 4 - (H - 8) * (v - lo) / span;
  const d = serie.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join("");
  const n = serie.length - 1;
  return `<svg class="linea" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Altura diaria del último año">
    <path d="${d}"/><circle cx="${x(n)}" cy="${y(serie[n])}" r="3.5"/></svg>`;
}

const mapa = L.map("mapa", { zoomControl: true, attributionControl: true }).setView([-38.5, -64], 4);
// fondo del IGN; si no responde (pasa seguido), Esri gris sin rótulos para que el mapa no quede vacío
const ign = L.tileLayer("https://wms.ign.gob.ar/geoserver/gwc/service/tms/1.0.0/mapabase_gris@EPSG%3A3857@png/{z}/{x}/{y}.png", {
  tms: true, maxZoom: 15, attribution: '<a href="https://www.ign.gob.ar">IGN</a> · CONAE · INA',
}).addTo(mapa);
let suplente = null;
const usarSuplente = () => {
  if (suplente) return;
  mapa.removeLayer(ign);
  suplente = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
    maxZoom: 15, attribution: "Esri, HERE, Garmin · CONAE · INA",
  }).addTo(mapa);
};
ign.on("tileerror", usarSuplente);
setTimeout(() => { if (!suplente && !Object.values(ign._tiles || {}).some(t => t.loaded)) usarSuplente(); }, 6000);
mapa.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');

let focos, estaciones, marca, punto;
let estadoFocos = "Consultando a la CONAE…", estadoRios = "Cargando estaciones…";

datos(CONAE).then(g => {
  focos = g.features.map(f => {
    const [lon, lat] = f.geometry.coordinates;
    if (!coordenadas(lat, lon)) throw new Error("Coordenadas inválidas");
    return { lat, lon, hora: f.properties?.["Fecha_Local_UTC-3"] };
  });
  const capa = L.layerGroup().addTo(mapa);
  for (const f of focos) {
    L.circleMarker([f.lat, f.lon], { radius: 2.5, stroke: false, fillColor: css("--rojo"), fillOpacity: .75, className: "foco" })
      .bindTooltip(`Foco de calor · ${momento(f)}`).addTo(capa);
  }
  el("estado").textContent = `${focos.length.toLocaleString("es-AR")} focos de calor en Sudamérica en las últimas 24 horas`;
}).catch(() => {
  focos = null;
  estadoFocos = el("estado").textContent = "No se pudieron obtener los focos de la CONAE.";
}).finally(mostrarFocos);

function momento(f) {
  const m = /^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})/.exec(f.hora);
  return m && diaValido(m[1]) ? `${fecha(m[1])}, ${m[2]} h (UTC−3)` : "sin fecha y hora precisas";
}

function sinMediciones(mensaje) {
  estadoRios = el("actualizado").textContent = mensaje;
  el("titulo-alerta").textContent = "Sin datos para evaluar el nivel de alerta";
  for (const id of ["altos", "subidas", "bajos"]) {
    el(id).innerHTML = '<caption class="meta">Ranking no disponible.</caption>';
  }
}

datos("/data/rios.json").then(d => {
  estaciones = d.estaciones.filter(e => e?.id != null && coordenadas(e.lat, e.lon) &&
    Number.isFinite(e.altura) && Number.isFinite(e.pct) && diaValido(e.fecha));
  const c = d.cobertura;
  const cobertura = [`${estaciones.length} estaciones con datos utilizables.`];
  if (c?.consultadas) cobertura.push(`De ${c.consultadas} series consultadas, ${c.fallidas} fallaron y ${c.sin_historia} no reunieron 120 días de datos.`);
  if (estaciones.length < d.estaciones.length) cobertura.push("Se omitieron mediciones incompletas.");
  const g = new Date(d.generado);
  if (d.generado && Number.isFinite(g.getTime())) {
    cobertura.push(`Cálculo: ${g.toLocaleString("es-AR", { dateStyle: "long", timeStyle: "short", timeZone: "America/Argentina/Buenos_Aires" })} h (Argentina).`);
  }
  if (!estaciones.length) {
    el("generado").textContent = cobertura.join(" ");
    sinMediciones(c?.fallidas ? "Fallaron consultas al INA. No hay mediciones disponibles." : "Sin estaciones con mediciones utilizables.");
    return;
  }
  const fechas = estaciones.map(e => e.fecha).sort();
  el("actualizado").textContent = fechas[0] === fechas.at(-1) ? `Mediciones del ${fecha(fechas[0])}` :
    `Últimas mediciones: del ${fecha(fechas[0])} al ${fecha(fechas.at(-1))}`;
  el("generado").textContent = `${el("actualizado").textContent}. ${cobertura.join(" ")}`;
  for (const e of estaciones) {
    L.circleMarker([e.lat, e.lon], {
      radius: 3.5, color: css("--tinta"), weight: .8, opacity: .55, fillColor: css("--tinta"), fillOpacity: e.pct * .75, bubblingMouseEvents: false,
    }).bindTooltip(`${esc(e.nombre)}${e.rio ? " · " + esc(e.rio) : ""}<br>${num(e.altura)} m el ${fecha(e.fecha)} · percentil ${pct(e.pct)}`).on("click", () => elegir([e.lat, e.lon]))
      .addTo(mapa);
  }
  const conNivel = estaciones.filter(e => Number.isFinite(e.alerta));
  const alerta = conNivel.filter(e => e.altura >= e.alerta).sort((a, b) => (b.altura - b.alerta) - (a.altura - a.alerta));
  el("titulo-alerta").textContent = conNivel.length
    ? `En el nivel de alerta o por encima: ${alerta.length} de ${conNivel.length} estaciones con umbral conocido`
    : "No hay estaciones con nivel de alerta conocido entre las disponibles";
  if (alerta.length) ranking("en_alerta", alerta, e => `+${num(e.altura - e.alerta)} m`, "Sobre alerta");
  const porId = Object.fromEntries(estaciones.map(e => [e.id, e]));
  const filas = ids => Array.isArray(ids) ? ids.map(i => porId[i]).filter(e => e && Number.isFinite(e.altura)) : [];
  ranking("altos", filas(d.altos), e => pct(e.pct), "Percentil");
  ranking("subidas", filas(d.subidas).filter(e => Number.isFinite(e.cambio7) && e.cambio7 > 0), e => `+${num(e.cambio7)} m`, "7 días");
  ranking("bajos", filas(d.bajos), e => pct(e.pct), "Percentil");
}).catch(() => {
  estaciones = null;
  sinMediciones("No se pudieron cargar las mediciones del INA.");
  el("generado").textContent = estadoRios;
}).finally(mostrarRios);

function ranking(id, filas, valor, titulo) {
  if (!filas.length) {
    el(id).innerHTML = '<caption class="meta">Sin resultados para este ranking con los datos disponibles.</caption>';
    return;
  }
  el(id).innerHTML = `<thead><tr><th>Estación · Medición</th><th class="num">Altura</th><th class="num">${titulo}</th><th class="ocultable">Último año</th></tr></thead><tbody>` +
    filas.map(e => `<tr>
      <td><strong>${esc(e.rio || e.nombre)}</strong>${e.rio ? ", " + esc(e.nombre) : ""}<br>
        <span class="meta">${fecha(e.fecha)} · <a href="${gmaps(e.lat, e.lon)}" target="_blank" rel="noopener">ver en el mapa ↗</a></span></td>
      <td class="num">${num(e.altura)} m</td><td class="num rojo">${valor(e)}</td>
      <td class="ocultable">${e.serie ? linea(e.serie) : ""}</td></tr>`).join("") + "</tbody>";
}

async function serieViva(e) {
  const hasta = new Date(Date.now() + 864e5).toISOString().slice(0, 10);
  const desde = new Date(Date.now() - 366 * 864e5).toISOString().slice(0, 10);
  const obs = await datos(`${INA}?series_id=${encodeURIComponent(e.id)}&timestart=${desde}&timeend=${hasta}&format=json`);
  if (!Array.isArray(obs)) throw new Error("Serie inválida");
  const dias = {};
  for (const o of obs) {
    if (!Number.isFinite(o.valor)) continue;
    // Mismo día local que en el cálculo diario del ranking (UTC−3).
    const t = Date.parse(/Z|[+-]\d\d:?\d\d$/.test(o.timestart) ? o.timestart : o.timestart + "Z");
    const dia = new Date(t - 3 * 3600000).toISOString().slice(0, 10);
    (dias[dia] ??= []).push(o.valor);
  }
  const fechas = Object.keys(dias).sort();
  return { fechas, valores: fechas.map(k => dias[k].reduce((a, b) => a + b) / dias[k].length) };
}

function elegir(p) {
  punto = p;
  const hash = `#${p[0].toFixed(3)},${p[1].toFixed(3)}`;
  history.replaceState(null, "", hash);
  el("punto").innerHTML = `<a href="${hash}">Enlace a este punto (${hash.slice(1)})</a> · Al compartirlo incluís las coordenadas.`;
  if (marca) marca.remove();
  marca = L.circleMarker(p, { radius: 9, color: css("--rojo"), weight: 2.5, fill: false, interactive: false, className: "elegido" }).addTo(mapa);
  mostrarFocos();
  mostrarRios();
}

function mostrarFocos() {
  if (!punto) return;
  const panel = el("zona-focos");
  panel.hidden = false;
  const titulo = `<h3>Focos en un radio de ${RADIO_KM} km</h3>`;
  if (!focos) {
    panel.innerHTML = `${titulo}<p>${estadoFocos}</p>`;
    return;
  }
  const cerca = focos.map(f => ({ ...f, d: km(punto, [f.lat, f.lon]) })).filter(f => f.d <= RADIO_KM).sort((a, b) => a.d - b.d);
  panel.innerHTML = titulo + (cerca.length
    ? `<p><span class="cifra-chica">${cerca.length}</span> foco${cerca.length > 1 ? "s" : ""} en 24 h. El más cercano, a ${num(cerca[0].d, 0)} km (${momento(cerca[0])}).
       <a href="${gmaps(cerca[0].lat, cerca[0].lon)}" target="_blank" rel="noopener">Ver en el mapa ↗</a></p>`
    : "<p>La CONAE no registró focos en este radio en las últimas 24 horas.</p>");
}

function mostrarRios() {
  if (!punto) return;
  const panel = el("zona-rios");
  panel.hidden = false;
  const titulo = "<h3>Estaciones disponibles más cercanas</h3>";
  if (!estaciones?.length) {
    panel.innerHTML = `${titulo}<p>${estadoRios}</p>`;
    return;
  }
  const rios = estaciones.map(e => ({ ...e, d: km(punto, [e.lat, e.lon]) })).sort((a, b) => a.d - b.d).slice(0, 3);
  panel.innerHTML = titulo + rios.map(e => `<div class="rio">
        <p><strong>${esc(e.rio || e.nombre)}</strong>${e.rio ? ", " + esc(e.nombre) : ""} <span class="meta">a ${num(e.d, 0)} km</span><br>
        ${num(e.altura)} m el ${fecha(e.fecha)}, percentil <span class="rojo">${pct(e.pct)}</span> del año${Number.isFinite(e.cambio7) ? `, ${e.cambio7 >= 0 ? "+" : ""}${num(e.cambio7)} m en 7 días` : ""}.
        <a href="${gmaps(e.lat, e.lon)}" target="_blank" rel="noopener">Mapa ↗</a></p>
        <p class="historia meta" hidden></p>
        <div class="viva meta">Consultando la serie anual del INA…</div></div>`).join("");
  const historias = panel.querySelectorAll(".historia");
  historiaRio.cargar().then(h => historias.forEach((p, i) => {
    p.textContent = historiaRio.frase(h, rios[i]);
    p.hidden = !p.textContent;
  }));
  panel.querySelectorAll(".viva").forEach((div, i) => {
    serieViva(rios[i]).then(({ fechas, valores }) => {
      div.innerHTML = fechas.length > 1 ? `Serie del ${fecha(fechas[0])} al ${fecha(fechas.at(-1))}${linea(valores, 320, 40)}` : "Sin datos suficientes para graficar la serie anual.";
    }).catch(() => { div.textContent = "No se pudo consultar la serie anual del INA."; });
  });
}

function abrirPunto() {
  const partes = location.hash.slice(1).split(",");
  if (partes.length !== 2 || !partes.every(s => /^-?\d+(?:\.\d+)?$/.test(s))) return;
  const p = partes.map(Number);
  if (coordenadas(...p)) { mapa.setView(p, 8); elegir(p); }
}
abrirPunto();
window.addEventListener("hashchange", abrirPunto);
mapa.on("click", ev => { const { lat, lng } = ev.latlng.wrap(); elegir([lat, lng]); });
el("ubicacion").onclick = () => {
  const aviso = el("aviso-ubicacion");
  aviso.hidden = true;
  const error = () => {
    aviso.hidden = false;
    aviso.textContent = "No se pudo obtener tu ubicación. Elegí un punto en el mapa.";
  };
  if (!navigator.geolocation) return error();
  navigator.geolocation.getCurrentPosition(pos => {
    const p = [pos.coords.latitude, pos.coords.longitude];
    mapa.setView(p, 8);
    elegir(p);
  }, error);
};
