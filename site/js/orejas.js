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
  <clipPath id="carp"><path d="M16 90C9 76 13 62 28 58C42 54 60 54 72 56L84 54C90 54 94 57 95 62L97 75C97 80 94 82 90 82L80 83C76 88 72 92 66 94C52 98 30 98 16 90Z"/></clipPath>
  <path d="M16 90C9 76 13 62 28 58C42 54 60 54 72 56L84 54C90 54 94 57 95 62L97 75C97 80 94 82 90 82L80 83C76 88 72 92 66 94C52 98 30 98 16 90Z"/>
  <path d="M76 55q0-4 4-4t3 3"/>
  <circle cx="86" cy="61" r="1.3" fill="currentColor"/>
  <path d="M95 64q-2 1-1 3M89 79h6" stroke-width=".8"/>
  <g clip-path="url(#carp)" stroke-width=".55"><path d="M10 98L26 80"/><path d="M15 98L31 80"/><path d="M20 98L36 80"/><path d="M25 98L41 80"/><path d="M30 98L46 80"/><path d="M35 98L51 80"/><path d="M40 98L56 80"/><path d="M45 98L61 80"/><path d="M50 98L66 80"/><path d="M55 98L71 80"/><path d="M60 98L76 80"/><path d="M65 98L81 80"/><path d="M70 98L86 80"/><path d="M75 98L91 80"/><path d="M80 98L96 80"/><path d="M85 98L101 80"/><path d="M90 98L106 80"/></g>
  <path d="M24 92l-2 12h8l1-9M64 94l-1 10h8l1-14"/>
  <path d="M2 104h96M8 109h20M60 109h30" stroke-width=".8"/>
  <path d="M10 104l-2-5M14 104l1-6M84 104l2-5M90 104l-1-6M44 104l-1-4" stroke-width=".7"/>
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
