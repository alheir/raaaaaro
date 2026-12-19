// "Buscá tu mesa": provincia + número -> ficha de la mesa contra las de su circuito. /elecciones/#mesa=<distrito>-<mesa>
(() => {
  const form = document.getElementById("tu-mesa"), ficha = document.getElementById("ficha-mesa");
  if (!form) return;
  const sel = form.querySelector("select"), num = form.querySelector("input");
  const pct = x => x == null ? "–" : (x * 100).toLocaleString("es-AR", { maximumFractionDigits: 1 }) + "%";
  const nro = x => x == null ? "–" : x.toLocaleString("es-AR");
  const cache = {};
  const shard = id => cache[id] ??= fetch(`/data/mesas/${id}.json`).then(r => r.json());

  fetch("/data/mesas/indice.json").then(r => r.json()).then(ix => {
    sel.innerHTML = ix.map(d => `<option value="${d.id}">${d.distrito}</option>`).join("");
    desdeHash();
  });

  const pts = x => x == null ? "–" : (x > 0 ? "+" : "") + (x * 100).toLocaleString("es-AR", { maximumFractionDigits: 1 }) + " pts";
  function linea(nombre, v, med, z, f = pct) {
    const raro = z != null && Math.abs(z) >= 5;
    return `<tr${raro ? ' class="rojo"' : ""}><td>${nombre}</td><td class="num">${f(v)}</td><td class="num">${f(med)}</td>
      <td class="num">${z == null ? "–" : (raro ? "<b>" : "") + Math.abs(z).toLocaleString("es-AR") + (raro ? "</b>" : "")}</td></tr>`;
  }

  async function mostrar(did, n) {
    const d = await shard(did);
    const m = d.mesas.find(x => +x[0] === +n);
    ficha.hidden = false;
    if (!m) { ficha.innerHTML = `<p class="meta">No hay una mesa ${n} en ${d.distrito}.</p>`; return; }
    const [mesa, sec, circ, el, gt, gp, gu, gl, bt, bp, bu, bl, zp, zl, zs] = m;
    const c = d.circuitos[`${sec}|${circ}`] || [];
    const lb = bp ? bl / bp : null, lg = gp ? gl / gp : null;
    const zmax = Math.max(...[zp, zl, zs].filter(z => z != null).map(Math.abs), 0);
    ficha.innerHTML = `<p class="volanta">Tu mesa</p>
      <h3>Mesa ${mesa} · ${d.secciones[sec]}, ${d.distrito}</h3>
      <p class="meta">Circuito ${circ} · ${nro(el)} electores · ${c[3] ? `${c[3]} mesas comparables en el circuito` : "circuito demasiado chico para comparar"}</p>
      <p>En la general votaron ${nro(gt)} personas (${pct(el ? gt / el : null)}): UxP ${pct(gp ? gu / gp : null)}, LLA ${pct(lg)}.
         En el balotaje votaron ${nro(bt)}: UxP ${pct(bp ? bu / bp : null)}, LLA ${pct(lb)}.</p>
      <table><thead><tr><th></th><th class="num">Esta mesa</th><th class="num">Su circuito</th><th class="num">Veces lo habitual</th></tr></thead><tbody>
        ${linea("Participación en la general", el ? gt / el : null, c[0], zp)}
        ${linea("LLA en el balotaje", lb, c[1], zl)}
        ${linea("Cambio de LLA, general → balotaje", lb != null && lg != null ? lb - lg : null, c[2], zs, pts)}
      </tbody></table>
      <p>${zmax >= 5 ? `<b class="rojo">Se aparta de las mesas de su circuito ${zmax.toLocaleString("es-AR")} veces más de lo habitual.</b> Raro no es trucho: un error de carga del telegrama alcanza.`
                     : "Votó parecido a las mesas de su circuito. Nada raro."}</p>
      <p class="meta"><a href="#mesa=${did}-${mesa}">Link a esta mesa</a></p>`;
    ficha.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  form.addEventListener("submit", e => {
    e.preventDefault();
    if (num.value) location.hash = `mesa=${sel.value}-${+num.value}`;
  });
  function desdeHash() {
    const h = location.hash.match(/^#mesa=(\d+)-(\d+)$/);
    if (!h) return;
    sel.value = h[1]; num.value = h[2];
    mostrar(h[1], h[2]);
  }
  addEventListener("hashchange", desdeHash);
})();
