// Una vuelta completa del bolillero antes de devolver las bolillas.
(() => {
  const boton = document.getElementById("sortear");
  const salida = document.getElementById("sorpresa");
  const fichas = document.importNode(document.getElementById("bolillero").content, true);
  const notas = [...fichas.querySelectorAll("a")];
  let pendientes = notas.filter(n => n.href !== salida.querySelector("a").href);
  boton.hidden = false;
  boton.addEventListener("click", () => {
    if (!pendientes.length) pendientes = notas.slice();
    const anterior = salida.querySelector("a").href;
    let i = Math.floor(Math.random() * pendientes.length);
    if (pendientes[i].href === anterior) i = (i + 1) % pendientes.length;
    const [nota] = pendientes.splice(i, 1);
    salida.replaceChildren(nota.cloneNode(true));
  });
})();
