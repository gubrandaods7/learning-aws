"""Tema 21. Coletar uma API que limita e falha: servidor local de verdade, com 429 e 503 no caminho."""
import http.server, json, threading, time, logging
pedidos, inicio = [], time.time()
class S(http.server.BaseHTTPRequestHandler):
    visto = {}
    def log_message(s, *a): pass
    def do_GET(s):
        p = int(s.path.split("pagina=")[1]) if "pagina=" in s.path else 1; n = S.visto[p] = S.visto.get(p, 0) + 1
        cod = 429 if (p, n) == (2, 1) else 503 if (p, n) == (3, 1) else 200; pedidos.append((p, cod))
        s.send_response(cod); s.send_header("Content-Type", "application/json")
        if cod == 429: s.send_header("Retry-After", "1")
        b = json.dumps({"itens": list(range(p * 100, p * 100 + 3)), "proxima": f"/v1/vendas?pagina={p + 1}" if p < 4 else None} if cod == 200 else {}).encode()
        s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=srv.serve_forever, daemon=True).start(); BASE = f"http://127.0.0.1:{srv.server_port}"
#@ coleta
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
def coleta(base, rota):
    s = requests.Session(); s.trust_env = False
    teimoso = HTTPAdapter(max_retries=Retry(
        total=5, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504]))  # respeita o Retry-After
    for p in ("https://", "http://"): s.mount(p, teimoso)
    while rota:                                                  # segue o link até não haver próxima
        r = s.get(base + rota, timeout=(3, 20)); r.raise_for_status()
        corpo = r.json(); yield from corpo["itens"]; rota = corpo["proxima"]
#@
itens = list(coleta(BASE, "/v1/vendas"))
print("@@ coleta"); print("chamadas:", "  ".join(f"p{p}:{c}" for p, c in pedidos)); print("itens:   ", len(itens), "sem repetir:", len(set(itens)) == len(itens)); print(f"tempo:    {time.time() - inicio:.0f} s")
