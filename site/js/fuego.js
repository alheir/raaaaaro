const CONAE = "https://focosdecalor.conae.gov.ar/geoserver/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=FocosDeCalor:FocosGOES_24hs&outputFormat=application/json";
const INA = "https://alerta.ina.gob.ar/a5/obs/puntual/observaciones";
const RADIO_KM = 50;

const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const num = (x, d = 2) => x.toLocaleString("es-AR", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = x => Math.round(x * 100) + "%";
const gmaps = (lat, lon) => `https://www.google.com/maps/search/?api=1&query=${lat},${lon}`;
const fecha = iso => new Date(iso + "T12:00").toLocaleDateString("es-AR", { day: "numeric", month: "short" });
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

function km(a, b) {
  const R = 6371, r = Math.PI / 180, dLat = (b[0] - a[0]) * r, dLon = (b[1] - a[1]) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

// Línea de un año con el último valor en rojo.
function linea(serie, W = 220, H = 36) {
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

let focos = [], estaciones = [], marca = null;

const cargaFocos = fetch(CONAE).then(r => r.json()).then(g => {
  focos = g.features.map(f => ({
    lat: f.geometry.coordinates[1], lon: f.geometry.coordinates[0],
    hora: f.properties["Fecha_Local_UTC-3"], frp: f.properties.Fire_Radiative_Power,
  }));
  const capa = L.layerGroup().addTo(mapa);
  for (const f of focos) {
    L.circleMarker([f.lat, f.lon], { radius: 2.5, stroke: false, fillColor: css("--rojo"), fillOpacity: .75, className: "foco" }).addTo(capa);
  }
  document.getElementById("estado").textContent = `${focos.length.toLocaleString("es-AR")} focos de calor en Sudamérica en las últimas 24 horas`;
}).catch(() => { document.getElementById("estado").textContent = "No se pudieron obtener los focos de la CONAE."; });

fetch("/data/rios.json").then(r => r.json()).then(d => {
  estaciones = d.estaciones;
  const porId = Object.fromEntries(estaciones.map(e => [e.id, e]));
  for (const e of estaciones) {
    L.circleMarker([e.lat, e.lon], {
      radius: 3.5, color: css("--tinta"), weight: .8, opacity: .55, fillColor: css("--tinta"), fillOpacity: e.pct * .75,
    }).bindTooltip(`${esc(e.nombre)}${e.rio ? " · " + esc(e.rio) : ""}: ${pct(e.pct)}`).on("click", () => elegir([e.lat, e.lon]))
      .addTo(mapa);
  }
  const alerta = d.en_alerta.map(i => porId[i]).sort((a, b) => (b.altura - b.alerta) - (a.altura - a.alerta));
  document.getElementById("titulo-alerta").textContent =
    `${alerta.length} estaciones superan el nivel de alerta`;
  ranking("en_alerta", alerta, e => `+${num(e.altura - e.alerta)} m`, "Sobre alerta");
  const h = location.hash.slice(1).split(",").map(Number);
  if (h.length === 2 && h.every(Number.isFinite)) { mapa.setView(h, 8); cargaFocos.finally(() => elegir(h)); }
  ranking("altos", d.altos.map(i => porId[i]), e => `${pct(e.pct)}`, "Percentil");
  ranking("subidas", d.subidas.map(i => porId[i]), e => `${e.cambio7 > 0 ? "+" : ""}${num(e.cambio7)} m`, "7 días");
  ranking("bajos", d.bajos.map(i => porId[i]), e => `${pct(e.pct)}`, "Percentil");
  const g = new Date(d.generado);
  document.getElementById("actualizado").textContent =
    `Ríos actualizados el ${g.toLocaleDateString("es-AR", { day: "numeric", month: "long" })}, ${g.toLocaleTimeString("es-AR", { hour: "2-digit", minute: "2-digit", hour12: false })} h`;
  document.getElementById("generado").textContent =
    `Rankings calculados el ${g.toLocaleDateString("es-AR", { dateStyle: "long" })} a las ${g.toLocaleTimeString("es-AR", { hour: "2-digit", minute: "2-digit", hour12: false })} con ${estaciones.length} estaciones.`;
});

function ranking(id, filas, valor, titulo) {
  document.getElementById(id).innerHTML = `<thead><tr><th>Estación</th><th class="num">Altura</th><th class="num">${titulo}</th><th class="ocultable">Último año</th></tr></thead><tbody>` +
    filas.map(e => `<tr>
      <td><strong>${esc(e.rio || e.nombre)}</strong>${e.rio ? ", " + esc(e.nombre) : ""}<br>
        <span class="meta">${fecha(e.fecha)} · <a href="${gmaps(e.lat, e.lon)}" target="_blank" rel="noopener">ver en el mapa ↗</a></span></td>
      <td class="num">${num(e.altura)} m</td><td class="num rojo">${valor(e)}</td>
      <td class="ocultable">${e.serie ? linea(e.serie) : ""}</td></tr>`).join("") + "</tbody>";
}

async function serieViva(e) {
  const hasta = new Date(Date.now() + 864e5).toISOString().slice(0, 10);
  const desde = new Date(Date.now() - 366 * 864e5).toISOString().slice(0, 10);
  const obs = await fetch(`${INA}?series_id=${e.id}&timestart=${desde}&timeend=${hasta}&format=json`).then(r => r.json());
  const dias = {};
  for (const o of obs) if (o.valor != null) (dias[o.timestart.slice(0, 10)] ??= []).push(o.valor);
  return Object.keys(dias).sort().map(k => dias[k].reduce((a, b) => a + b) / dias[k].length);
}

async function elegir(p) {
  history.replaceState(null, "", `#${p[0].toFixed(3)},${p[1].toFixed(3)}`);
  if (marca) marca.remove();
  marca = L.circleMarker(p, { radius: 9, color: css("--rojo"), weight: 2.5, fill: false, className: "elegido" }).addTo(mapa);
  const cerca = focos.map(f => ({ ...f, d: km(p, [f.lat, f.lon]) })).filter(f => f.d <= RADIO_KM).sort((a, b) => a.d - b.d);
  const rios = estaciones.map(e => ({ ...e, d: km(p, [e.lat, e.lon]) })).sort((a, b) => a.d - b.d).slice(0, 3);
  const panel = document.getElementById("cerca");
  panel.innerHTML = `
    <div class="cerca-col">
      <h3>Fuego a menos de ${RADIO_KM} km</h3>
      ${cerca.length
        ? `<p><span class="cifra-chica">${cerca.length}</span> foco${cerca.length > 1 ? "s" : ""} en 24 h. El más cercano, a ${num(cerca[0].d, 0)} km (${esc(cerca[0].hora.slice(11, 16))} h).
           <a href="${gmaps(cerca[0].lat, cerca[0].lon)}" target="_blank" rel="noopener">Ver en el mapa ↗</a></p>`
        : `<p>No se registraron focos en las últimas 24 horas.</p>`}
    </div>
    <div class="cerca-col">
      <h3>Los ríos más cercanos</h3>
      ${rios.map(e => `<div class="rio" data-id="${e.id}">
        <p><strong>${esc(e.rio || e.nombre)}</strong>${e.rio ? ", " + esc(e.nombre) : ""} <span class="meta">a ${num(e.d, 0)} km</span><br>
        ${num(e.altura)} m el ${fecha(e.fecha)}, percentil <span class="rojo">${pct(e.pct)}</span> del año${e.cambio7 != null ? `, ${e.cambio7 >= 0 ? "+" : ""}${num(e.cambio7)} m en 7 días` : ""}.
        <a href="${gmaps(e.lat, e.lon)}" target="_blank" rel="noopener">Mapa ↗</a></p>
        <div class="viva meta">Consultando la serie anual del INA…</div></div>`).join("")}
    </div>`;
  for (const e of rios) {
    const div = panel.querySelector(`.rio[data-id="${e.id}"] .viva`);
    serieViva(e).then(s => { div.innerHTML = s.length > 2 ? linea(s, 320, 40) : "Sin datos del último año."; })
      .catch(() => { div.textContent = "El INA no respondió la consulta."; });
  }
}

mapa.on("click", ev => elegir([ev.latlng.lat, ev.latlng.lng]));
document.getElementById("ubicacion").onclick = () => navigator.geolocation?.getCurrentPosition(
  pos => { const p = [pos.coords.latitude, pos.coords.longitude]; mapa.setView(p, 8); elegir(p); },
  () => { document.getElementById("estado").textContent = "No se pudo obtener tu ubicación. Elegí un punto en el mapa."; });
