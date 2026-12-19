// Dominios .ar: /data/dominios.json
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const nro = x => Math.round(x).toLocaleString("es-AR");
  const dia = (f, o = { day: "numeric", month: "long" }) => new Date(f + "T12:00").toLocaleDateString("es-AR", o);
  const lista = arr => arr.length > 1 ? arr.slice(0, -1).join(", ") + " y " + arr.at(-1) : arr.join("");
  const racha = p => `<p><strong class="cifra-chica">«${esc(p.palabra)}»</strong> en ${nro(p.semana)} dominios nuevos de la semana; lo habitual eran ${nro(p.habitual)}.
    ${p.junto.length ? `Junto con ${lista(p.junto.slice(0, 8).map(w => "«" + esc(w) + "»"))}${p.junto.length > 8 ? " y otras" : ""}.` : ""}
    <br><span class="meta">Por ejemplo: ${p.ejemplos.map(esc).join(" · ")}</span></p>`;

  // barras simples en SVG, en el estilo de los otros gráficos
  const barras = (vals, etiquetas, alto = 120) => {
    const W = 640, max = Math.max(...vals), w = W / vals.length;
    const b = vals.map((v, i) => `<rect x="${(i * w).toFixed(1)}" y="${(alto - v / max * alto).toFixed(1)}" width="${Math.max(w - 1, 1).toFixed(1)}" height="${(v / max * alto).toFixed(1)}" fill="currentColor"><title>${etiquetas[i]}: ${nro(v)}</title></rect>`).join("");
    return `<svg viewBox="0 0 ${W} ${alto + 18}" role="img" style="width:100%;height:auto;color:var(--tinta)">${b}
      <text x="0" y="${alto + 14}" font-size="11" font-family="var(--mono)" fill="var(--gris)">${esc(etiquetas[0])}</text>
      <text x="${W}" y="${alto + 14}" font-size="11" font-family="var(--mono)" fill="var(--gris)" text-anchor="end">${esc(etiquetas.at(-1))}</text></svg>`;
  };

  // buscador por palabra: la lista (unos 700 KB comprimida) se baja recién al primer uso
  let base;
  const plano = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9ñ]/g, "");
  document.getElementById("dom-busca").addEventListener("submit", async e => {
    e.preventDefault();
    const q = plano(document.getElementById("dom-q").value), caja = document.getElementById("dom-res");
    if (q.length < 3) return;
    caja.hidden = false; caja.innerHTML = "<p class='meta'>Buscando…</p>";
    base ??= await fetch("/data/dominios_lista.json").then(r => r.json());
    const hits = base.d.filter(([dom]) => plano(dom.split(".")[0]).includes(q));
    const sem = Math.ceil(base.fechas.length / 7), porSem = Array(sem).fill(0);
    for (const [, i] of hits) porSem[Math.min(Math.floor((base.fechas.length - 1 - i) / 7), sem - 1)]++;
    porSem.reverse();
    const recientes = hits.slice(-10).reverse();
    caja.innerHTML = `<p class="volanta">«${esc(document.getElementById("dom-q").value.trim())}»</p>
      <p><strong class="cifra-chica">${nro(hits.length)}</strong> dominios nuevos la contienen, entre el ${dia(base.fechas[0])} y el ${dia(base.fechas.at(-1))}.</p>
      ${hits.length ? barras(porSem, porSem.map((_, k) => k ? (k === sem - 1 ? "esta semana" : `semana ${k + 1}`) : `hace ${sem - 1} semanas`), 60) +
        `<p class="meta">Los más recientes: ${recientes.map(([d, i]) => `${esc(d)} (${dia(base.fechas[i], { day: "numeric", month: "short" })})`).join(" · ")}</p>` : ""}`;
  });

  fetch("/data/dominios.json").then(r => r.json()).then(d => {
    const u = d.ultimo, s0 = d.semanas[0];
    const top = s0?.palabras[0];
    document.getElementById("dom-bajada").textContent =
      `El ${dia(u.fecha, { weekday: "long", day: "numeric", month: "long" })} se registraron ${nro(u.altas)} dominios .ar nuevos` +
      (u.habitual ? `; lo habitual para ese día de la semana es ${nro(u.habitual)}.` : ".") +
      (top ? ` La palabra que más creció en la última semana fue «${top.palabra}».` : "");
    document.getElementById("dom-titulo-semana").textContent = `La racha de la semana (del ${dia(s0.desde)} al ${dia(s0.hasta)})`;
    document.getElementById("dom-semana").innerHTML = s0.palabras.length ? s0.palabras.map(racha).join("") : "<p>Esta semana ninguna palabra se salió de su ritmo.</p>";

    document.getElementById("dom-anteriores").innerHTML = d.semanas.slice(1).map(w =>
      `<li><span class="meta">Del ${dia(w.desde)} al ${dia(w.hasta)}</span><br>${w.palabras.length
        ? w.palabras.slice(0, 3).map(p => `«<strong>${esc(p.palabra)}</strong>» <span class="meta">(${nro(p.dominios)} dominios${p.junto.length ? ", con " + lista(p.junto.slice(0, 3).map(esc)) : ""})</span>`).join("<br>")
        : `<span class="meta">sin rachas</span>`}</li>`).join("");

    const altas = d.serie.map(s => s[1]);
    document.getElementById("dom-dias").innerHTML = barras(altas, d.serie.map(s => dia(s[0], { day: "numeric", month: "short" })));
    const sorted = [...altas].sort((a, b) => a - b), med = sorted[Math.floor(sorted.length / 2)];
    document.getElementById("dom-dias-nota").textContent = `Últimos ${d.serie.length} días. La mediana es de ${nro(med)} altas por día; los fines de semana caen a menos de la mitad.`;

    const h = d.horas, tot = h.reduce((a, b) => a + b, 0), mad = h.slice(0, 6).reduce((a, b) => a + b, 0);
    const pico = h.indexOf(Math.max(...h));
    document.getElementById("dom-horas").innerHTML = barras(h, h.map((_, i) => `${i} h`), 90);
    document.getElementById("dom-horas-nota").textContent = `Altas de las últimas cuatro semanas según la hora de registro. El pico es a las ${pico} h; entre la medianoche y las 6 se registra el ${Math.round(mad / tot * 100)}%.`;
  });
})();
