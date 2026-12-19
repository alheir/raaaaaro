// Los partes cambian con los archivos del servidor, independientemente del cierre de tapa.
(() => {
  const fecha = iso => new Date(iso + "T12:00").toLocaleDateString("es-AR", { dateStyle: "short" });
  const numero = n => n.toLocaleString("es-AR");

  async function parte(nombre, redactar) {
    const caja = document.getElementById(`parte-${nombre}`);
    try {
      const r = await fetch(`/data/${nombre}.json`);
      if (!r.ok) return;
      const texto = redactar(await r.json());
      if (texto) caja.textContent = texto;
    } catch {
      // Ante una falla queda disponible la invitación a consultar la sección.
    }
  }

  parte("sube", d => {
    if (!d.semana?.[6] || !Number.isFinite(d.viajes_semana)) return;
    const t = d.totales;
    return `Semana al ${fecha(d.semana[6])}: ${numero(d.viajes_semana)} usos de SUBE${d.preliminar?.length ? " (preliminar)" : ""}.` +
      (t ? ` Con ajuste por provincia: ${t.caidas} bajas y ${t.subas} subas fuera de lo habitual.` : "");
  });

  parte("rios", d => {
    const conUmbral = d.estaciones.filter(e => Number.isFinite(e.alerta) && Number.isFinite(e.altura) &&
      Number.isFinite(e.pct) && Number.isFinite(Date.parse(e.fecha)));
    if (!conUmbral.length) return;
    const fechas = conUmbral.map(e => e.fecha).sort();
    const rango = fechas[0] === fechas.at(-1) ? fecha(fechas[0]) : `${fecha(fechas[0])} al ${fecha(fechas.at(-1))}`;
    const n = conUmbral.filter(e => e.altura >= e.alerta).length;
    return `INA · ${rango}. En ${n} de las ${conUmbral.length} estaciones con datos, la última medición alcanzó o superó el nivel de alerta.`;
  });

  parte("dominios", d => {
    if (!d.ultimo?.fecha) return;
    const p = d.semanas?.[0]?.palabras?.[0];
    return `El ${fecha(d.ultimo.fecha)} se registraron ${numero(d.ultimo.altas)} dominios .ar.` +
      (p ? ` En la última semana relevada, «${p.palabra}» apareció en ${numero(p.semana)} nombres nuevos.` : "");
  });
})();
