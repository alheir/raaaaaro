// Geografía rara: tablas a partir de /data/geografia.json
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const nro = (x, d = 0) => x.toLocaleString("es-AR", { maximumFractionDigits: d });
  const mapa = f => `<a href="https://www.google.com/maps/search/?api=1&query=${f.lat},${f.lon}" target="_blank" rel="noopener">ver en el mapa</a>`;
  const lugar = f => `<strong>${esc(f.nombre)}</strong><br><span class="meta">${esc(f.depto ? f.depto + ", " : "")}${esc(f.provincia)} · ${esc(f.tipo.toLowerCase())} · ${mapa(f)}</span>`;
  const tabla = (id, cab, filas) => document.getElementById(id).innerHTML =
    `<thead><tr>${cab.map(([h, n]) => `<th${n ? ' class="num"' : ""}>${h}</th>`).join("")}</tr></thead><tbody>${filas.join("")}</tbody>`;
  const enlace = nombre => `#lugar=${encodeURIComponent(nombre)}`;
  const FUENTE = { INDEC: "INDEC", EDUCACION: "Educación", OTRO: "otra fuente" };

  // El resumen de la nota y la ficha son independientes: la ficha necesita
  // el índice completo recién al buscar o al llegar con #lugar=...
  document.addEventListener("raaaaaro:indices", ({ detail: { lugares } }) => {
    const input = document.getElementById("lugar-q"), caja = document.getElementById("ficha-lugar");
    input.form.addEventListener("submit", e => {
      e.preventDefault();
      const q = input.value.trim();
      if (!q) return;
      if (location.hash === enlace(q)) ficha();
      else location.hash = enlace(q);
    });

    async function ficha() {
      const hash = location.hash, params = new URLSearchParams(hash.slice(1));
      const q = params.get("lugar")?.trim(), elegido = Number(params.get("registro")) - 1;
      if (!q) { caja.hidden = true; return; }
      input.value = q;
      caja.hidden = false;
      caja.textContent = "Buscando en la BAHRA…";
      let indice;
      try { indice = await lugares(); }
      catch {
        if (hash !== location.hash) return;
        caja.textContent = "No se pudo cargar el índice de lugares. Volvé a buscar para reintentar.";
        seccion.scrollIntoView({ block: "start" });
        return;
      }
      if (hash !== location.hash) return;
      const filas = indice.buscar(q);
      const provincias = new Set(filas.map(f => f.provincia)).size;
      const seleccion = filas.find(f => f.id === elegido);
      const total = `${nro(filas.length)} ${filas.length === 1 ? "registro" : "registros"} en ${nro(provincias)} ${provincias === 1 ? "provincia" : "provincias"}`;
      const variantes = filas.filter(f => f.original !== f.base).length;
      caja.innerHTML = `<h4 tabindex="-1">${esc(q)} · ${filas.length ? total : "sin coincidencias"}</h4>
        ${filas.length ? `<p class="chico">Numeramos las filas de esta copia de la BAHRA para distinguirlas. No son códigos oficiales.</p>` : ""}
        ${variantes ? `<p class="chico">${variantes === 1 ? "Un registro lleva" : `${variantes} registros llevan`} una aclaración entre paréntesis. Se conserva el nombre original.</p>` : ""}
        ${filas.some(f => f.cercanos.length) ? `<p class="chico">Se indican las distancias a otros registros del mismo nombre o sus variantes a menos de 1 km, incluso dentro de la misma provincia.</p>` : ""}
        <ol class="lugares"></ol><button type="button" hidden>Mostrar más registros</button>`;
      const lista = caja.querySelector("ol"), mas = caja.querySelector("button");
      function fila(f) {
        const url = enlace(f.base) + `&amp;registro=${f.id + 1}`;
        const cerca = f.cercanos.map(([id, metros]) => {
          const otro = indice.registros[id];
          return `<a href="${enlace(otro.base)}&amp;registro=${id + 1}">${nro(metros)} m al registro ${id + 1} (${esc(otro.provincia)})</a>`;
        });
        return `<li${f === seleccion ? ' class="lugar-elegido" tabindex="-1"' : ""}>
          <strong>${esc(f.original)}</strong> · ${esc([f.depto, f.provincia].filter(Boolean).join(", "))}<br>
          <span class="meta">${esc(f.tipo)} · ${esc(FUENTE[f.fuente] || f.fuente)} · ${mapa(f)} · <a href="${url}">registro ${f.id + 1}</a></span>
          ${cerca.length ? `<div class="chico">${cerca.join(" · ")}</div>` : ""}</li>`;
      }
      // Los grupos de homónimos entran completos. Para búsquedas amplias,
      // no crear miles de nodos de golpe.
      let inicio = 0;
      function mostrar() {
        const lote = filas.slice(inicio, inicio + 100);
        lista.insertAdjacentHTML("beforeend", lote.map(fila).join(""));
        inicio += lote.length;
        mas.hidden = inicio >= filas.length;
      }
      mostrar();
      mas.addEventListener("click", mostrar);
      const destino = caja.querySelector(".lugar-elegido") || caja.querySelector("h4");
      destino.focus({ preventScroll: true });
      destino.scrollIntoView({ block: "start" });
    }
    addEventListener("hashchange", ficha);
    ficha();
  }, { once: true });

  fetch("/data/geografia.json").then(r => r.json()).then(d => {
    const dp = d.dos_provincias;
    const reg = f => `${esc(f.provincia)}<br><span class="meta">${esc(f.depto)} · ${esc(f.tipo.toLowerCase())} · ${FUENTE[f.fuente] || esc(f.fuente)}</span>`;
    tabla("homonimos", [["Lugar"], ["Un registro"], ["El otro"], ["Separación", 1]], dp.top.map(p =>
      `<tr><td><strong><a href="${enlace(p.nombre)}">${esc(p.nombre)}</a></strong><br><span class="meta">${mapa(p.a)}</span></td><td>${reg(p.a)}</td><td>${reg(p.b)}</td>
       <td class="num rojo">${nro(p.km * 1000, 0)} m</td></tr>`));
    const [lim, n] = dp.limites[0];
    document.getElementById("dos-intro").insertAdjacentHTML("beforeend", ` Son ${dp.total} casos; ${n} combinan registros de ${esc(lim)}.`);
    tabla("aislados", [["Asentamiento"], ["Vecino más cercano", 1]], d.aislados.map(f =>
      `<tr><td>${lugar(f)}</td><td class="num rojo">${nro(f.vecino_km, 1)} km</td></tr>`));
    const a = d.antarticos[0];
    document.getElementById("antartida").innerHTML = `Quedan aparte las bases y destacamentos antárticos: el más aislado de la base es ${esc(a.nombre)}, a ${nro(a.vecino_km, 1)} km de su vecino más próximo (${mapa(a)}).`;

    tabla("repetidos", [["Nombre"], ["Veces", 1], ["Provincias", 1]], d.repetidos.map(r =>
      `<tr><td><strong><a href="${enlace(r.nombre)}">${esc(r.nombre)}</a></strong></td><td class="num">${r.veces}</td><td class="num">${r.provincias}</td></tr>`));

    document.getElementById("km-intro").innerHTML = `${d.kilometros.total} asentamientos se llaman "Kilómetro" seguido de un número. Suelen tomar el nombre de una estación de tren o de un <a href="https://es.wikipedia.org/wiki/Hito_kilom%C3%A9trico" target="_blank" rel="noopener">hito kilométrico</a>: la distancia, en kilómetros, desde el origen de la línea férrea o de la ruta. Los de número más alto:`;
    tabla("kilometros", [["Asentamiento"], ["Km", 1]], d.kilometros.top.map(f =>
      `<tr><td>${lugar(f)}</td><td class="num">${nro(f.km)}</td></tr>`));

    document.getElementById("cortos").innerHTML = d.cortos.map(f =>
      `<strong>${esc(f.nombre)}</strong> <span class="meta">(${esc(f.provincia)}, ${mapa(f)})</span>`).join(" · ");
  }).catch(() => {
    document.getElementById("dos-intro").insertAdjacentText("beforeend", " No se pudieron cargar las tablas. Probá recargar la página.");
  });
})();
