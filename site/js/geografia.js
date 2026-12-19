// Geografía rara: tablas a partir de /data/geografia.json
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const nro = (x, d = 0) => x.toLocaleString("es-AR", { maximumFractionDigits: d });
  const mapa = f => `<a href="https://www.openstreetmap.org/?mlat=${f.lat}&mlon=${f.lon}#map=13/${f.lat}/${f.lon}" target="_blank" rel="noopener">ver en el mapa</a>`;
  const lugar = f => `<strong>${esc(f.nombre)}</strong><br><span class="meta">${esc(f.depto ? f.depto + ", " : "")}${esc(f.provincia)} · ${esc(f.tipo.toLowerCase())} · ${mapa(f)}</span>`;
  const tabla = (id, cab, filas) => document.getElementById(id).innerHTML =
    `<thead><tr>${cab.map(([h, n]) => `<th${n ? ' class="num"' : ""}>${h}</th>`).join("")}</tr></thead><tbody>${filas.join("")}</tbody>`;

  fetch("/data/geografia.json").then(r => r.json()).then(d => {
    const dp = d.dos_provincias, FUENTE = { INDEC: "INDEC", EDUCACION: "Educación", OTRO: "otra fuente" };
    const reg = f => `${esc(f.provincia)}<br><span class="meta">${esc(f.depto)} · ${esc(f.tipo.toLowerCase())} · ${FUENTE[f.fuente] || esc(f.fuente)}</span>`;
    tabla("homonimos", [["Lugar"], ["Un registro"], ["El otro"], ["Separación", 1]], dp.top.map(p =>
      `<tr><td><strong>${esc(p.nombre)}</strong><br><span class="meta">${mapa(p.a)}</span></td><td>${reg(p.a)}</td><td>${reg(p.b)}</td>
       <td class="num rojo">${nro(p.km * 1000, 0)} m</td></tr>`));
    const [lim, n] = dp.limites[0];
    document.getElementById("dos-intro").insertAdjacentHTML("beforeend", ` Son ${dp.total} casos; ${n} están sobre el límite entre ${esc(lim)}.`);
    tabla("aislados", [["Asentamiento"], ["Vecino más cercano", 1]], d.aislados.map(f =>
      `<tr><td>${lugar(f)}</td><td class="num rojo">${nro(f.vecino_km, 1)} km</td></tr>`));
    const a = d.antarticos[0];
    document.getElementById("antartida").innerHTML = `Quedan aparte las bases y destacamentos antárticos: el más aislado de la base es ${esc(a.nombre)}, a ${nro(a.vecino_km, 1)} km de su vecino más próximo (${mapa(a)}).`;

    tabla("repetidos", [["Nombre"], ["Veces", 1], ["Provincias", 1]], d.repetidos.map(r =>
      `<tr><td><strong>${esc(r.nombre)}</strong></td><td class="num">${r.veces}</td><td class="num">${r.provincias}</td></tr>`));

    document.getElementById("km-intro").innerHTML = `${d.kilometros.total} asentamientos se llaman "Kilómetro" seguido de un número. Suelen tomar el nombre de una estación de tren o de un <a href="https://es.wikipedia.org/wiki/Hito_kilom%C3%A9trico" target="_blank" rel="noopener">hito kilométrico</a>: la distancia, en kilómetros, desde el origen de la línea férrea o de la ruta. Los de número más alto:`;
    tabla("kilometros", [["Asentamiento"], ["Km", 1]], d.kilometros.top.map(f =>
      `<tr><td>${lugar(f)}</td><td class="num">${nro(f.km)}</td></tr>`));

    document.getElementById("cortos").innerHTML = d.cortos.map(f =>
      `<strong>${esc(f.nombre)}</strong> <span class="meta">(${esc(f.provincia)}, ${mapa(f)})</span>`).join(" · ");
  });
})();
