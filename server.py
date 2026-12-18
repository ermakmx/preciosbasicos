# -*- coding: utf-8 -*-
"""
Proxy + API local para los precios del SNIIM (economía-sniim.gob.mx).

La "API" real del sitio es una página ASPX que responde a GET con un HTML
con table rows. Este servidor:
  1) Extrae metadatos (mercados, productos, orígenes) de la página de consulta.
  2) Consulta la página de resultados y la convierte a JSON limpio.
  3) Sirve el frontend (index.html) en la raíz.

Endpoints:
  GET /api/metadatos
  GET /api/precios?fecha=2026-12-18&destino=100&producto=-1&origen=-1&modo=2
"""
import html
import json
import re
import time
import urllib.parse
import urllib.request
import datetime
import http.server
import os

BASE = "https://www.economia-sniim.gob.mx/nuevo/"
CONSULTA_URL = BASE + "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/ConsultaFrutasYHortalizas.aspx"
RESULT_URL = BASE + "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/ResultadosConsultaFechaFrutasYHortalizas.aspx"
PORT = 8765

_cache = {}


def fetch(url, ttl=120):
    now = time.time()
    if url in _cache and now - _cache[url][0] < ttl:
        return _cache[url][1]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; FrontendLocal/1.0)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    text = None
    for enc in ("utf-8", "latin-1"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = data.decode("latin-1", "replace")
    _cache[url] = (now, text)
    return text


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", " ", s)).strip()


def parse_select(page, name):
    m = re.search(r'<select[^>]*name="%s"[^>]*>(.*?)</select>' % name, page, re.S | re.I)
    if not m:
        return []
    opts = re.findall(r'<option[^>]*value="([^"]*)"[^>]*>(.*?)</option>', m.group(1), re.S | re.I)
    out = []
    for v, t in opts:
        if v == "-1":
            continue
        out.append({"id": v, "nombre": strip_tags(t)})
    return out


def metadata():
    def build():
        page = fetch(CONSULTA_URL, ttl=3600)
        return {
            "mercados": parse_select(page, "ddlDestino"),
            "productos": parse_select(page, "ddlProducto"),
            "origenes": parse_select(page, "ddlOrigen"),
        }
    return build()


ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
CAT_RE = re.compile(r'class="encabACT2"[^>]*colspan="8"[^>]*>(.*?)</td>', re.S | re.I)
RANGO_RE = re.compile(r"Registros del\s*([0-9/]+)\s*al\s*([0-9/]+)", re.I)


def to_num(s):
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def precios(params):
    fecha = params.get("fecha") or datetime.date.today().strftime("%d/%m/%Y")
    # el formato del sitio es dd/mm/yyyy
    if "-" in fecha:
        d = datetime.date.fromisoformat(fecha)
        fecha = d.strftime("%d/%m/%Y")
    destino = params.get("destino") or "100"  # por defecto CEDA Iztapalapa
    producto = params.get("producto") or "-1"
    origen = params.get("origen") or "-1"
    modo = params.get("modo") or "2"  # 1 = presentación comercial, 2 = kg calculado

    meta = metadata()
    mercados = {m["id"]: m["nombre"] for m in meta["mercados"]}
    destino_nombre = mercados.get(destino, "Todos")

    url = (
        RESULT_URL
        + "?fechaInicio=" + urllib.parse.quote(fecha)
        + "&fechaFinal=" + urllib.parse.quote(fecha)
        + "&ProductoId=" + urllib.parse.quote(producto)
        + "&OrigenId=" + urllib.parse.quote(origen)
        + "&Origen=Todos"
        + "&DestinoId=" + urllib.parse.quote(destino)
        + "&Destino=" + urllib.parse.quote(destino_nombre)
        + "&PreciosPorId=" + urllib.parse.quote(modo)
        + "&RegistrosPorPagina=500"
    )
    page = fetch(url)

    m = RANGO_RE.search(page)
    desde = html.unescape(m.group(1)) if m else None
    hasta = html.unescape(m.group(2)) if m else None

    # aislar la tabla de resultados
    start = page.find('id="tblResultados"')
    body = page[start : page.find("</table>", start)] if start >= 0 else page

    categorias = []
    actual = None
    for rowm in ROW_RE.finditer(body):
        row = rowm.group(1)
        cat = CAT_RE.search(row)
        if cat:
            actual = {"categoria": strip_tags(cat.group(1)), "productos": []}
            categorias.append(actual)
            continue
        cells = [strip_tags(c) for c in CELL_RE.findall(row)]
        if len(cells) >= 8 and actual is not None and cells[0]:
            actual["productos"].append({
                "producto": cells[0],
                "calidad": cells[1],
                "presentacion": cells[2],
                "origen": cells[3],
                "precio_min": to_num(cells[4]),
                "precio_max": to_num(cells[5]),
                "precio_frecuente": to_num(cells[6]),
                "obs": cells[7],
            })
    categorias = [c for c in categorias if c["productos"]]
    return {"mercado": mercados.get(destino, destino), "destino_id": destino,
            "desde": desde, "hasta": hasta, "modo": modo, "categorias": categorias}


class Handler(http.server.BaseHTTPRequestHandler):
    def _send_json(self, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        try:
            if p.path == "/api/metadatos":
                self._send_json(metadata())
            elif p.path == "/api/precios":
                self._send_json(precios(dict(urllib.parse.parse_qsl(p.query))))
            elif p.path in ("/", "/index.html"):
                with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"), "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send_error(404)
        except Exception as e:
            self._send_json({"error": str(e)})

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"SNIIM precios -> http://127.0.0.1:{PORT}")
    srv.serve_forever()
