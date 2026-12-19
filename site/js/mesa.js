// "Buscá tu mesa": año + provincia + número -> ficha de la mesa contra las de su circuito.
// /elecciones/#mesa=<año>-<distrito>-<mesa>  (también acepta el viejo #mesa=<distrito>-<mesa>, que es 2023)
(() => {
  const form = document.getElementById("tu-mesa"), ficha = document.getElementById("ficha-mesa");
  if (!form) return;
  const [selAnio, selProv] = form.querySelectorAll("select"), num = form.querySelector("input");
  const pct = x => x == null ? "–" : (x * 100).toLocaleString("es-AR", { maximumFractionDigits: 1 }) + "%";
  const pts = x => x == null ? "–" : (x > 0 ? "+" : "") + (x * 100).toLocaleString("es-AR", { maximumFractionDigits: 1 }) + " pts";
  const nro = x => x == null ? "–" : x.toLocaleString("es-AR");
  const div = (a, b) => a == null || !b ? null : a / b;
  const cache = {};
  const shard = (anio, id) => cache[`${anio}/${id}`] ??= fetch(`/data/mesas/${anio}/${id}.json`).then(r => r.json());
  let anios = [];

  const provincias = () => {
    const prev = selProv.value, a = anios.find(x => x.anio == selAnio.value);
    selProv.innerHTML = Object.entries(a.distritos).map(([id, n]) => `<option value="${id}">${n}</option>`).join("");
    if (prev) selProv.value = prev;
  };
  fetch("/data/mesas/indice.json").then(r => r.json()).then(ix => {
    anios = ix.sort((a, b) => b.anio - a.anio);
    selAnio.innerHTML = anios.map(a => `<option value="${a.anio}"${a.anio == (document.querySelector("[data-anio]")?.dataset.anio || 2023) ? " selected" : ""}>${a.anio} · ${a.cargo}</option>`).join("");
    provincias();
    desdeHash();
  });
  selAnio.addEventListener("change", provincias);

  function linea(nombre, v, med, z, f = pct) {
    const raro = z != null && Math.abs(z) >= 5;
    return `<tr${raro ? ' class="rojo"' : ""}><td>${nombre}</td><td class="num">${f(v)}</td><td class="num">${f(med)}</td>
      <td class="num">${z == null ? "–" : (raro ? "<b>" : "") + Math.abs(z).toLocaleString("es-AR") + (raro ? "</b>" : "")}</td></tr>`;
  }

  const ART = { General: "la general", Balotaje: "el balotaje", PASO: "las PASO" };
  async function mostrar(anio, did, n, secc) {
    const a = anios.find(x => x.anio == anio), d = await shard(anio, did);
    const ms = d.mesas.filter(x => +x[0] === +n && (!secc || x[1] == secc));
    ficha.hidden = false;
    if (!ms.length) { ficha.innerHTML = `<p class="meta">No encontramos la mesa ${n} de ${d.distrito} en los datos provisorios de ${anio}.</p>`; return; }
    if (ms.length > 1) {  // en PBA la numeración se repite entre partidos
      ficha.innerHTML = `<p class="volanta">Tu mesa · ${anio}</p><p>Hay ${ms.length} mesas ${n} en ${d.distrito}. ¿En qué ${did == 2 ? "partido" : "sección"} votás?</p>
        <p>${ms.sort((x, y) => d.secciones[x[1]].localeCompare(d.secciones[y[1]])).map(x => `<a class="boton-chico" href="#mesa=${anio}-${did}-${n}-${x[1]}">${d.secciones[x[1]]}</a>`).join(" ")}</p>`;
      return;
    }
    const m = ms[0];
    const [mesa, sec, circ, el, t1, p1, a1, b1, t2, p2, a2, b2, zp, zf, zs] = m;
    const c = d.circuitos[`${sec}|${circ}`] || [];
    const dos = a.vueltas.length === 2, F = a[a.f];
    const fu = div(a.f === "a" ? a1 : b1, p1), fd = dos ? div(a.f === "a" ? a2 : b2, p2) : fu;
    const vuelta = (nom, t, p, va, vb) => t == null ? `Sin datos para ${ART[nom]}.` : `En ${dos ? ART[nom] : "la elección"} el escrutinio provisorio registró ${nro(t)} ${t === 1 ? "voto" : "votos"}`
      + `${nom === a.vueltas[0] ? ` (${pct(div(t, el))} del padrón)` : ""}: ${a.a} ${pct(div(va, p))}, ${a.b} ${pct(div(vb, p))}.`;
    const desvios = [zp, zf, zs].filter(z => z != null).map(Math.abs);
    const zmax = Math.max(...desvios);
    ficha.innerHTML = `<p class="volanta">Tu mesa · ${anio}, ${a.cargo.toLowerCase()}</p>
      <h3>Mesa ${mesa} · ${d.secciones[sec]}, ${d.distrito}</h3>
      <p class="meta">Circuito ${circ} · ${nro(el)} electores${c[3] ? ` · ${c[3]} mesas comparables en el circuito` : ""}</p>
      <p>${vuelta(a.vueltas[0], t1, p1, a1, b1)}${dos ? " " + vuelta(a.vueltas[1], t2, p2, a2, b2) : ""}</p>
      <table><thead><tr><th></th><th class="num">Esta mesa</th><th class="num">Su circuito</th><th class="num">Puntaje |z|</th></tr></thead><tbody>
        ${linea(`Participación${dos ? ` en ${ART[a.vueltas[0]]}` : ""}`, div(t1, el), c[0], zp)}
        ${linea(`${F}${dos ? ` en ${ART[a.vueltas[1]]}` : ""}`, fd, c[1], zf)}
        ${dos ? linea(`Cambio de ${F}, ${a.vueltas[0] === "PASO" ? "PASO" : a.vueltas[0].toLowerCase()} → ${a.vueltas[1].toLowerCase()}`, fd != null && fu != null ? fd - fu : null, c[2], zs, pts) : ""}
      </tbody></table>
      <p>${!desvios.length ? "No hay datos suficientes para comparar esta mesa. Se necesitan al menos 50 votos positivos por mesa y 8 mesas comparables en el circuito."
           : zmax >= 5 ? `<b class="rojo">Al menos un resultado se aparta del resto del circuito.</b> La diferencia, por sí sola, no demuestra una irregularidad.`
           : "No se observaron diferencias inusuales con el resto del circuito en los datos que se pudieron comparar."}</p>
      <p class="meta"><a href="#mesa=${anio}-${did}-${mesa}-${sec}">Enlace a esta mesa</a> · El puntaje mide cuánto se aparta la mesa de la mediana del circuito. Se destacan los valores de 5 o más. La fuerza de referencia es ${F}.</p>`;
    ficha.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" });
  }

  form.addEventListener("submit", e => {
    e.preventDefault();
    if (num.value) location.hash = `mesa=${selAnio.value}-${selProv.value}-${+num.value}`;
  });
  function desdeHash() {
    const h = location.hash.match(/^#mesa=(?:(\d{4})-)?(\d+)-(\d+)(?:-(\d+))?$/);
    if (!h || !anios.length) return;
    const anio = h[1] || "2023";
    selAnio.value = anio; provincias(); selProv.value = h[2]; num.value = h[3];
    mostrar(anio, h[2], h[3], h[4]);
  }
  addEventListener("hashchange", desdeHash);
})();
