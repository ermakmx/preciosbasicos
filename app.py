# -*- coding: utf-8 -*-
"""
Versión Flask para publicar en hosting gratuito (PythonAnywhere / Render).

Mismo proxy que server.py pero con WSGI:
  GET /                -> el frontend (index.html)
  GET /api/metadatos   -> mercados, productos y orígenes del SNIIM
  GET /api/precios     -> precios en JSON (parámetros: fecha, destino, origen, modo)
"""
import html
import json
import re
import time
import urllib.parse
import urllib.request
import datetime

from flask import Flask, jsonify, request, send_from_directory, abort

import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BASE = "https://www.economia-sniim.gob.mx/nuevo/"
CONSULTA_URL = BASE + "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/ConsultaFrutasYHortalizas.aspx"
RESULT_URL = BASE + "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/ResultadosConsultaFechaFrutasYHortalizas.aspx"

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
    if "-" in fecha:
        d = datetime.date.fromisoformat(fecha)
        fecha = d.strftime("%d/%m/%Y")
    destino = params.get("destino") or "100"
    producto = params.get("producto") or "-1"
    origen = params.get("origen") or "-1"
    modo = params.get("modo") or "2"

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
    return {
        "mercado": mercados.get(destino, destino),
        "destino_id": destino,
        "desde": desde,
        "hasta": hasta,
        "modo": modo,
        "categorias": categorias,
    }


app = Flask(__name__, static_folder=BASE_DIR, static_url_path="")


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/metadatos")
def api_metadatos():
    return jsonify(metadata())


@app.route("/api/precios")
def api_precios():
    return jsonify(precios(request.args.to_dict()))


@app.errorhandler(404)
def not_found(_):
    return abort(404)

# Alias para WSGI (gunicorn wsgi:app o from app import app)
application = app

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8765, debug=False)
