// Música de fondo (musica/tango.py y musica/otros.py). Apagada hasta que se toca la pastilla.
// Al cambiar de sección sigue desde donde iba: el estado queda en sessionStorage y la página
// nueva retoma. Si el navegador no deja arrancar solo, la pastilla late para un click.
// Un desplegable al lado elige el tema, o todos en orden; la elección se recuerda.
(() => {
  const boton = document.getElementById("musica");
  if (!boton) return;
  const TEMAS = {
    tango: { nombre: "Tango", titulo: "Tango de redacción", guinos: [29.5, 85.6] },  // la pifia y el sello: la "a" salta
    milonga: { nombre: "Milonga", titulo: "Milonga del padrón", guinos: [] },
    vals: { nombre: "Vals", titulo: "Vals de la imprenta", guinos: [] },
    chamame: { nombre: "Chamamé", titulo: "Chamamé de la crecida", guinos: [] },
    cierre: { nombre: "Cierre", titulo: "Cierre de edición", guinos: [83.1, 106.2] },  // entra el tango grandioso; el chan-chán
  };
  const ORDEN = Object.keys(TEMAS);
  let modo = localStorage.getItem("musica-modo") || "todas";
  if (modo !== "todas" && !TEMAS[modo]) modo = "todas";
  let audio, id = modo === "todas" ? "tango" : modo, ultimo = 0;

  const guino = () => {
    const a = document.querySelector(".cabezal .rara");
    if (!a) return;
    a.classList.add("suena"); setTimeout(() => a.classList.remove("suena"), 600);
  };
  const rotular = () => {
    boton.lastChild.textContent = " " + TEMAS[id].nombre;
    const sonando = audio && !audio.paused;
    boton.setAttribute("aria-label", `${TEMAS[id].titulo} (${sonando ? "sonando" : "apagado"})`);
  };
  const marcar = sonando => {
    boton.setAttribute("aria-pressed", sonando);
    if (sonando) boton.classList.remove("seguir");
    rotular();
  };
  // la aguja cae solo cuando un tema empieza desde el principio, no en cada vuelta del loop
  const sonar = () => {
    if (audio.currentTime < 0.3) { const a = new Audio("/musica/aguja.mp3"); a.volume = 0.6; a.play().catch(() => {}); }
    return audio.play();
  };
  const guardar = () => audio && sessionStorage.setItem("musica", JSON.stringify({ id, t: audio.currentTime, sonando: !audio.paused }));

  function crear(cual, desde = 0) {
    audio?.pause();
    id = cual; ultimo = desde;
    audio = new Audio(`/musica/${id}.mp3`);
    audio.loop = modo !== "todas"; audio.volume = 0.6; audio.currentTime = desde;
    audio.addEventListener("timeupdate", () => {
      const t = audio.currentTime;
      if (TEMAS[id].guinos.some(g => ultimo < g && t >= g)) guino();
      ultimo = t;
    });
    audio.addEventListener("ended", () => {  // con "todas", pasa a la siguiente
      crear(ORDEN[(ORDEN.indexOf(id) + 1) % ORDEN.length]);
      sonar().then(() => marcar(true));
    });
    rotular();
  }
  addEventListener("pagehide", guardar);

  boton.addEventListener("click", () => {
    if (!audio) crear(id);
    const prender = audio.paused;
    prender ? sonar() : audio.pause();
    marcar(prender);
    guardar();
  });

  // desplegable: todas en orden, o una sola en repetición
  const elegir = document.createElement("select");
  elegir.className = "elegir-musica";
  elegir.setAttribute("aria-label", "Elegir la música");
  elegir.innerHTML = `<option value="todas">Todas</option>` + ORDEN.map(k => `<option value="${k}">${TEMAS[k].titulo}</option>`).join("");
  elegir.value = modo;
  boton.after(elegir);
  elegir.addEventListener("change", () => {
    modo = elegir.value;
    localStorage.setItem("musica-modo", modo);
    const sonaba = audio && !audio.paused;
    if (modo !== "todas" && modo !== id) crear(modo);
    else if (audio) audio.loop = modo !== "todas";
    if (sonaba) sonar().then(() => marcar(true));
    rotular(); guardar();
  });

  const previo = JSON.parse(sessionStorage.getItem("musica") || "null");
  if (previo && TEMAS[previo.id]) id = previo.id;
  rotular();
  if (previo?.sonando && TEMAS[previo.id]) {
    crear(previo.id, previo.t);
    audio.play().then(() => marcar(true), () => { boton.classList.add("seguir"); boton.title = "Tocá para seguir la música"; });
  }
})();
