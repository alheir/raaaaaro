"""Resumen de visitas de raaaaaro a partir del log de Caddy (IPs ya enmascaradas a /16).

  ssh <host> "sudo python3 - [días]" < pipeline/visitas.py

Cuenta solo páginas (HTML con respuesta 200), sin bots. "Visitantes" es aproximado: red /16 + navegador.
Países: tabla gratuita "IP to Country Lite" de db-ip.com (CC-BY 4.0), que se baja sola una vez por mes a /var/lib/raaaaaro.
Con la IP cortada a /16 el país es casi siempre el correcto, no siempre.
Intentos: pedidos a rutas que el sitio no tiene y que buscan software ajeno (WordPress, .env, .git, PHP…).
En un sitio estático no hay nada que vulnerar: se cuentan para saber, no para bloquear.
"""
import collections
import glob
import bisect
import gzip
import ipaddress
import json
import os
import re
import urllib.request
import sys
import time
from urllib.parse import urlsplit

DIAS = int(sys.argv[1]) if len(sys.argv) > 1 else 7
desde = time.time() - DIAS * 86400
BOTS = ("bot", "crawl", "spider", "slurp", "preview", "fetch", "monitor", "curl", "python", "wget", "headless", "http")

TABLA = time.strftime("/var/lib/raaaaaro/dbip-country-%Y-%m.csv.gz")
if not os.path.exists(TABLA):
    try:
        pedido = urllib.request.Request(time.strftime("https://download.db-ip.com/free/dbip-country-lite-%Y-%m.csv.gz"),
                                        headers={"User-Agent": "Mozilla/5.0 (raaaaaro)"})
        with urllib.request.urlopen(pedido, timeout=120) as r, open(TABLA, "wb") as f:
            f.write(r.read())
    except Exception as e:
        print(f"(sin tabla de países: {e})")
rangos = {4: ([], []), 6: ([], [])}
if os.path.exists(TABLA):
    with gzip.open(TABLA, "rt") as f:
        for linea in f:
            ini, _, pais = linea.strip().split(",")
            a = ipaddress.ip_address(ini)
            rangos[a.version][0].append(int(a)); rangos[a.version][1].append(pais)


def pais(ip):
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return "?"
    inicios, paises = rangos[a.version]
    i = bisect.bisect_right(inicios, int(a)) - 1
    return paises[i] if i >= 0 else "?"


SONDEO = re.compile(r"wp-|wordpress|xmlrpc|\.php|\.env|\.git|\.aws|\.ssh|admin|cgi-bin|phpmyadmin|\.sql|\.bak|config|"
                    r"actuator|\.well-known/security|boaform|shell|eval|\.\./|%2e%2e", re.I)
paginas, origen, por_dia, visit, bots, paises, sondeos, estados = (collections.Counter() for _ in range(8))
sondeadores = set()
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
            if d.get("ts", 0) >= desde:
                estados[d.get("status")] += 1
                if SONDEO.search(r.get("uri", "")) and d.get("status") != 200:
                    sondeos[uri[:60]] += 1; sondeadores.add(r.get("client_ip"))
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
            if (r.get("client_ip"), ua) not in visit:
                paises[pais(r.get("client_ip", ""))] += 1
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
print("\nPaíses (visitantes):")
for p, n in paises.most_common(12) or [("(ninguno todavía)", 0)]:
    print(f"  {n:5}  {p}")
print(f"\nIntentos de buscar software ajeno: {sum(sondeos.values())} pedidos desde ~{len(sondeadores)} redes")
for uri, n in sondeos.most_common(10):
    print(f"  {n:5}  {uri}")
print("\nRespuestas: " + ", ".join(f"{k}: {v}" for k, v in sorted(estados.items(), key=lambda x: str(x[0]))))
