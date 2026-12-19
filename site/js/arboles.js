// Árboles solitarios: /data/arboles.json
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const nro = x => x.toLocaleString("es-AR");
  const mapa = f => `<a href="https://www.google.com/maps/search/?api=1&query=${f.lat},${f.lon}" target="_blank" rel="noopener">ver en el mapa</a> · <a href="https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${f.lat},${f.lon}" target="_blank" rel="noopener">ver la vereda</a>`;
  const wiki = e => `https://es.wikipedia.org/w/index.php?search=${encodeURIComponent(e)}`;
  // nombres comunes solo donde no hay duda
  const COMUN = { "Fraxinus pennsylvanica": "fresno americano", "Platanus x acerifolia": "plátano", "Ficus benjamina": "ficus",
                  "Tilia x moltkei": "tilo", "Melia azedarach": "paraíso",
                  "Anacardium occidentale": "castaño de cajú", "Roystonea regia": "palma real cubana", "Quercus rubra": "roble rojo",
                  "Cajanus cajana": "guandú", "Eucalyptus globulus var. globulus": "eucalipto blanco", "Alnus glutinosa": "aliso negro" };
  const nombre = e => `<a href="${wiki(e)}" target="_blank" rel="noopener"><i>${esc(e)}</i></a>${COMUN[e] ? ` <span class="meta">(${COMUN[e]})</span>` : ""}`;

  fetch("/data/arboles.json").then(r => r.json()).then(d => {
    document.getElementById("arboles-bajada").textContent = `El censo de las veredas porteñas registra ${nro(d.arboles)} árboles de ${nro(d.especies)} especies. Uno de cada tres es un fresno americano; ${d.ejemplares.length} especies aparecen una sola vez en toda la ciudad.`;
    document.getElementById("arboles-top").innerHTML = `<thead><tr><th>Especie</th><th class="num">Árboles</th><th class="num">Del total</th></tr></thead><tbody>` +
      d.top.map(([e, n]) => `<tr><td>${nombre(e)}</td><td class="num">${nro(n)}</td><td class="num">${(n / d.arboles * 100).toLocaleString("es-AR", { maximumFractionDigits: 1 })}%</td></tr>`).join("") + "</tbody>";
    document.getElementById("arboles-intro").textContent = `${d.ejemplares.length} especies con un único ejemplar en las veredas de la ciudad, con su dirección:`;
    document.getElementById("arboles").innerHTML = d.ejemplares.map(e =>
      `<li>${nombre(e.especie)}<br><span class="meta">${esc(e.direccion)}, comuna ${esc(e.comuna)} · ${mapa(e)}</span></li>`).join("");
  });
})();
