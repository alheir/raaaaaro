// Botonera flotante: tapa, arriba, abajo, día/noche y tango. Aparece cuando el cabezal ya no se ve.
(() => {
  const cab = document.querySelector(".cabezal"), musica = document.getElementById("musica");
  if (!cab) return;
  const dock = document.createElement("nav");
  dock.className = "dock";
  dock.setAttribute("aria-label", "Atajos");
  const enTapa = location.pathname === "/" || location.pathname === "/index.html";
  dock.innerHTML = `
    ${enTapa ? "" : '<a href="/" class="a-tapa" aria-label="Volver a la tapa" title="Tapa">a</a>'}
    <button data-a="arriba" aria-label="Ir arriba" title="Arriba">↑</button>
    <button data-a="abajo" aria-label="Ir abajo" title="Abajo">↓</button>
    <button data-a="tema" aria-label="Cambiar entre edición de día y de noche" title="Día / noche">◐</button>
    ${musica ? '<button data-a="tango" aria-label="Tango de redacción" title="Tango"><span class="eq" aria-hidden="true"><i></i><i></i><i></i></span></button>' : ""}`;
  document.body.append(dock);
  const tango = dock.querySelector('[data-a="tango"]');
  dock.addEventListener("click", e => {
    const a = e.target.closest("button")?.dataset.a;
    if (a === "arriba") scrollTo({ top: 0, behavior: "smooth" });
    if (a === "abajo") scrollTo({ top: document.documentElement.scrollHeight, behavior: "smooth" });
    if (a === "tema") cambiarTema();
    if (a === "tango") musica.click();
  });
  // el botón del tango de la botonera copia el estado de la pastilla del cabezal
  if (musica) new MutationObserver(() => {
    tango.setAttribute("aria-pressed", musica.getAttribute("aria-pressed"));
    tango.classList.toggle("seguir", musica.classList.contains("seguir"));
  }).observe(musica, { attributes: true });
  new IntersectionObserver(([e]) => dock.classList.toggle("visible", !e.isIntersecting)).observe(cab);
})();

// mensajes de los formularios en castellano (el navegador los muestra en su idioma)
document.addEventListener("invalid", e => {
  const c = e.target, v = c.validity;
  c.setCustomValidity(v.valueMissing ? "Completá este campo." : v.tooShort ? `Escribí al menos ${c.minLength} letras.`
    : v.rangeUnderflow || v.badInput ? "Poné un número válido." : "Revisá este dato.");
}, true);
document.addEventListener("input", e => e.target.setCustomValidity?.(""), true);

// Movimiento sobrio: las cifras grandes suben desde 0 al entrar en pantalla y las secciones aparecen al scrollear.
// Nada de esto corre con "reducir movimiento"; sin JS todo queda visible.
if (!matchMedia("(prefers-reduced-motion: reduce)").matches && "IntersectionObserver" in window) {
  const NUM = /\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?/;
  const contar = el => {
    const m = el.textContent.match(NUM);
    if (!m || el.dataset.contado) return;
    el.dataset.contado = 1;
    const fin = parseFloat(m[0].replace(/\./g, "").replace(",", ".")), dec = (m[0].split(",")[1] || "").length;
    const [antes, despues] = [el.textContent.slice(0, m.index), el.textContent.slice(m.index + m[0].length)];
    const t0 = performance.now(), dur = 900;
    const paso = () => {
      const k = Math.min((performance.now() - t0) / dur, 1), v = fin * (1 - (1 - k) ** 3);
      el.textContent = antes + v.toLocaleString("es-AR", { minimumFractionDigits: dec, maximumFractionDigits: dec }) + despues;
      if (k < 1) setTimeout(paso, 16);
    };
    paso();
  };
  const vistos = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    vistos.unobserve(e.target);
    if (e.target.matches(".cifra, .cifra-chica")) {
      contar(e.target);
      // las que todavía dicen "—" se cuentan cuando llega el dato
      new MutationObserver((_, mo) => { if (NUM.test(e.target.textContent) && !e.target.dataset.contado) { mo.disconnect(); contar(e.target); } })
        .observe(e.target, { childList: true, characterData: true, subtree: true });
    } else e.target.classList.add("visto");
  }), { threshold: 0.2 });
  const mirar = () => {
    document.querySelectorAll(".cifra, .cifra-chica").forEach(el => { if (!el.dataset.mirada) { el.dataset.mirada = 1; vistos.observe(el); } });
    document.querySelectorAll(".nota > section, .secciones > .seccion").forEach(el => {
      if (el.dataset.mirada || el.getBoundingClientRect().top < innerHeight) return;  // lo que ya está a la vista no se toca
      el.dataset.mirada = 1; el.classList.add("revelar"); vistos.observe(el);
    });
  };
  mirar();
  new MutationObserver(mirar).observe(document.body, { childList: true, subtree: true });
}
