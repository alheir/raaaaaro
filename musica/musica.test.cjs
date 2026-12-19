// node --test musica/musica.test.cjs — reproductor real, reloj y audio simulados.
const test = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync, existsSync } = require("node:fs");
const { join } = require("node:path");
const { runInNewContext } = require("node:vm");
const sitio = join(__dirname, "../site");
const codigo = readFileSync(join(sitio, "js/musica.js"), "utf8");

function pagina(sesion = null, modo = "todas") {
  const audios = [], reloj = new Map(), ventana = new EventTarget();
  const elemento = () => Object.assign(new EventTarget(), {
    lastChild: {}, classList: { add() {}, remove() {} }, after() {},
    setAttribute(k, v) { this[k] = String(v); },
  });
  const boton = elemento(), menu = elemento(), document = new EventTarget();
  document.getElementById = () => boton;
  document.createElement = () => menu;
  document.querySelector = () => null;
  class Audio extends EventTarget {
    constructor(src) { super(); this.src = src; this.paused = true; audios.push(this); }
    async play() {
      if (this.bloqueado) throw new Error("Reproducción bloqueada");
      this.paused = false;
      this.dispatchEvent(new Event("play"));
    }
    pause() { this.paused = true; this.dispatchEvent(new Event("pause")); }
  }
  runInNewContext(codigo, {
    document, Audio, CustomEvent, matchMedia: () => ({ matches: false }),
    addEventListener: ventana.addEventListener.bind(ventana),
    localStorage: { getItem: () => modo, setItem() {} },
    sessionStorage: { getItem: () => sesion, setItem: (_, s) => { sesion = s; } },
    setTimeout(fn, ms) { reloj.set(fn, ms); return fn; },
    clearTimeout(fn) { reloj.delete(fn); },
  });
  return {
    audios, boton, menu, sesion: () => JSON.parse(sesion),
    click: () => boton.dispatchEvent(new Event("click")),
    elegir(id) { menu.value = id; menu.dispatchEvent(new Event("change")); },
    async arrancar() {
      for (const [fn, ms] of [...reloj]) if (ms === 550) { reloj.delete(fn); fn(); }
      await new Promise(resolve => setImmediate(resolve));
    },
  };
}

test("sin autoplay, todas en orden con aguja y vuelta al tango", async () => {
  const p = pagina();
  assert.equal(p.audios.length, 0);
  p.click();
  for (const id of ["tango", "milonga", "vals", "chamame", "zamba", "chacarera", "cierre", "fuga", "tango"]) {
    const [tema, aguja] = p.audios.slice(-2);
    assert.equal(tema.src, `/musica/${id}.mp3?v=58`);
    assert.ok(p.menu.innerHTML.includes(`value="${id}"`));
    assert.ok(existsSync(join(sitio, tema.src.split("?")[0])));
    assert.equal(aguja.src, "/musica/aguja.mp3?v=58");
    assert.equal(tema.loop, false);
    await p.arrancar();
    assert.equal(tema.paused, false);
    tema.paused = true;
    tema.dispatchEvent(new Event("ended"));
  }
});

test("la chacarera se puede repetir y el cierre recorre los seis ritmos", () => {
  const p = pagina();
  assert.match(p.menu.innerHTML, /Chacarera del escrutinio/);
  p.elegir("chacarera");
  assert.equal(p.boton.lastChild.textContent, " Chacarera");
  assert.ok(p.audios[0].loop && p.audios[0].paused);
  const cierre = codigo.slice(codigo.indexOf("cierre: {"), codigo.indexOf("fuga: {"));
  for (const ritmo of ["tango", "milonga", "vals", "chamame", "zamba", "chacarera", "grande"]) {
    assert.ok(cierre.includes(`"${ritmo}"`), ritmo);
  }
});

test("después del cierre entra la fuga y se puede repetir", () => {
  const p = pagina();
  assert.match(p.menu.innerHTML, /Fuga de redacción/);
  p.elegir("fuga");
  assert.equal(p.boton.lastChild.textContent, " Fuga");
  assert.ok(p.audios[0].loop && p.audios[0].paused);
});

test("pausa durante la aguja cancela ambos sonidos", async () => {
  const p = pagina();
  p.click();
  p.click();
  await p.arrancar();
  assert.ok(p.audios.every(a => a.paused));
  assert.equal(p.sesion().sonando, false);
});

test("elección en pausa, repetición y posición tras navegar sin arrancar sola", async () => {
  const p = pagina();
  p.elegir("zamba");
  const [tema] = p.audios;
  assert.ok(tema.loop && tema.paused);
  p.click();
  await p.arrancar();
  tema.currentTime = 14;
  p.click();
  const q = pagina(JSON.stringify(p.sesion()), "zamba");
  assert.ok(q.audios.every(a => a.paused));
  q.click();
  assert.equal(q.audios[0].currentTime, 14);
  assert.equal(q.audios.length, 1);
});

test("un play rechazado deja el botón apagado y permite reintentar", async () => {
  const p = pagina();
  p.click();
  const [tema] = p.audios;
  tema.bloqueado = true;
  await p.arrancar();
  assert.equal(p.boton["aria-pressed"], "false");
  assert.equal(p.sesion().sonando, false);
  tema.bloqueado = false;
  p.click();
  await p.arrancar();
  assert.equal(tema.paused, false);
});

test("el error de un tema anterior no corta el nuevo; su propia pausa sí", async () => {
  const p = pagina();
  p.click();
  const [anterior] = p.audios;
  p.elegir("vals");
  await p.arrancar();
  anterior.dispatchEvent(new Event("error"));
  assert.equal(p.boton["aria-pressed"], "true");
  p.audios.at(-2).pause();
  assert.equal(p.boton["aria-pressed"], "false");
  assert.equal(p.sesion().sonando, false);
  await p.audios.at(-2).play();
  assert.equal(p.boton["aria-pressed"], "true");
  assert.equal(p.sesion().sonando, true);
});

test("sesión activa sin otra aguja; si falla la carga puede volver a pedir el MP3", async () => {
  const p = pagina(JSON.stringify({ id: "zamba", sonando: true, t: 23 }));
  assert.equal(p.audios.length, 1);
  const [tema] = p.audios;
  assert.equal(tema.currentTime, 23);
  assert.equal(tema.paused, false);
  tema.error = new Error("Error de carga");
  tema.dispatchEvent(new Event("error"));
  assert.equal(p.sesion().sonando, false);
  p.click();
  await p.arrancar();
  assert.equal(p.audios.length, 2);
  assert.equal(p.audios[1].src, tema.src);
  assert.equal(p.audios[1].paused, false);
});

test("sesión dañada no inicia la música ni impide elegir un tema", () => {
  const p = pagina("{");
  assert.equal(p.audios.length, 0);
  p.elegir("zamba");
  assert.equal(p.boton.lastChild.textContent, " Zamba");
  assert.equal(p.sesion().sonando, false);
});
