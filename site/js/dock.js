// Índice de secciones y botonera flotante compartidos por la tapa y las notas.
(() => {
  const cab = document.querySelector(".cabezal"), musica = document.getElementById("musica");
  if (!cab) return;
  const indice = document.createElement("nav");
  indice.className = "indice meta";
  indice.setAttribute("aria-label", "Secciones");
  const secciones = [
    ["/geografia/", "Geografía"], ["/arboles/", "Árboles"], ["/transporte/", "Transporte"], ["/fuego-y-agua/", "Fuego y agua"],
    ["/elecciones/", "Elecciones"], ["/dominios/", "Dominios .ar"], ["/clasificados/", "Bancos"], ["/indicadores/", "Indicadores"],
    ["/autos/", "Autos"], ["/nombres/", "Nombres"], ["/regalos/", "Regalos"], ["/cancionero/", "Cancionero"]
  ];
  for (const [ruta, nombre] of secciones) {
    const enlace = document.createElement("a");
    enlace.href = ruta;
    enlace.textContent = nombre;
    if (location.pathname.startsWith(ruta)) enlace.setAttribute("aria-current", "location");
    indice.append(enlace);
  }
  if (!document.querySelector("nav.indice")) cab.after(indice);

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
  const modo = matchMedia("(prefers-color-scheme: dark)");
  const actualizarTema = () => {
    const tema = document.documentElement.dataset.tema;
    for (const boton of [cab.querySelector(".tema"), dock.querySelector('[data-a="tema"]')]) {
      boton.setAttribute("aria-label", "Edición de noche");
      boton.setAttribute("aria-pressed", tema ? tema === "noche" : modo.matches);
    }
  };
  actualizarTema();
  modo.addEventListener("change", actualizarTema);
  new MutationObserver(actualizarTema).observe(document.documentElement, { attributeFilter: ["data-tema"] });
  const tango = dock.querySelector('[data-a="tango"]');
  dock.addEventListener("click", e => {
    const a = e.target.closest("button")?.dataset.a;
    const behavior = matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
    if (a === "arriba") scrollTo({ top: 0, behavior });
    if (a === "abajo") scrollTo({ top: document.documentElement.scrollHeight, behavior });
    if (a === "tema") cambiarTema();
    if (a === "tango") musica.click();
  });
  // el botón del tango de la botonera copia el estado de la pastilla del cabezal
  if (musica) new MutationObserver(() => {
    tango.setAttribute("aria-pressed", musica.getAttribute("aria-pressed"));
    tango.classList.toggle("seguir", musica.classList.contains("seguir"));
  }).observe(musica, { attributes: true });
  dock.inert = true;
  new IntersectionObserver(([e]) => {
    dock.inert = e.isIntersecting;
    dock.classList.toggle("visible", !e.isIntersecting);
  }).observe(cab);
})();

// mensajes de los formularios en castellano (el navegador los muestra en su idioma)
document.addEventListener("invalid", e => {
  const c = e.target, v = c.validity;
  if (v.customError) return;
  c.setCustomValidity(v.valueMissing ? "Completá este campo." : v.tooShort ? `Escribí al menos ${c.minLength} letras.`
    : v.rangeUnderflow || v.badInput ? "Poné un número válido." : "Revisá este dato.");
}, true);
document.addEventListener("input", e => e.target.setCustomValidity?.(""), true);
