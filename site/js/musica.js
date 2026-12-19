// Tango de redacción (musica/tango.py). Apagado hasta que se toca la pastilla.
(() => {
  const boton = document.getElementById("musica");
  if (!boton) return;
  let audio;
  // momentos en que la "a" del cabezal acusa recibo: la pifia del bandoneón y el sello final
  const GUINOS = [29.5, 85.6];
  let ultimo = 0;
  const guino = () => {
    const a = document.querySelector(".cabezal .rara");
    if (!a) return;
    a.classList.add("suena"); setTimeout(() => a.classList.remove("suena"), 600);
  };
  boton.addEventListener("click", () => {
    if (!audio) {
      audio = new Audio("/musica/tango.mp3");
      audio.loop = true; audio.volume = 0.6;
      audio.addEventListener("timeupdate", () => {
        const t = audio.currentTime;
        if (GUINOS.some(g => ultimo < g && t >= g)) guino();
        ultimo = t;
      });
    }
    const prender = audio.paused;
    prender ? audio.play() : audio.pause();
    boton.setAttribute("aria-pressed", prender);
    boton.setAttribute("aria-label", `Tango de redacción (${prender ? "sonando" : "apagado"})`);
  });
})();
