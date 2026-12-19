// Música de fondo (musica/*.py). Apagada hasta que se toca la pastilla.
// Al cambiar de sección sigue desde donde iba: el estado queda en sessionStorage y la página
// nueva retoma. Si el navegador no deja arrancar solo, la pastilla late para un click.
// Un desplegable al lado elige el tema, o todos en orden; la elección se recuerda.
(() => {
  const boton = document.getElementById("musica");
  if (!boton) return;
  const TEMAS = {
    tango: { nombre: "Tango", titulo: "Tango de redacción", guinos: [29.5, 85.6], pulsos: [[0, 2.069, "tango"]] },  // la "a" salta: en el tango, la pifia y el sello; en los demás, la entrada de la parte B y el golpe final
    milonga: { nombre: "Milonga", titulo: "Milonga del padrón", guinos: [31.3, 72.0], pulsos: [[0, 0.870, "milonga"]] },
    vals: { nombre: "Vals", titulo: "Vals de la imprenta", guinos: [36.8, 68.5], pulsos: [[0, 1.023, "vals"]] },
    chamame: { nombre: "Chamamé", titulo: "Chamamé de la crecida", guinos: [31.0, 79.1], pulsos: [[0, 1.552, "chamame"]] },
    zamba: { nombre: "Zamba", titulo: "Zamba de los parajes", guinos: [56, 82], pulsos: [[0, 2, "zamba"], [82, 0]] },
    chacarera: { nombre: "Chacarera", titulo: "Chacarera del escrutinio", guinos: [18.2, 37.5], pulsos: [[0, 1.071, "chacarera"]] },
    cierre: { nombre: "Cierre", titulo: "Cierre de edición", guinos: [107.5, 130.6],
      pulsos: [[0, 2.069, "tango"], [22.56, 0.870, "milonga"], [36.25, 1.023, "vals"], [52.88, 1.552, "chamame"],
        [77.94, 2, "zamba"], [93.32, 1.071, "chacarera"], [102.30, 2.609, "grande"], [123.17, 2.857, "grande"],
        [126.03, 3.333, "grande"], [129.36, 0]] },
    fuga: { nombre: "Fuga", titulo: "Fuga de redacción", guinos: [28.4, 63.8],  // entrada en fa mayor; acorde final
      pulsos: [[0, 3.158, "fuga"], [60.0, 3.529, "fuga"], [61.76, 4, "fuga"], [63.77, 0]] },
  };
  const ORDEN = Object.keys(TEMAS);
  let modo, previo;
  try {
    modo = localStorage.getItem("musica-modo");
    previo = JSON.parse(sessionStorage.getItem("musica"));
  } catch { /* Sin almacenamiento también se puede escuchar. */ }
  if (!ORDEN.includes(modo)) modo = "todas";
  if (!ORDEN.includes(previo?.id) || (modo !== "todas" && previo.id !== modo)) previo = null;
  let audio, id = previo?.id || (modo === "todas" ? "tango" : modo);
  let ultimo = Number.isFinite(previo?.t) && previo.t > 0 ? previo.t : 0;

  // pulsos: [segundo, duración del compás, estilo] (el cierre cambia de tempo por sección).
  // Cada estilo late como su género: golpes = [fracción del compás, fuerte]; fuerte/suave = [alto em, giro °, escala, duración s];
  // los que se hamacan alternan el lado del giro.
  const ESTILOS = {
    tango: { golpes: [[0, 1], [.25, 0], [.5, 1], [.75, 0]], fuerte: [.07, -5, 1.04, .2], suave: [.025, -1.5, 1, .14] },  // marcato en cuatro
    milonga: { golpes: [[0, 1], [.375, 0], [.75, 0]], fuerte: [.06, -3, 1.03, .16], suave: [.04, -2, 1, .13] },  // 3-3-2
    vals: { golpes: [[0, 1]], fuerte: [.03, 7, 1, .95], hamaca: true },  // balanceo, un compás para cada lado
    chamame: { golpes: [[0, 1], [1 / 3, 0], [.5, 1], [5 / 6, 0]], fuerte: [.06, 5, 1.02, .22], suave: [.02, 2, 1, .14], hamaca: true },  // galope
    zamba: { golpes: [[0, 1], [1 / 3, 0], [2 / 3, 1]], fuerte: [.045, 6, 1.02, .59], suave: [.015, 2, 1, .25], hamaca: true },  // parche, aro, parche
    chacarera: { golpes: [[0, 1], [1 / 3, 0], [.5, 1], [5 / 6, 0]], fuerte: [.055, 4, 1.03, .18], suave: [.02, 2, 1, .12], hamaca: true },
    fuga: { golpes: [[0, 1], [.5, 0]], fuerte: [.04, -2, 1.02, .4], suave: [.015, -1, 1, .28] },
    grande: { golpes: [[0, 1], [.5, 0]], fuerte: [.12, -4, 1.12, 1.1], suave: [.05, -2, 1.05, .7] },  // respira
  };
  const quieto = matchMedia("(prefers-reduced-motion: reduce)");
  const guino = () => {
    const a = document.querySelector(".cabezal .rara");
    if (!a || quieto.matches) return;
    a.classList.remove("late"); a.classList.add("suena"); setTimeout(() => a.classList.remove("suena"), 600);
  };
  const late = ([h, giro, escala, dur], lado) => {  // el latido, más chico que el guiño
    const a = document.querySelector(".cabezal .rara");
    if (!a || quieto.matches || a.classList.contains("suena")) return;
    a.classList.remove("late"); void a.offsetWidth;
    a.style.setProperty("--h", `${h}em`); a.style.setProperty("--g", `${giro * lado}deg`); a.style.setProperty("--s", escala);
    a.style.animationDuration = `${dur}s`;
    a.classList.add("late");
  };
  let espera = null, aguja, intento = 0;
  const sonando = () => !!audio && (!audio.paused || espera !== null);
  const guardar = () => {
    if (!audio) return;
    try {
      sessionStorage.setItem("musica", JSON.stringify({ id, t: audio.currentTime, sonando: sonando() }));
    } catch { /* Sesión no disponible. */ }
  };
  const actualizar = () => {
    const activo = sonando();
    boton.setAttribute("aria-pressed", activo);
    boton.lastChild.textContent = " " + TEMAS[id].nombre;
    boton.setAttribute("aria-label", `${TEMAS[id].titulo} (${activo ? "sonando" : "apagado"})`);
    document.dispatchEvent(new CustomEvent("musica", { detail: { id, sonando: activo } }));  // orejas.js cambia el grabado
    guardar();
  };
  const callar = () => {
    intento++;  // ignorar rechazos tardíos de play() tras pausar o cambiar
    clearTimeout(espera); espera = null;
    aguja?.pause(); aguja = null;
    if (audio && !audio.paused) audio.pause();
  };
  const fallo = () => {
    callar();
    boton.classList.add("seguir");
    boton.title = "Tocá para reintentar la música";
    actualizar();
  };
  const limpiarAviso = () => {
    boton.classList.remove("seguir");
    boton.title = "Música de fondo";
  };
  const sonar = (retomar = false) => {
    limpiarAviso();
    const turno = ++intento;
    const arrancar = () => {
      espera = null;
      audio.play().catch(() => { if (turno === intento) fallo(); });
    };
    // La aguja cae al empezar, no al retomar una sección ni en cada vuelta del loop.
    if (retomar || audio.currentTime >= .3) arrancar();
    else {
      aguja = new Audio("/musica/aguja.mp3?v=59");
      aguja.volume = .6; aguja.play().catch(() => {});
      espera = setTimeout(arrancar, 550);
    }
    actualizar();
  };

  function crear(cual, desde = 0) {
    callar();
    limpiarAviso();
    id = cual; ultimo = desde;
    audio = new Audio(`/musica/${id}.mp3?v=59`);
    audio.loop = modo !== "todas"; audio.volume = 0.6; audio.currentTime = desde;
    const este = audio;
    audio.addEventListener("error", () => { if (este === audio) fallo(); });
    // Los controles multimedia del sistema también pueden pausar o reanudar.
    const sincronizar = () => {
      if (este !== audio || este.ended || espera !== null) return;
      if (este.paused) aguja?.pause();
      else limpiarAviso();
      actualizar();
    };
    audio.addEventListener("pause", sincronizar);
    audio.addEventListener("timeupdate", () => {
      if (este !== audio) return;
      const t = audio.currentTime;
      if (TEMAS[id].guinos.some(g => ultimo < g && t >= g)) guino();
      ultimo = t;
    });
    let pulsoPrevio = null, reloj;
    const latido = () => {
      if (este !== audio || este.paused) return;
      const t = este.currentTime, ps = TEMAS[id].pulsos;
      const k = ps.findLastIndex(p => p[0] <= t), [ini, per, estilo] = ps[Math.max(k, 0)];
      if (per) {
        const e = ESTILOS[estilo], x = (t - ini) / per, n = Math.floor(x), fase = x - n;
        const j = e.golpes.findLastIndex(g => g[0] <= fase), clave = `${k}:${n}:${j}`;
        if (clave !== pulsoPrevio) {
          const fuerte = e.golpes[j][1], mitad = e.golpes[j][0] >= .5 ? 1 : 0;
          // Vals y zamba: un compás para cada lado; chamamé: medio compás.
          const lado = estilo === "chamame" ? mitad : n % 2;
          late(fuerte ? e.fuerte : e.suave, e.hamaca && !lado ? -1 : 1);
        }
        pulsoPrevio = clave;
      }
      reloj = setTimeout(latido, 40);
    };
    audio.addEventListener("play", () => { sincronizar(); clearTimeout(reloj); latido(); });
    audio.addEventListener("ended", () => {  // con "todas", pasa a la siguiente
      if (este !== audio || modo !== "todas") return;
      crear(ORDEN[(ORDEN.indexOf(id) + 1) % ORDEN.length]);
      sonar();
    });
  }
  addEventListener("pagehide", guardar);

  boton.addEventListener("click", () => {
    if (!audio || audio.error) crear(id, ultimo);
    if (sonando()) { callar(); actualizar(); }
    else sonar();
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
    try { localStorage.setItem("musica-modo", modo); } catch { /* Solo en esta página. */ }
    const sonaba = sonando();
    if (modo !== "todas" && modo !== id) {
      crear(modo);
      if (sonaba) return sonar();
    } else if (audio) audio.loop = modo !== "todas";
    actualizar();
  });

  if (previo?.sonando === true) {
    crear(id, ultimo);
    sonar(true);
  } else actualizar();
})();
