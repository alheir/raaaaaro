"""Comprueba la prueba de imprenta sin tocar la edición publicada ni generar imágenes."""
from pathlib import Path
from tempfile import TemporaryDirectory

from edicion import SITIO, preparar

original = (SITIO / "index.html").read_bytes()
with TemporaryDirectory() as tmp:
    destino = Path(tmp) / "prueba"
    preparar(destino, datos=False)
    for ruta in ("archivo/10/index.html", "archivo/9/index.html", "recortes/las-palmitas/index.html"):
        assert (destino / ruta).read_bytes() == (SITIO / ruta).read_bytes(), ruta
    portada = (destino / "index.html").read_text(encoding="utf-8")
    archivo = (destino / "archivo/11/index.html").read_text(encoding="utf-8")
    assert "¿Capital de qué?" in portada and 'href="/archivo/10/"' in portada
    assert 'href="/archivo/11/"' in (destino / "archivo/index.html").read_text(encoding="utf-8")
    assert "parte-rios" in portada and "parte-rios" not in archivo
    notas = []
    for nombre in ("madryn", "termas", "doble-capital"):
        ruta = f"recortes/{nombre}/"
        assert ruta in portada and ruta in archivo
        nota = (destino / ruta / "index.html").read_text(encoding="utf-8")
        assert f'rel="canonical" href="https://raaaaaro.aheir.com.ar/{ruta}"' in nota
        assert 'class="fuente"' in nota and "argentina.gob.ar/normativa/nacional/" in nota
        notas.append(nota)
    assert all(f"-{codigo}/texto" in "".join(notas)
               for codigo in (59835, 280277, 249687, 249629, 207261, 241809, 207459, 280279, 263646, 241417))
    for no_permitido in (SITIO, SITIO / "prueba", destino):
        try:
            preparar(no_permitido, datos=False)
        except ValueError:
            continue
        raise AssertionError(no_permitido)
assert (SITIO / "index.html").read_bytes() == original
print("ok: prueba de imprenta aislada, diez leyes y archivo intacto")
