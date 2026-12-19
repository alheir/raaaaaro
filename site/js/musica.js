// Tango de redacción (musica/tango.py). Apagado hasta que se toca la pastilla.
// Al cambiar de sección sigue desde donde iba: el estado queda en sessionStorage y la página
// nueva retoma. Si el navegador no deja arrancar solo, la pastilla late para un click.
(() => {
  const boton = document.getElementById("musica");
  if (!boton) return;
  const GUINOS = [29.5, 85.6]; // la pifia del bandoneón y el sello final: la "a" del cabezal salta
  let audio, ultimo = 0;

  const guino = () => {
    const a = document.querySelector(".cabezal .rara");
    if (!a) return;
    a.classList.add("suena"); setTimeout(() => a.classList.remove("suena"), 600);
  };
  const marcar = sonando => {
    boton.setAttribute("aria-pressed", sonando);
    boton.setAttribute("aria-label", `Tango de redacción (${sonando ? "sonando" : "apagado"})`);
    if (sonando) boton.classList.remove("seguir");
  };
  const guardar = () => audio && sessionStorage.setItem("tango", JSON.stringify({ t: audio.currentTime, sonando: !audio.paused }));

  function crear(desde = 0) {
    audio = new Audio("/musica/tango.mp3");
    audio.loop = true; audio.volume = 0.6; audio.currentTime = desde;
    audio.addEventListener("timeupdate", () => {
      const t = audio.currentTime;
      if (GUINOS.some(g => ultimo < g && t >= g)) guino();
      ultimo = t;
    });
    addEventListener("pagehide", guardar);
  }

  boton.addEventListener("click", () => {
    if (!audio) crear();
    const prender = audio.paused;
    prender ? audio.play() : audio.pause();
    marcar(prender);
    guardar();
  });

  const previo = JSON.parse(sessionStorage.getItem("tango") || "null");
  if (previo?.sonando) {
    crear(previo.t);
    audio.play().then(() => marcar(true), () => { boton.classList.add("seguir"); boton.title = "Tocá para seguir el tango"; });
  }
})();
