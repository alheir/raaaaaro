const NS = "http://www.w3.org/2000/svg";
const pct = x => (x * 100).toFixed(1).replace(".", ",") + "%";
const nro = x => x.toLocaleString("es-AR");

function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  parent?.appendChild(e);
  return e;
}

// Tira de puntos: vecinas en gris, mediana negra, la mesa en rojo. Escala fija [lo, hi].
function tira(vecinas, mediana, valor, lo, hi, etiqueta) {
  const W = 300, H = 22, x = v => 4 + (W - 8) * (Math.min(Math.max(v, lo), hi) - lo) / (hi - lo);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", role: "img", "aria-label": etiqueta });
  el("line", { x1: 4, x2: W - 4, y1: H / 2, y2: H / 2, class: "raya" }, svg);
  for (const v of vecinas) el("circle", { cx: x(v), cy: H / 2, r: 2.2, class: "punto" }, svg);
  el("line", { x1: x(mediana), x2: x(mediana), y1: 3, y2: H - 3, class: "mediana" }, svg);
  el("circle", { cx: x(valor), cy: H / 2, r: 4.5, class: "esta" }, svg);
  return svg;
}

function tabla(id, filas, cols, grafico) {
  const t = document.getElementById(id);
  t.innerHTML = "<thead><tr><th>Mesa</th>" +
    cols.map(([h, , num]) => `<th class="${num ? "num" : ""}">${h}</th>`).join("") +
    '<th class="ocultable">Su circuito</th><th class="num">z</th></tr></thead>';
  const tb = t.createTBody();
  for (const r of filas) {
    const tr = tb.insertRow();
    tr.insertCell().innerHTML =
      `<strong>${r.distrito}</strong>, ${r.seccion}<br><span class="meta">Circuito ${r.circuito} · mesa ${r.mesa} · ${nro(r.electores)} electores</span>`;
    for (const [, f, num] of cols) {
      const c = tr.insertCell();
      c.textContent = f(r);
      if (num) c.className = "num";
    }
    const g = tr.insertCell();
    g.className = "ocultable";
    g.appendChild(grafico(r));
    const z = tr.insertCell();
    z.className = "num rojo";
    z.textContent = r.z.toFixed(1).replace(".", ",");
  }
}

function benford({ observado, esperado, n }) {
  const W = 600, H = 220, m = { l: 36, b: 22, t: 8 }, bw = (W - m.l) / 10, max = 0.16;
  const y = v => m.t + (H - m.t - m.b) * (1 - v / max);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: "benford", role: "img",
    "aria-label": `Segundo dígito de ${nro(n)} conteos de votos contra la predicción de Benford` });
  for (const v of [0, 0.05, 0.1, 0.15]) {
    el("line", { x1: m.l, x2: W, y1: y(v), y2: y(v), class: "raya" }, svg);
    el("text", { x: 0, y: y(v) + 4 }, svg).textContent = Math.round(v * 100) + "%";
  }
  observado.forEach((v, d) => {
    el("rect", { x: m.l + d * bw + 6, y: y(v), width: bw - 12, height: y(0) - y(v), class: "obs" }, svg);
    el("line", { x1: m.l + d * bw + 2, x2: m.l + (d + 1) * bw - 2, y1: y(esperado[d]), y2: y(esperado[d]), class: "esp" }, svg);
    el("text", { x: m.l + d * bw + bw / 2 - 3, y: H - 6 }, svg).textContent = d;
  });
  document.getElementById("benford").appendChild(svg);
}

// Gráfico de tapa: el circuito de la mesa más rara, con eje en puntos porcentuales.
function portada(r) {
  const W = 640, H = 150, lo = -0.6, hi = 0.6, x = v => 40 + (W - 80) * (v - lo) / (hi - lo), y0 = 70;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `Mesa ${r.mesa}: ${pct(r.salto)}; mediana del circuito ${pct(r.mediana)}` });
  for (let v = -0.6; v <= 0.61; v += 0.2) {
    el("line", { x1: x(v), x2: x(v), y1: 20, y2: 115, class: Math.abs(v) < 1e-9 ? "cero" : "raya" }, svg);
    el("text", { x: x(v), y: 135, "text-anchor": "middle" }, svg).textContent =
      (v > 0.001 ? "+" : "") + Math.round(v * 100) + " pts";
  }
  r.vecinas.forEach((v, i) => {
    if (v === r.salto) return;
    el("circle", { cx: x(v), cy: y0 + ((i * 37) % 9 - 4) * 5, r: 7, class: "punto" }, svg);
  });
  el("circle", { cx: x(r.salto), cy: y0, r: 13, class: "esta latido" }, svg);
  el("text", { x: x(r.salto) + 20, y: y0 - 18, class: "rotulo" }, svg).textContent = `mesa ${r.mesa}`;
  el("text", { x: x(r.mediana), y: 14, "text-anchor": "middle", class: "rotulo-gris" }, svg).textContent = "sus vecinas";
  document.getElementById("portada").appendChild(svg);
}

// La nota de cada año declara <article data-anio="2019">; sin atributo es 2023 (y la tapa).
const ANIO = document.querySelector("[data-anio]")?.dataset.anio || "2023";
const corto = v => ({ General: "gen.", Balotaje: "bal.", PASO: "PASO" })[v] || v;
fetch(`/data/elecciones${ANIO === "2023" ? "" : "_" + ANIO}.json`).then(r => r.json()).then(d => {
  if (document.getElementById("portada")) return portada(d.saltos[0]);
  // "Frente de Todos" -> "FdT" en los encabezados, para que la tabla entre
  const F = d.fuerza.length > 6 && d.fuerza.includes(" ") ? d.fuerza.split(" ").map(w => w.length > 3 ? w[0].toUpperCase() : w[0]).join("") : d.fuerza.length > 6 ? d.fuerza.slice(0, 4) + "." : d.fuerza;
  const [v1, v2] = d.vueltas;
  if (d.saltos.length) tabla("saltos", d.saltos, [
    [`Votos ${corto(v1)}/${corto(v2)}`, r => `${nro(r.votos_uno)} / ${nro(r.votos)}`, true],
    [`${F} ${corto(v1)}`, r => pct(r.f_uno), true],
    [`${F} ${corto(v2)}`, r => pct(r.f_dos), true],
  ], r => tira(r.vecinas, r.mediana, r.salto, -0.6, 0.9,
    `Salto de ${pct(r.salto)} contra una mediana de ${pct(r.mediana)}`));

  tabla("desvio", d.desvio, [
    ["Votos", r => nro(r.votos), true],
    [F, r => pct(r.f), true],
    ["Mediana", r => pct(r.mediana), true],
  ], r => tira(r.vecinas, r.mediana, r.f, 0, 1,
    `${F} ${pct(r.f)} contra una mediana de ${pct(r.mediana)}`));

  tabla("participacion", d.participacion, [
    ["Votos", r => nro(r.votos), true],
    ["Particip.", r => pct(r.participacion), true],
    ["Mediana", r => pct(r.mediana), true],
  ], r => tira(r.vecinas, r.mediana, r.participacion, 0, 1,
    `Participación ${pct(r.participacion)} contra una mediana de ${pct(r.mediana)}`));

  const total = Object.values(d.mesas).reduce((a, b) => a + b, 0);
  const imp = document.getElementById("imposibles");
  if (!d.imposibles_total) {
    imp.textContent = `No se registraron casos. Ninguna de las ${nro(total)} mesas con votos cargados supera la cantidad de electores habilitados.`;
  } else {
    imp.textContent = `${nro(d.imposibles_total)} ${d.imposibles_total === 1 ? "mesa tiene" : "mesas tienen"} más votos que electores habilitados:`;
    const t = document.getElementById("imposibles-tabla");
    t.innerHTML = "<thead><tr><th>Mesa</th><th>Elección</th><th class='num'>Votos</th><th class='num'>Electores</th></tr></thead><tbody>" +
      d.imposibles.map(r => `<tr><td><strong>${r.distrito}</strong>, ${r.seccion}<br><span class="meta">Circuito ${r.circuito} · mesa ${r.mesa}</span></td>
        <td>${r.eleccion}</td><td class="num rojo">${nro(r.votos)}</td><td class="num">${nro(r.electores)}</td></tr>`).join("") + "</tbody>";
  }

  benford(d.benford2);
});
