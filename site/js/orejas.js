// Orejas de la tapa: dos grabados a los costados del nombre, que cambian cada día.
(() => {
  const cab = document.querySelector(".cabezal h1");
  if (!cab || !matchMedia("(min-width: 900px)").matches) return;
  const T = 'stroke="currentColor" fill="none" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"';
  const trama = (x1, y1, x2, y2, n, dx, dy) => Array.from({ length: n }, (_, i) =>
    `<path d="M${x1 + i * dx} ${y1 + i * dy}L${x2 + i * dx} ${y2 + i * dy}"/>`).join("");
  const GRABADOS = [
    ["Obelisco, CABA", `<g ${T}>
      <path d="M4 112H96M14 112l-10 6M86 112l10 6"/>
      <path d="M43 100h14v12H43zM45 100l2-76h6l2 76M47 24l3-12 3 12"/>
      <path d="M49 34h2v4h-2z"/>
      <g stroke-width=".5">${trama(51, 30, 52.6, 98, 3, 1.3, 0)}</g>
      <path d="M8 104h8v8M84 106h8v6M20 108h4M76 108h4" stroke-width=".8"/>
      <circle cx="78" cy="30" r="7"/></g>`],
    ["Aconcagua, Mendoza", `<g ${T}>
      <clipPath id="cerro"><path d="M54 29l10 14 6-5 28 62H54z"/></clipPath>
      <path d="M2 100L30 58l8 7 16-36 10 14 6-5 28 62"/>
      <path d="M48 42l6-13 7 10-4-1-3 5-3-3z" fill="currentColor" stroke="none" opacity=".15"/>
      <g clip-path="url(#cerro)" stroke-width=".7">${trama(56, 20, 40, 100, 12, 4.5, 0)}</g>
      <path d="M2 100h96M10 106h20M60 106h30" stroke-width=".8"/>
      <path d="M14 30q4-3 8 0q4-3 8 0M70 18q3-2 6 0q3-2 6 0" stroke-width=".8"/></g>`],
    ["Faro, Ushuaia", `<g ${T}>
      <path d="M38 104l4-54h16l4 54zM40 50h20M44 50v-7h12v7M42 43h16l-8-7z"/>
      <path d="M41 62h18l-.6 8H40.6zM39.8 80h20.4l.6 8H39z" fill="var(--rojo)" stroke="var(--rojo)"/>
      <path d="M20 104q30-14 60 0z"/>
      <path d="M2 110q6-4 12 0t12 0 12 0 12 0 12 0 12 0 12 0 12 0M2 116q6-4 12 0t12 0 12 0 12 0 12 0 12 0 12 0 12 0" stroke-width=".8"/>
      <path d="M60 40l22-8M60 44l24 2M40 40l-22-8M40 44l-24 2" stroke-width=".6" stroke-dasharray="2 3"/></g>`],
    ["Cardón, Salta", `<g ${T}>
      <path d="M44 112V40q0-8 6-8t6 8v72"/>
      <path d="M44 78H34q-5 0-5-5V52q0-5 4-5t4 5v18h7M56 66h9V44q0-5 4-5t4 5v21q0 7-7 7h-10"/>
      ${trama(48, 38, 48, 110, 3, 2.5, 0)}
      <path d="M2 112h96M8 116h18M64 116h28" stroke-width=".8"/>
      <circle cx="80" cy="22" r="9"/>
      <path d="M80 8v-4M92 22h4M89 12l3-3M71 12l-3-3" stroke-width=".8"/></g>`],
    ["Ballena, Chubut", `<g ${T}>
      <path d="M50 92c-2-14-10-28-30-36c10 0 22 4 28 10c-2-10 4-20 10-24c-2 10-2 22 2 30c6-6 18-10 28-8c-18 8-26 18-28 30"/>
      <path d="M48 92h12"/>
      <path d="M2 98q8-5 16 0t16 0 16 0 16 0 16 0 16 0M2 106q8-5 16 0t16 0 16 0 16 0 16 0 16 0M10 114q8-5 16 0t16 0 16 0 16 0" stroke-width=".8"/>
      <path d="M44 86l2 6M66 86l-2 6M40 80l-6-4M70 80l6-4" stroke-width=".6" stroke-dasharray="1 3"/></g>`],
    ["Iguazú, Misiones", `<g ${T}>
      <path d="M2 40q24-8 48 0t48 0M2 66q20-6 40 0t40 0 16-2"/>
      ${trama(8, 42, 8, 64, 23, 4, 0)}
      ${trama(6, 68, 6, 92, 22, 4, 0)}
      <path d="M2 96q10-6 20 0t20 0 20 0 20 0 18 0M10 104q10-5 20 0t20 0 20 0 20 0" stroke-width=".8"/>
      <path d="M6 36l4-14 4 14M10 30v6M80 34l5-16 5 16M85 26v8M60 36q3-10 6 0" stroke-width=".8"/></g>`],
    ["Carpincho, Iberá", `<g stroke="currentColor" fill="none" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round">
  <clipPath id="carp"><path d="M20 94C8 88 8 68 24 61C38 55 58 55 70 60C76 55 87 56 92 62L96 75Q97 82 90 83L80 84Q74 90 68 94C58 98 34 98 20 94Z"/></clipPath>
  <path d="M20 94C8 88 8 68 24 61C38 55 58 55 70 60C76 55 87 56 92 62L96 75Q97 82 90 83L80 84Q74 90 68 94C58 98 34 98 20 94Z"/>
  <path d="M73 59q0-5 4-5t3 4"/>
  <circle cx="82" cy="65" r="1.3" fill="currentColor"/>
  <path d="M93 68q2 1 1 3M86 79q4 1 8-1" stroke-width=".8"/>
  <path d="M68 62q4 8 2 20" stroke-width=".7"/>
  <g clip-path="url(#carp)" stroke-width=".55"><path d="M14 98L30 80"/><path d="M19 98L35 80"/><path d="M24 98L40 80"/><path d="M29 98L45 80"/><path d="M34 98L50 80"/><path d="M39 98L55 80"/><path d="M44 98L60 80"/><path d="M49 98L65 80"/><path d="M54 98L70 80"/><path d="M59 98L75 80"/><path d="M64 98L80 80"/><path d="M69 98L85 80"/><path d="M74 98L90 80"/><path d="M79 98L95 80"/><path d="M84 98L100 80"/><path d="M89 98L105 80"/></g>
  <path d="M24 94v10h5v-9M60 95v9h5v-11M33 96v8M70 92v12" />
  <path d="M2 104h96M8 109h20M60 109h30" stroke-width=".8"/>
  <path d="M10 104l-2-5M14 104l1-6M84 104l2-5M90 104l-1-6M46 104l-1-4" stroke-width=".7"/>
  <path d="M37 55.5q3-5 9-5l2-2.5q3-1 4 1.5l3 .8-3 .8q-1 4-6 5.2q-5 1-9-.8l-4 .6z" fill="var(--rojo)" stroke="var(--rojo)" stroke-width=".6"/>
  <circle cx="50.5" cy="49.6" r=".5" fill="var(--papel, #f2ece0)" stroke="none"/>
</g>`],
  ];
  // cambian solas cada día, como una edición; con un click se ve el siguiente
  let i = Math.floor(Date.now() / 864e5) % GRABADOS.length;
  const oreja = lado => `<figure class="oreja oreja-${lado}" title="Ver otro grabado"><svg viewBox="0 0 100 120"></svg><figcaption></figcaption></figure>`;
  cab.insertAdjacentHTML("beforebegin", oreja("izq"));
  cab.insertAdjacentHTML("afterend", oreja("der"));
  const figs = [...document.querySelectorAll(".oreja")];
  const pintar = () => figs.forEach((f, k) => {
    const [pie, svg] = GRABADOS[(i + 3 * k) % GRABADOS.length];
    f.querySelector("svg").innerHTML = svg;
    f.querySelector("figcaption").textContent = pie;
  });
  pintar();
  figs.forEach(f => f.addEventListener("click", () => {
    figs.forEach(g => g.classList.add("cambia"));
    setTimeout(() => { i = (i + 1) % GRABADOS.length; pintar(); figs.forEach(g => g.classList.remove("cambia")); }, 350);
  }));
})();
