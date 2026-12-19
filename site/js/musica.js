// Música de fondo (musica/tango.py y musica/otros.py). Apagada hasta que se toca la pastilla.
// Al cambiar de sección sigue desde donde iba: el estado queda en sessionStorage y la página
// nueva retoma. Si el navegador no deja arrancar solo, la pastilla late para un click.
// Un desplegable al lado elige el tema, o todos en orden; la elección se recuerda.
(() => {
  const boton = document.getElementById("musica");
  if (!boton) return;
  const TEMAS = {
    tango: { nombre: "Tango", titulo: "Tango de redacción", guinos: [29.5, 85.6], pulsos: [[0, 1.034]] },  // la "a" salta: en el tango, la pifia y el sello; en los demás, la entrada de la parte B y el golpe final
    milonga: { nombre: "Milonga", titulo: "Milonga del padrón", guinos: [31.3, 72.0], pulsos: [[0, 0.870]] },
    vals: { nombre: "Vals", titulo: "Vals de la imprenta", guinos: [36.8, 68.5], pulsos: [[0, 1.023]] },
    chamame: { nombre: "Chamamé", titulo: "Chamamé de la crecida", guinos: [31.0, 79.1], pulsos: [[0, 0.776]] },
    cierre: { nombre: "Cierre", titulo: "Cierre de edición", guinos: [83.1, 106.2],
      pulsos: [[0, 1.034], [22.56, 0.870], [36.25, 1.023], [52.88, 0.776], [77.92, 1.304], [98.78, 1.429], [101.64, 1.667], [104.98, 0]] },  // entra el tango grandioso; el chan-chán
  };
  const ORDEN = Object.keys(TEMAS);
  let modo = localStorage.getItem("musica-modo") || "todas";
  if (modo !== "todas" && !TEMAS[modo]) modo = "todas";
  let audio, id = modo === "todas" ? "tango" : modo, ultimo = 0;

  // pulsos: [segundo, período] del tiempo fuerte, de musica/otros.py (el cierre cambia de tempo por sección)
  const quieto = matchMedia("(prefers-reduced-motion: reduce)");
  const guino = () => {
    const a = document.querySelector(".cabezal .rara");
    if (!a) return;
    a.classList.remove("late"); a.classList.add("suena"); setTimeout(() => a.classList.remove("suena"), 600);
  };
  const late = () => {  // el latido: un saltito por tiempo fuerte, más chico que el guiño
    const a = document.querySelector(".cabezal .rara");
    if (!a || quieto.matches || a.classList.contains("suena")) return;
    a.classList.remove("late"); void a.offsetWidth; a.classList.add("late");
  };
  const rotular = () => {
    boton.lastChild.textContent = " " + TEMAS[id].nombre;
    boton.setAttribute("aria-label", `${TEMAS[id].titulo} (${sonando() ? "sonando" : "apagado"})`);
  };
  const marcar = sonando => {
    boton.setAttribute("aria-pressed", sonando);
    if (sonando) boton.classList.remove("seguir");
    rotular();
  };
  // la aguja cae solo cuando un tema empieza desde el principio, no en cada vuelta del loop,
  // y la música entra medio segundo después, cuando la púa ya está en el surco
  let espera = null;
  const callar = () => { clearTimeout(espera); espera = null; audio?.pause(); };
  const sonar = () => {
    if (audio.currentTime >= 0.3) return audio.play();
    const a = new Audio("/musica/aguja.mp3"); a.volume = 0.6; a.play().catch(() => {});
    return new Promise((ok, mal) => { espera = setTimeout(() => { espera = null; audio.play().then(ok, mal); }, 550); });
  };
  const sonando = () => !!audio && (!audio.paused || !!espera);
  const guardar = () => audio && sessionStorage.setItem("musica", JSON.stringify({ id, t: audio.currentTime, sonando: sonando() }));

  function crear(cual, desde = 0) {
    callar();
    id = cual; ultimo = desde;
    audio = new Audio(`/musica/${id}.mp3`);
    audio.loop = modo !== "todas"; audio.volume = 0.6; audio.currentTime = desde;
    audio.addEventListener("timeupdate", () => {
      const t = audio.currentTime;
      if (TEMAS[id].guinos.some(g => ultimo < g && t >= g)) guino();
      ultimo = t;
    });
    const este = audio;
    let previo = null;
    const latido = () => {
      if (este !== audio || este.paused) return;
      const t = este.currentTime, ps = TEMAS[id].pulsos;
      const k = ps.findLastIndex(p => p[0] <= t), [ini, per] = ps[Math.max(k, 0)];
      const clave = per ? `${k}:${Math.floor((t - ini) / per)}` : "";
      if (clave && clave !== previo) late();
      previo = clave;
      setTimeout(latido, 40);
    };
    audio.addEventListener("play", latido);
    audio.addEventListener("ended", () => {  // con "todas", pasa a la siguiente
      crear(ORDEN[(ORDEN.indexOf(id) + 1) % ORDEN.length]);
      sonar().then(() => marcar(true));
    });
    rotular();
  }
  addEventListener("pagehide", guardar);

  boton.addEventListener("click", () => {
    if (!audio) crear(id);
    const prender = !sonando();
    prender ? sonar() : callar();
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
    const sonaba = sonando();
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
