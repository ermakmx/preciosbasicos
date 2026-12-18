# Función serverless de Vercel: precios al mayoreo del SNIIM en JSON
# Parámetros (query string): fecha (AAAA-MM-DD), destino (id mercado), origen, modo
import html
import re
import urllib.parse
import urllib.request
import datetime

BASE = "https://www.economia-sniim.gob.mx/nuevo/"
CONSULTA_URL = BASE + "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/ConsultaFrutasYHortalizas.aspx"
RESULT_URL = BASE + "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/ResultadosConsultaFechaFrutasYHortalizas.aspx"

ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
CAT_RE = re.compile(r'class="encabACT2"[^>]*colspan="8"[^>]*>(.*?)</td>', re.S | re.I)
RANGO_RE = re.compile(r"Registros del\s*([0-9/]+)\s*al\s*([0-9/]+)", re.I)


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


def to_num(s):
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def metadata():
    page = fetch(CONSULTA_URL)
    mercados = {m["id"]: m["nombre"] for m in parse_select(page, "ddlDestino")}
    return page, mercados


def precios(params):
    fecha = params.get("fecha") or datetime.date.today().strftime("%d/%m/%Y")
    if "-" in fecha:
        fecha = datetime.date.fromisoformat(fecha).strftime("%d/%m/%Y")
    destino = params.get("destino") or "100"
    producto = params.get("producto") or "-1"
    origen = params.get("origen") or "-1"
    modo = params.get("modo") or "2"

    page, mercados = metadata()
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


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    return precios(params)
