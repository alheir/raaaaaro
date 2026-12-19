# Ediciones y descubrimiento Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Mantener la 10 en tapa, preparar la 11 fuera del sitio publicado y darle nueva circulación al archivo.

**Architecture:** Sitio estático. Cada nota conserva su URL. Los datos en vivo no se copian al archivo. Generar la 11 en un directorio aparte y ensayar el cambio sin modificar la 10.

**Tech Stack:** HTML, CSS, JS nativo, Python, Edge.

## Global Constraints
- Sin clave de Transporte, sin rastreadores, sin publicar ni cambiar la tapa por fecha.
- `git commit -S` en inglés, Conventional Commits, sin coautor.

### 1. Edición 11
- [ ] En `pipeline/test_edicion.py` comprobar `assert (destino / "archivo/10/index.html").read_bytes() == original`, y la presencia de fuentes en cada nota. Primero debe faltar el generador.
- [ ] `pipeline/edicion.py` arma una copia temporal con la tapa, archivo, notas e ilustraciones de `ediciones/11/`. Validar las declaraciones contra textos oficiales y limitar los recuentos a las normas relevadas.
- [ ] Ejecutar `python pipeline/test_edicion.py` y servir la copia para revisar los enlaces y exclusión en la 10. `feat(edition): stage the national capitals issue`.

### 2. Pasá el dato y recortes verticales
- [ ] Extender `pipeline/test_sitio.py`: `assert 'Pasá el dato' in contenido` y comprobar enlaces e imágenes descargables. Ejecutar `python pipeline/test_sitio.py` antes y después.
- [ ] `site/recortes/*/index.html` y `site/js/recorte.js`: texto propio por nota, WhatsApp y X sin scripts, copiar con alternativa, compartir nativo si existe. Probar cancelación y permisos denegados. PNG de 1080 × 1920 por nota con fuente, fecha e ilustración.
- [ ] `feat(stories): share and download illustrated clippings`.

### 3. Descubrir
- [ ] Verificar `assert 'Cerca tuyo' in portada and 'Sorprendeme' in portada` con `python pipeline/test_sitio.py`.
- [ ] `site/index.html`, `site/js/cerca.js`, `site/js/sorpresa.js`: elegir localidad sin GPS, distinguir homónimos, cruzar fuentes con distancia y fecha, sortear hallazgos enlazables sin repeticiones inmediatas. Incluir archivo y partes independientes.
- [ ] Con Edge probar Bella Vista, fallos de red y sorteo repetido. `feat(discovery): surface nearby records and surprises from the archive`.

### 4. Arte y música
- [ ] En Edge comprobar `assert page.locator("audio[autoplay]").count() == 0` y probar pausa, cambio de tema y reanudación con los controles reales de `site/js/musica.js`.
- [ ] Ampliar el repertorio original y ajustar reproducción. Conservar día y noche, grabados, movimiento reducido y música optativa.
- [ ] `node --check site/js/musica.js` y prueba de navegación en 320, 375, 768 y 1280 px. `feat(music): expand the newsroom repertoire`.
