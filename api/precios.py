# -*- coding: utf-8 -*-
# Función serverless de Vercel: precios por sección del SNIIM en JSON
import html
import re
import urllib.parse
import urllib.request
import datetime

BASE = "https://www.economia-sniim.gob.mx/nuevo/"
PATH = "Consultas/MercadosNacionales/PreciosDeMercado/Agricolas/"

SECTIONS = {
    "frutas":  {"nombre": "Frutas y Hortalizas", "page": "ConsultaFrutasYHortalizas.aspx",
                "result": "ResultadosConsultaFechaFrutasYHortalizas.aspx", "kind": "fecha", "ppid": True},
    "flores":  {"nombre": "Flores",              "page": "ConsultaFlores.aspx",
                "result": "ResultadosConsultaFechaFlores.aspx",             "kind": "fecha", "ppid": True},
    "granos":  {"nombre": "Granos básicos",      "page": "ConsultaGranos.aspx",
                "result": "ResultadosConsultaFechaGranos.aspx",             "kind": "semana"},
    "aceites": {"nombre": "Aceites y grasas",    "page": "ConsultaAceites.aspx",
                "result": "ResultadosConsultaFechaAceite.aspx",             "kind": "semana", "prod_param": "AceiteId"},
    "insumos": {"nombre": "Insumos agrícolas",   "page": "ConsultaInsumos.aspx",
                "result": "ResultadosConsultaFechaInsumos.aspx",            "kind": "quincena"},
}

MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
         "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}

ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
CAT_RE = re.compile(r'class="encabACT2"[^>]*colspan="[0-9]+"[^>]*>(.*?)</td>', re.S | re.I)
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


def period_params(params):
    hoy = datetime.date.today()
    fecha = params.get("fecha") or ""
    if fecha and "-" in fecha:
        fecha = datetime.date.fromisoformat(fecha).strftime("%d/%m/%Y")
    mes = params.get("mes") or ""
    if mes in MESES:
        mes = str(MESES[mes])
    ref = hoy if hoy.day >= 16 else hoy.replace(day=1) - datetime.timedelta(days=1)
    q = params.get("quincena") or ("1" if ref.day >= 16 else "2")
    m = str(ref.month) if not params.get("quincena") else (mes or str(hoy.month))
    a = str(ref.year) if not params.get("quincena") else (params.get("anio") or str(hoy.year))
    return {
        "fecha": fecha or hoy.strftime("%d/%m/%Y"),
        "semana": params.get("semana") or str(min(5, (hoy.day - 1) // 7 + 1)),
        "mes": m,
        "anio": a,
        "quincena": q,
    }


def build_url(cfg, params, mercados):
    destino = params.get("destino") or "100"
    destino_nombre = mercados.get(destino, "Todos")
    producto = params.get("producto") or "-1"
    origen = params.get("origen") or "-1"
    p = period_params(params)
    q = {"RegistrosPorPagina": "500"}
    if cfg["kind"] == "fecha":
        q.update({"fechaInicio": p["fecha"], "fechaFinal": p["fecha"], "ProductoId": producto,
                  "OrigenId": origen, "Origen": "Todos", "DestinoId": destino, "Destino": destino_nombre})
        if cfg.get("ppid"):
            q["PreciosPorId"] = params.get("modo") or "2"
    elif cfg["kind"] == "semana":
        q.update({"Semana": p["semana"], "Mes": p["mes"], "Anio": p["anio"],
                  cfg.get("prod_param", "ProductoId"): producto,
                  "OrigenId": origen, "Origen": "Todos", "DestinoId": destino, "Destino": destino_nombre})
    else:
        q.update({"Quincena": p["quincena"], "Mes": p["mes"], "Anio": p["anio"],
                  "ProductoId": producto, "DestinoId": destino, "Destino": destino_nombre})
    return BASE + PATH + cfg["result"] + "?" + urllib.parse.urlencode(q)


def map_row(cells, seccion, producto_default):
    if seccion == "frutas" and len(cells) >= 8:
        return {"producto": cells[0], "calidad": cells[1], "presentacion": cells[2], "origen": cells[3],
                "precio_min": to_num(cells[4]), "precio_max": to_num(cells[5]),
                "precio_frecuente": to_num(cells[6]), "obs": cells[7]}
    if seccion == "flores" and len(cells) >= 7:
        return {"producto": cells[0], "calidad": "", "presentacion": cells[1], "origen": cells[2],
                "precio_min": to_num(cells[3]), "precio_max": to_num(cells[4]),
                "precio_frecuente": to_num(cells[5]), "obs": cells[6]}
    if seccion == "granos" and len(cells) >= 6:
        # la tabla semanal de granos incluye una columna de fecha al inicio
        return {"producto": cells[1], "calidad": "", "presentacion": "", "origen": cells[2],
                "precio_min": to_num(cells[3]), "precio_max": to_num(cells[4]),
                "precio_frecuente": to_num(cells[5]), "obs": cells[6] if len(cells) > 6 else ""}
    if seccion == "aceites" and len(cells) >= 8:
        return {"producto": cells[2], "calidad": cells[1], "presentacion": cells[3], "origen": "",
                "fecha": cells[0], "precio_min": to_num(cells[4]), "precio_max": to_num(cells[5]),
                "precio_frecuente": to_num(cells[6]), "obs": cells[7]}
    if seccion == "insumos":
        if len(cells) >= 10:
            # todos los productos: fecha, producto, presentación, unidad, calidad, origen, min, max, frecuente, obs
            pres = (cells[2] + " " + cells[3]).strip()
            return {"producto": cells[1], "calidad": cells[4], "presentacion": pres,
                    "origen": cells[5], "precio_min": to_num(cells[6]), "precio_max": to_num(cells[7]),
                    "precio_frecuente": to_num(cells[8]), "obs": cells[9] if len(cells) > 9 else ""}
        if len(cells) >= 7:
            return {"producto": producto_default, "calidad": cells[1], "presentacion": cells[0], "origen": cells[2],
                    "precio_min": to_num(cells[3]), "precio_max": to_num(cells[4]),
                    "precio_frecuente": to_num(cells[5]), "obs": cells[6]}
    return None


def precios(params):
    seccion = params.get("seccion") or "frutas"
    cfg = SECTIONS[seccion]
    meta = metadata(seccion)
    mercados = {m["id"]: m["nombre"] for m in meta["mercados"]}
    destino = params.get("destino") or "100"
    if destino not in mercados and meta["mercados"]:
        destino = meta["mercados"][0]["id"]
    params = dict(params, destino=destino)
    page = fetch(build_url(cfg, params, mercados))

    m = RANGO_RE.search(page)
    desde = html.unescape(m.group(1)) if m else None
    hasta = html.unescape(m.group(2)) if m else None

    producto_default = "-1"
    if params.get("producto") and params.get("producto") != "-1":
        for p in meta["productos"]:
            if p["id"] == params["producto"]:
                producto_default = p["nombre"]

    start = page.find('id="tblResultados"')
    body = page[start:page.find("</table>", start)] if start >= 0 else page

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
        if not cells or cells[0] == "":
            continue
        r = map_row(cells, seccion, producto_default)
        if r and (r["precio_min"] is not None or r["precio_max"] is not None
                  or r["precio_frecuente"] is not None) and actual is not None:
            actual["productos"].append(r)
    categorias = [c for c in categorias if c["productos"]]
    if not categorias:
        todos = []
        for rowm in ROW_RE.finditer(body):
            cells = [strip_tags(c) for c in CELL_RE.findall(rowm.group(1))]
            r = map_row(cells, seccion, producto_default)
            if r and (r["precio_min"] is not None or r["precio_max"] is not None
                      or r["precio_frecuente"] is not None):
                todos.append(r)
        if todos:
            categorias = [{"categoria": cfg["nombre"], "productos": todos}]

    destino = params.get("destino") or "100"
    return {
        "seccion": seccion,
        "nombre": cfg["nombre"],
        "mercado": mercados.get(destino, destino),
        "destino_id": destino,
        "desde": desde,
        "hasta": hasta,
        "categorias": categorias,
    }


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    return precios(params)
