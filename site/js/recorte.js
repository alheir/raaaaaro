(() => {
  const bloque = document.querySelector(".compartir");
  const copiar = bloque.querySelector("#copiar");
  const compartir = bloque.querySelector("#compartir");
  const estado = bloque.querySelector("[role=status]");
  const campo = bloque.querySelector("input");
  const url = document.querySelector('link[rel="canonical"]').href;

  function ofrecerEnlace(mensaje) {
    estado.textContent = mensaje;
    campo.value = url;
    campo.hidden = false;
    campo.focus();
    campo.select();
  }

  copiar.hidden = false;
  copiar.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(url);
      campo.hidden = true;
      estado.textContent = "Enlace copiado.";
    } catch {
      ofrecerEnlace("Copiá el enlace seleccionado:");
    }
  });

  const datos = { text: bloque.dataset.texto, url };
  if (typeof navigator.share !== "function" || (navigator.canShare && !navigator.canShare(datos))) return;
  compartir.hidden = false;
  compartir.addEventListener("click", async () => {
    campo.hidden = true;
    estado.textContent = "";
    try {
      await navigator.share(datos);
    } catch (error) {
      if (error.name === "AbortError") return;
      ofrecerEnlace("No se pudo compartir. Copiá el enlace:");
    }
  });
})();
