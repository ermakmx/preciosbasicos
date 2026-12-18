# -*- coding: utf-8 -*-
# Función serverless de Vercel: metadatos por sección del SNIIM
import html
import re
import urllib.request

BASE = "https://www.economia-sniim.gob.mx/nuevo/"
PATH = "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/"

SECTIONS = {
    "frutas":  {"nombre": "Frutas y Hortalizas", "page": "ConsultaFrutasYHortalizas.aspx", "kind": "fecha"},
    "flores":  {"nombre": "Flores",              "page": "ConsultaFlores.aspx",            "kind": "fecha"},
    "granos":  {"nombre": "Granos básicos",      "page": "ConsultaGranos.aspx",            "kind": "semana"},
    "aceites": {"nombre": "Aceites y grasas",    "page": "ConsultaAceites.aspx",           "kind": "semana"},
    "insumos": {"nombre": "Insumos agrícolas",   "page": "ConsultaInsumos.aspx",           "kind": "quincena"},
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; FrontendLocal/1.0)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    for enc in ("utf-8", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1", "replace")


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", " ", s)).strip()


def parse_select(page, name):
    m = re.search(r'<select[^>]*name="%s"[^>]*>(.*?)</select>' % name, page, re.S | re.I)
    if not m:
        return []
    opts = re.findall(r'<option[^>]*value="([^"]*)"[^>]*>(.*?)</option>', m.group(1), re.S | re.I)
    return [{"id": v, "nombre": strip_tags(t)} for v, t in opts if v != "-1"]


def metadata(seccion="frutas"):
    cfg = SECTIONS[seccion]
    page = fetch(BASE + PATH + cfg["page"])
    return {
        "seccion": seccion,
        "nombre": cfg["nombre"],
        "kind": cfg["kind"],
        "mercados": parse_select(page, "ddlDestino"),
        "productos": parse_select(page, "ddlProducto"),
        "origenes": parse_select(page, "ddlOrigen"),
    }


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    return metadata(params.get("seccion") or "frutas")
