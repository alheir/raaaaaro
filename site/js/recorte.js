(() => {
  const boton = document.getElementById("copiar");
  const estado = document.querySelector(".compartir [role=status]");
  const enlace = document.querySelector('link[rel="canonical"]').href;
  boton.hidden = false;
  boton.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(enlace);
      estado.textContent = "Enlace copiado.";
    } catch {
      estado.textContent = `Copiá esta dirección: ${enlace}`;
    }
  });
})();
