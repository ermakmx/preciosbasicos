# Función serverless de Vercel: metadatos del SNIIM
# (mercados, productos y orígenes) — sin dependencias externas
import html
import re
import urllib.request

BASE = "https://www.economia-sniim.gob.mx/nuevo/"
CONSULTA_URL = BASE + "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/ConsultaFrutasYHortalizas.aspx"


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


def metadata():
    page = fetch(CONSULTA_URL)
    return {
        "mercados": parse_select(page, "ddlDestino"),
        "productos": parse_select(page, "ddlProducto"),
        "origenes": parse_select(page, "ddlOrigen"),
    }


def handler(event, context):
    return metadata()
