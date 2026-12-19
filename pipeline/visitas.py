"""Resumen de visitas de raaaaaro a partir del log de Caddy (IPs ya enmascaradas a /16).

  ssh <host> "sudo python3 - [días]" < pipeline/visitas.py

Cuenta solo páginas (HTML con respuesta 200), sin bots. "Visitantes" es aproximado: red /16 + navegador.
"""
import collections
import glob
import gzip
import json
import sys
import time
from urllib.parse import urlsplit

DIAS = int(sys.argv[1]) if len(sys.argv) > 1 else 7
desde = time.time() - DIAS * 86400
BOTS = ("bot", "crawl", "spider", "slurp", "preview", "fetch", "monitor", "curl", "python", "wget", "headless", "http")

paginas, origen, por_dia, visit, bots = (collections.Counter() for _ in range(5))
for ruta in sorted(glob.glob("/var/log/caddy/raaaaaro*.log*")):
    abrir = gzip.open if ruta.endswith(".gz") else open
    with abrir(ruta, "rt", encoding="utf-8", errors="replace") as f:
        for linea in f:
            try:
                d = json.loads(linea)
            except ValueError:
                continue
            r = d.get("request", {})
            uri = r.get("uri", "").split("?")[0]
            es_pagina = uri.endswith("/") or uri.endswith(".html")
            if d.get("ts", 0) < desde or d.get("status") != 200 or r.get("method") != "GET" or not es_pagina:
                continue
            h = r.get("headers", {})
            ua = (h.get("User-Agent") or [""])[0]
            if not ua or any(b in ua.lower() for b in BOTS):
                bots[uri] += 1
                continue
            paginas[uri] += 1
            por_dia[time.strftime("%Y-%m-%d", time.localtime(d["ts"] - 3 * 3600))] += 1
            visit[(r.get("client_ip"), ua)] += 1
            ref = urlsplit((h.get("Referer") or [""])[0]).netloc
            if ref and "raaaaaro" not in ref:
                origen[ref.removeprefix("www.")] += 1

print(f"Últimos {DIAS} días: {sum(paginas.values())} páginas vistas, ~{len(visit)} visitantes, {sum(bots.values())} de bots\n")
print("Por día (hora argentina):")
for dia, n in sorted(por_dia.items()):
    print(f"  {dia}  {n:5}  {'█' * min(60, n // max(1, max(por_dia.values()) // 60))}")
print("\nPáginas:")
for uri, n in paginas.most_common(20):
    print(f"  {n:5}  {uri}")
print("\nDe dónde vienen (sin contar navegación interna):")
for ref, n in origen.most_common(15) or [("(ninguno todavía)", 0)]:
    print(f"  {n:5}  {ref}")
