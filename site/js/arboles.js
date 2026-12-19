// Árboles solitarios: /data/arboles.json
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const nro = x => x.toLocaleString("es-AR");
  const mapa = f => `<a href="https://www.google.com/maps/search/?api=1&query=${f.lat},${f.lon}" target="_blank" rel="noopener">ver en el mapa</a> · <a href="https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${f.lat},${f.lon}" target="_blank" rel="noopener">ver la vereda</a>`;
  const wiki = e => `https://es.wikipedia.org/w/index.php?search=${encodeURIComponent(e)}`;

  document.addEventListener("raaaaaro:indices", async ({ detail: { arboles } }) => {
    const intro = document.getElementById("arboles-intro");
    let d;
    try { d = await arboles(); }
    catch {
      intro.textContent = "No se pudo cargar el censo. Probá recargar la página.";
      return;
    }
    const nombre = e => `<a href="${wiki(e)}" target="_blank" rel="noopener"><i>${esc(e)}</i></a>${d.comunes[e] ? ` <span class="meta">(${esc(d.comunes[e])})</span>` : ""}`;
    document.getElementById("arboles-bajada").textContent = `El censo de 2017–18 registró ${nro(d.arboles)} árboles de ${nro(d.especies)} especies en las veredas porteñas. Uno de cada tres era un fresno americano; ${d.ejemplares.length} especies identificadas aparecían una sola vez en toda la ciudad.`;
    document.getElementById("arboles-top").innerHTML = `<thead><tr><th>Especie</th><th class="num">Árboles</th><th class="num">Del total</th></tr></thead><tbody>` +
      d.top.map(([e, n]) => `<tr><td>${nombre(e)}</td><td class="num">${nro(n)}</td><td class="num">${(n / d.arboles * 100).toLocaleString("es-AR", { maximumFractionDigits: 1 })}%</td></tr>`).join("") + "</tbody>";
    intro.textContent = `Estas ${d.ejemplares.length} direcciones corresponden al censo de 2017–18. El árbol puede no estar hoy en esa vereda.`;
    intro.insertAdjacentHTML("afterend", `<div class="buscador">
      <label for="arbol-q" class="meta">Filtrar por especie, nombre común o dirección</label>
      <input id="arbol-q" type="search" placeholder="Ej.: cajú o Gaona" autocomplete="off">
      <span class="chico" role="status" id="arbol-total"></span></div>`);
    const lista = document.getElementById("arboles"), input = document.getElementById("arbol-q");
    lista.innerHTML = d.ejemplares.map(e =>
      `<li id="${e.ancla}" tabindex="-1">${nombre(e.especie)}<br><span class="meta">${esc(e.direccion)}, comuna ${esc(e.comuna)} · ${mapa(e)} · <a href="#${e.ancla}">enlace a este árbol</a></span></li>`).join("");
    function filtrar() {
      const palabras = d.clave(input.value).split(" ").filter(Boolean);
      let total = 0;
      d.ejemplares.forEach((e, i) => {
        const coincide = palabras.every(p => e.n.includes(p));
        lista.children[i].hidden = !coincide;
        if (coincide) total++;
      });
      document.getElementById("arbol-total").textContent = palabras.length ? `${total} de ${d.ejemplares.length}` : "";
    }
    input.addEventListener("input", filtrar);
    function ubicar() {
      if (!location.hash.startsWith("#arbol=")) return;
      const arbol = document.getElementById(location.hash.slice(1));
      if (!arbol) return;
      if (arbol.hidden) { input.value = ""; filtrar(); }
      arbol.focus({ preventScroll: true });
      arbol.scrollIntoView({ block: "center" });
    }
    addEventListener("hashchange", ubicar);
    ubicar();
  }, { once: true });
})();
