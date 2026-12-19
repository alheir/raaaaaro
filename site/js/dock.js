// Botonera flotante: arriba, abajo, día/noche y tango. Aparece cuando el cabezal ya no se ve.
(() => {
  const cab = document.querySelector(".cabezal"), musica = document.getElementById("musica");
  if (!cab) return;
  const dock = document.createElement("nav");
  dock.className = "dock";
  dock.setAttribute("aria-label", "Atajos");
  dock.innerHTML = `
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
