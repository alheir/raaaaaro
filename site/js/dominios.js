// Dominios .ar: /data/dominios.json
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const nro = x => Math.round(x).toLocaleString("es-AR");
  const dia = (f, o = { day: "numeric", month: "long" }) => new Date(f + "T12:00").toLocaleDateString("es-AR", o);
  const fecha = f => dia(f, { day: "numeric", month: "short", year: "numeric" });
  const valida = f => /^\d{4}-\d{2}-\d{2}$/.test(f) && Number.isFinite(Date.parse(f)) && new Date(f).toISOString().startsWith(f);
  const el = id => document.getElementById(id);
  async function datos(url) {
    const r = await fetch(url, { signal: AbortSignal.timeout?.(20000) });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }
  const lista = arr => arr.length > 1 ? arr.slice(0, -1).join(", ") + " y " + arr.at(-1) : arr.join("");
  const racha = p => `<p><strong class="cifra-chica">«${esc(p.palabra)}»</strong> en ${nro(p.semana)} dominios nuevos de la semana; lo habitual eran ${nro(p.habitual)}.
    ${p.junto.length ? `Junto con ${lista(p.junto.slice(0, 8).map(w => "«" + esc(w) + "»"))}${p.junto.length > 8 ? " y otras" : ""}.` : ""}
    <br><span class="meta">Por ejemplo: ${p.ejemplos.map(esc).join(" · ")}</span></p>`;

  // barras en SVG con escala vertical (líneas guía) y marcas horizontales en los índices pedidos
  const paso = m => { const e = 10 ** Math.floor(Math.log10(m / 3)), f = m / 3 / e; return e * (f > 5 ? 10 : f > 2 ? 5 : f > 1 ? 2 : 1); };
  const barras = (vals, etiquetas, alto = 120, marcas = [0, vals.length - 1]) => {
    const W = 640, M = 44, max = Math.max(...vals, 1), st = Math.max(1, paso(max)), tope = Math.ceil(max / st) * st, w = (W - M) / vals.length;
    const y = v => (alto - v / tope * alto).toFixed(1), txt = 'font-size="11" font-family="var(--mono)" fill="var(--gris)"';
    const guias = Array.from({ length: Math.round(tope / st) + 1 }, (_, k) => k * st).map(v =>
      `<line x1="${M}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="var(--filete)" stroke-width="1"/><text x="${M - 6}" y="${+y(v) + 4}" ${txt} text-anchor="end">${nro(v)}</text>`).join("");
    const b = vals.map((v, i) => `<rect x="${(M + i * w).toFixed(1)}" y="${y(v)}" width="${Math.max(w - 1, 1).toFixed(1)}" height="${(v / tope * alto).toFixed(1)}" fill="currentColor"><title>${esc(etiquetas[i])}: ${nro(v)}</title></rect>`).join("");
    const xs = marcas.map(i => `<line x1="${(M + (i + .5) * w).toFixed(1)}" x2="${(M + (i + .5) * w).toFixed(1)}" y1="${alto}" y2="${alto + 4}" stroke="var(--gris)"/>
      <text x="${(M + (i + .5) * w).toFixed(1)}" y="${alto + 16}" ${txt} text-anchor="${i === 0 ? "start" : i === vals.length - 1 ? "end" : "middle"}">${esc(etiquetas[i])}</text>`).join("");
    return `<svg viewBox="0 -6 ${W} ${alto + 26}" role="img" style="width:100%;height:auto;color:var(--tinta)">${guias}${b}${xs}</svg>`;
  };

  // buscador por palabra: la lista (unos 700 KB comprimida) se baja recién al primer uso
  const campo = el("dom-q"), caja = el("dom-res"), enlace = el("dom-enlace");
  let base, consulta = 0;
  const plano = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9ñ]/g, "");
  const diasEntre = (a, b) => (Date.parse(b) - Date.parse(a)) / 86400000;

  async function cargarLista() {
    const { fechas, d } = await datos("/data/dominios_lista.json");
    if (!Array.isArray(fechas) || !fechas.every((f, i) => valida(f) && (!i || f > fechas[i - 1])) ||
        !Array.isArray(d) || !d.every(r => Array.isArray(r) && typeof r[0] === "string" && Number.isInteger(r[1]) && fechas[r[1]])) {
      throw new Error("Lista inválida");
    }
    return { fechas, d };
  }

  function limpiar() {
    consulta++;
    el("dom-compartir").hidden = el("dom-vigencia").hidden = true;
    el("dom-copia").textContent = "";
    caja.hidden = true;
  }

  async function buscar(palabra, periodo) {
    limpiar();
    const actual = consulta, q = plano(palabra);
    caja.hidden = false;
    if (q.length < 3 || palabra.length > campo.maxLength) {
      caja.textContent = "Escribí al menos tres letras o números y hasta 80 caracteres.";
      return;
    }
    if (periodo && (!valida(periodo.desde) || !valida(periodo.hasta) || periodo.desde > periodo.hasta)) {
      caja.textContent = "El enlace no indica un período válido. Podés hacer una nueva búsqueda.";
      return;
    }
    caja.textContent = "Cebando un mate mientras busca…";
    let lista;
    try {
      base ??= cargarLista();
      lista = await base;
    } catch {
      base = null;
      if (actual === consulta) caja.textContent = "No se pudo cargar la lista de dominios. Volvé a intentar más tarde.";
      return;
    }
    if (actual !== consulta) return;
    const { fechas, d } = lista;
    if (!fechas.length || !d.length) {
      caja.textContent = "La lista no tiene datos para buscar. Volvé a intentar más tarde.";
      return;
    }
    const { desde, hasta } = periodo || { desde: fechas[0], hasta: fechas.at(-1) };
    const inicio = fechas.indexOf(desde), fin = fechas.indexOf(hasta);
    if (inicio < 0 || fin < 0) {
      caja.textContent = `No está disponible el período completo del ${fecha(desde)} al ${fecha(hasta)} para «${palabra}». ` +
        `La lista abarca del ${fecha(fechas[0])} al ${fecha(fechas.at(-1))}. Para cambiar de período, hacé una nueva búsqueda.`;
      return;
    }
    const hits = d.filter(([dom, i]) => i >= inicio && i <= fin && plano(dom.split(".")[0]).includes(q));
    // Semanas contadas hacia atrás desde el cierre compartido, no desde la última descarga.
    const dias = diasEntre(desde, hasta) + 1, sem = Math.ceil(dias / 7), porSem = Array(sem).fill(0);
    for (const [, i] of hits) porSem[Math.floor(diasEntre(fechas[i], hasta) / 7)]++;
    porSem.reverse();
    const etiquetas = porSem.map((_, i) => dia(new Date(Date.parse(hasta) - (sem - i - 1) * 7 * 86400000).toISOString().slice(0, 10), { day: "numeric", month: "short" }));
    const recientes = hits.slice(-10).reverse();
    caja.innerHTML = `<p class="volanta">«${esc(palabra)}»</p>
      <p>Del ${fecha(desde)} al ${fecha(hasta)}: <strong class="cifra-chica">${nro(hits.length)}</strong> ${hits.length === 1 ? "dominio nuevo" : "dominios nuevos"} con esa expresión.</p>
      ${dias > fin - inicio + 1 ? '<p class="meta">Recuento parcial: faltan días en la lista de ese período.</p>' : ""}
      ${hits.length ? `<p class="meta">Altas por semana, según fecha de cierre. La primera semana puede ser parcial.</p>` +
        barras(porSem, etiquetas, 60, sem === 1 ? [0] : [0, sem - 1]) +
        `<p class="meta">Los más recientes del período: ${recientes.map(([dom, i]) => `${esc(dom)} (${fecha(fechas[i])})`).join(" · ")}</p>` : ""}`;
    const hash = "#" + new URLSearchParams({ q: palabra, desde, hasta });
    enlace.href = location.origin + location.pathname + hash;
    if (!periodo) history.replaceState(null, "", hash);
    el("dom-compartir").hidden = el("dom-vigencia").hidden = false;
  }

  el("dom-busca").addEventListener("submit", e => {
    e.preventDefault();
    buscar(campo.value.trim());
  });
  el("dom-copiar").addEventListener("click", async () => {
    const actual = consulta;
    try {
      await navigator.clipboard.writeText(enlace.href);
      if (actual === consulta) el("dom-copia").textContent = "Enlace copiado.";
    } catch {
      if (actual === consulta) el("dom-copia").textContent = "Copiá la dirección del enlace con clic derecho o manteniéndolo presionado.";
    }
  });

  function desdeHash() {
    const p = new URLSearchParams(location.hash.slice(1));
    if (!p.has("q")) { limpiar(); return; }
    campo.value = p.get("q").trim();
    buscar(campo.value, { desde: p.get("desde"), hasta: p.get("hasta") });
  }
  window.addEventListener("hashchange", desdeHash);
  desdeHash();

  datos("/data/dominios.json").then(d => {
    const semanas = Array.isArray(d.semanas) ? d.semanas : [];
    const u = d.ultimo, s0 = semanas[0];
    const top = s0?.palabras[0];
    el("dom-bajada").textContent = valida(u?.fecha) && Number.isFinite(u.altas)
      ? `El ${dia(u.fecha, { weekday: "long", day: "numeric", month: "long", year: "numeric" })} se registraron ${nro(u.altas)} dominios .ar nuevos` +
        (Number.isFinite(u.habitual) ? `; lo habitual para ese día de la semana es ${nro(u.habitual)}.` : ".") +
        (top ? ` La palabra que más creció en la última semana fue «${top.palabra}».` : "")
      : "No hay datos del último día. El buscador usa una lista independiente.";
    if (s0) {
      el("dom-titulo-semana").textContent = `La racha de la semana (del ${dia(s0.desde)} al ${dia(s0.hasta)})`;
      el("dom-semana").innerHTML = s0.palabras.length ? s0.palabras.map(racha).join("") : "<p>Esta semana no hubo aumentos inusuales en la frecuencia de las palabras.</p>";
    } else {
      el("dom-semana").textContent = "Sin datos suficientes para comparar semanas.";
    }

    el("dom-anteriores").innerHTML = semanas.slice(1).map(w =>
      `<li><span class="meta">Del ${dia(w.desde)} al ${dia(w.hasta)}</span><br>${w.palabras.length
        ? w.palabras.slice(0, 3).map(p => `«<strong>${esc(p.palabra)}</strong>» <span class="meta">(${nro(p.dominios)} dominios${p.junto.length ? ", con " + lista(p.junto.slice(0, 3).map(esc)) : ""})</span>`).join("<br>")
        : `<span class="meta">sin rachas</span>`}</li>`).join("") || "<li>Sin semanas anteriores disponibles.</li>";

    if (d.serie?.length && d.serie.every(s => valida(s[0]) && Number.isFinite(s[1]))) {
      const altas = d.serie.map(s => s[1]);
      el("dom-dias").innerHTML = barras(altas, d.serie.map(s => dia(s[0], { day: "numeric", month: "short" })), 120,
        d.serie.map((s, i) => s[0].endsWith("-01") ? i : -1).filter(i => i >= 0));
      const sorted = [...altas].sort((a, b) => a - b), med = sorted[Math.floor(sorted.length / 2)];
      el("dom-dias-nota").textContent = `Últimos ${d.serie.length} días disponibles. La mediana es de ${nro(med)} altas por día.`;
    } else {
      el("dom-dias-nota").textContent = "Sin datos diarios disponibles.";
    }

    const h = d.horas;
    if (!Array.isArray(h) || h.length !== 24 || !h.every(Number.isFinite) || !h.some(v => v > 0)) {
      el("dom-horas-nota").textContent = "No hay altas con horario disponible para comparar.";
      return;
    }
    const tot = h.reduce((a, b) => a + b, 0), mad = h.slice(0, 6).reduce((a, b) => a + b, 0);
    const pico = h.indexOf(Math.max(...h));
    el("dom-horas").innerHTML = barras(h, h.map((_, i) => `${i} h`), 90, [0, 3, 6, 9, 12, 15, 18, 21]);
    el("dom-horas-nota").textContent = `Altas de las últimas cuatro semanas según la hora de registro. El pico es a las ${pico} h; entre la medianoche y las 6 se registra el ${Math.round(mad / tot * 100)}%.`;
  }).catch(() => {
    el("dom-bajada").textContent = "No se pudo cargar el resumen de NIC Argentina. Podés probar el buscador, que usa una lista independiente.";
    el("dom-semana").textContent = el("dom-dias-nota").textContent = el("dom-horas-nota").textContent = "Resumen no disponible.";
    el("dom-anteriores").innerHTML = "<li>Resumen no disponible.</li>";
  });
})();
