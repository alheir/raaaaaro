// node --test pipeline/test_cerca.cjs · con lugares.json y rios.json locales, sin red.
const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const lugares = require("../site/data/lugares.json");
const rios = require("../site/data/rios.json");

// Sólo la superficie del DOM que necesita la sección. El índice es el real de buscador.js.
class Nodo extends EventTarget {
  hijos = [];
  append(...hijos) { this.hijos.push(...hijos); }
  replaceChildren(...hijos) { this.hijos = hijos; }
  set textContent(s) { this.replaceChildren(s); }
  get textContent() { return this.hijos.map(h => h.textContent ?? h).join(" "); }
  get enlaces() { return this.hijos.flatMap(h => h.href ? [h.href] : h.enlaces ?? []); }
  focus() {}
  scrollIntoView() {}
}

const vacio = { "/data/surtidores.json": { estaciones: [] }, "/data/rios_historia.json": { estaciones: {} } };

function tapa(datos = () => rios, hash = "", otros = {}) {
  const salida = new Nodo(), input = new Nodo(), pedidos = [];
  input.form = new Nodo();
  const document = Object.assign(new EventTarget(), {
    getElementById: id => ({ "cerca-q": input, "cerca-resultado": salida })[id],
    querySelector: () => null,
    createElement: () => new Nodo()
  });
  const ventana = new EventTarget(), location = { hash };
  const ctx = vm.createContext({
    document, location, URLSearchParams, CustomEvent, AbortSignal,
    addEventListener: ventana.addEventListener.bind(ventana),
    fetch: async url => {
      pedidos.push(url);
      return { ok: true, json: () => {
        if (url === "/data/lugares.json") return lugares;
        if (url === "/data/rios.json") return datos();
        const d = otros[url] ?? vacio[url];
        if (d instanceof Error) throw d;
        return d;
      } };
    }
  });
  for (const archivo of ["historia.js", "cerca.js", "buscador.js"]) {
    vm.runInContext(fs.readFileSync(path.join(__dirname, "../site/js", archivo), "utf8"), ctx);
  }
  const listo = () => new Promise(resolve => setImmediate(resolve));
  async function ir(destino) {
    location.hash = destino;
    ventana.dispatchEvent(new Event("hashchange"));
    await listo();
  }
  async function buscar(q) {
    input.value = q;
    const anterior = location.hash;
    input.form.dispatchEvent(new Event("submit"));
    if (anterior === location.hash) await listo();
    else await ir(location.hash);
  }
  return { salida, pedidos, ir, buscar, listo };
}

test("a demanda, homónimos y selección de un registro de la BAHRA", async () => {
  const { salida, pedidos, ir, buscar } = tapa();
  await ir("#otra-seccion");
  assert.deepEqual(pedidos, []);
  await buscar("bella vista");
  assert.deepEqual(pedidos, ["/data/lugares.json"]);
  assert.equal(salida.enlaces.length, 32);
  assert.match(salida.textContent, /Balcarce/);
  const corrientes = salida.enlaces.find(url => url.endsWith("&registro=4109"));
  assert.ok(corrientes?.startsWith("#cerca="));
  await ir(corrientes);
  assert.deepEqual(pedidos.slice(0, 3), ["/data/lugares.json", "/data/rios.json", "/data/surtidores.json"]);
  assert.match(salida.textContent, /15 provincias/);
  assert.ok(salida.enlaces.includes("/geografia/#lugar=BELLA%20VISTA&registro=4109"));
  assert.ok(salida.enlaces.includes("/fuego-y-agua/#-28.508,-59.044"));
  // El parte cambia. Calcular la referencia por ley de cosenos, no con el código de la tapa.
  const rad = Math.PI / 180, [, , , , lat, lon] = lugares.lugares[4108];
  const cercanas = rios.estaciones.map(e => ({
    e, km: 6371 * Math.acos(Math.sin(rad * lat) * Math.sin(rad * e.lat) +
      Math.cos(rad * lat) * Math.cos(rad * e.lat) * Math.cos(rad * (lon - e.lon)))
  })).filter(x => x.km <= 50).sort((a, b) => a.km - b.km).slice(0, 3);
  assert.equal(salida.textContent.match(/Altura media:/g)?.length ?? 0, cercanas.length);
  for (const { e, km } of cercanas) {
    assert.ok(salida.textContent.includes(e.nombre));
    if (km < 1) assert.ok(salida.textContent.includes(`${Math.round(km * 1000)} m`));
    assert.ok(salida.textContent.includes(e.fecha.split("-").reverse().join("/")));
  }
  await ir("#cerca=Tigre&registro=4109");
  assert.ok(!salida.enlaces.some(url => url.startsWith("/fuego-y-agua/")));
});

test("enlace directo, variantes del nombre y falla parcial del INA", async () => {
  let falla = true;
  const { salida, listo, ir, pedidos } = tapa(() => {
    if (falla) throw Error("sin conexión");
    return rios;
  }, "#cerca=Las%20Palmitas&registro=11621");
  await listo();
  assert.match(salida.textContent, /CENSADA EN CATAMARCA/);
  assert.match(salida.textContent, /278 m/);
  assert.match(salida.textContent, /No se pudieron cargar las mediciones del INA/);
  assert.ok(salida.enlaces.some(url => url.startsWith("/geografia/")));
  assert.ok(salida.enlaces.some(url => url.startsWith("/fuego-y-agua/")));
  falla = false;
  await ir("#cerca=Las%20Palmitas&registro=2608");
  assert.equal(pedidos.filter(p => p === "/data/rios.json").length, 2);
  assert.doesNotMatch(salida.textContent, /No se pudieron/);
});

test("descarta fechas inválidas, mediciones incompletas y estaciones a más de 50 km", async () => {
  const e = { ...rios.estaciones[0], lat: -34.32784, lon: -58.60875, nombre: "Descartar" };
  const { salida, buscar } = tapa(() => ({ estaciones: [
    { ...e, lat: e.lat + 0.45 }, { ...e, fecha: "2026-02-30" }, { ...e, altura: null }
  ] }));
  await buscar("Tigre");
  assert.doesNotMatch(salida.textContent, /Descartar/);
  assert.match(salida.textContent, /50 km/);
  assert.match(salida.textContent, /No hay/);
});

test("una respuesta demorada no reemplaza una búsqueda nueva", async () => {
  let responder;
  const { salida, buscar } = tapa(() => new Promise(resolve => { responder = resolve; }));
  await buscar("Tigre");
  await buscar("localidadinexistente");
  responder(rios);
  await new Promise(resolve => setImmediate(resolve));
  assert.match(salida.textContent, /Sin coincidencias/);
  assert.doesNotMatch(salida.textContent, /Altura media/);
});

const TIGRE = [-34.32784, -58.60875];
const hace = dias => new Date(Date.now() - dias * 864e5).toISOString().slice(0, 10);
const surtidor = (bandera, dLat, precio, fecha = hace(10)) => [bandera, "Calle 1", "Tigre", TIGRE[0] + dLat, TIGRE[1], precio, fecha];

test("nafta: la más cercana, la de menor precio y el radio", async () => {
  const { salida, buscar } = tapa(undefined, "", { "/data/surtidores.json": { estaciones: [
    surtidor("Cara", 0.01, 2300), surtidor("Barata", 0.1, 2100), surtidor("Lejos", 0.6, 1900), surtidor("Vieja", 0.02, 1800, hace(120))
  ] } });
  await buscar("Tigre");
  assert.match(salida.textContent, /2\.300 {2}· la más cercana/);
  assert.match(salida.textContent, /2\.100 {2}· la de menor precio/);
  assert.ok(salida.textContent.includes(hace(10).split("-").reverse().join("/")));
  assert.doesNotMatch(salida.textContent, /Lejos|Vieja/);
});

test("nafta: sin datos o con error no afecta a los ríos", async () => {
  const e = { ...rios.estaciones[0], lat: TIGRE[0], lon: TIGRE[1], nombre: "Vecina" };
  for (const [datos, mensaje] of [[{ estaciones: [] }, /Ninguna estación de servicio/], [Error("caída"), /No se pudieron cargar los precios/]]) {
    const { salida, buscar } = tapa(() => ({ estaciones: [e] }), "", { "/data/surtidores.json": datos });
    await buscar("Tigre");
    assert.match(salida.textContent, mensaje);
    assert.match(salida.textContent, /Vecina/);
  }
});

test("ríos: compara con el mismo mes solo si hay historia", async () => {
  const q = [0, 1, 2, 3, 4, 5, 6, 7, 8], estaciones = { 7: { 12: { anios: 30, desde: 1990, hasta: 2025, q } } };
  const e = { ...rios.estaciones[0], id: 7, lat: TIGRE[0], lon: TIGRE[1], fecha: "2026-12-20" };
  for (const [altura, fecha, frase] of [[1.5, "2026-12-20", /Más baja que en 9 de cada 10 días de diciembre entre 1990 y 2025/],
    [7.5, "2026-12-20", /Más alta que en 19 de cada 20/], [4, "2026-12-20", /franja central/], [9, "2026-12-20", /Por encima de todos/]]) {
    const { salida, buscar } = tapa(() => ({ estaciones: [{ ...e, altura, fecha }] }), "", { "/data/rios_historia.json": { estaciones } });
    await buscar("Tigre");
    assert.match(salida.textContent, frase);
  }
  const { salida, buscar } = tapa(() => ({ estaciones: [{ ...e, altura: 1, fecha: "2026-11-20" }] }), "", { "/data/rios_historia.json": { estaciones } });
  await buscar("Tigre");
  assert.doesNotMatch(salida.textContent, /años con datos/);
});
