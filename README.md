# Precios SNIIM — frontend mejorado (desplegable)

App que consulta en vivo los precios al mayoreo de frutas y hortalizas del
SNIIM (Secretaría de Economía, México) y los muestra en una interfaz moderna
y responsiva (funciona en celular).

## Archivos

- `index.html` — frontend (estático, se sirve solo)
- `api/metadatos.py` y `api/precios.py` — funciones serverless para **Vercel**
- `app.py`, `wsgi.py`, `Procfile`, `requirements.txt` — versión Flask para
  **Render** (o cualquier host con gunicorn)
- `render.yaml` — Blueprint de Render
- `server.py` — versión para correr en local sin dependencias

## Opción A: Vercel (recomendada ahora — Render tiene incidente en el plan free)

1. Crea cuenta gratuita en https://vercel.com.
2. "Add New Project" → importa el repo `ermakmx/preciosbasicos`.
   Vercel detecta `index.html` (estático) y las funciones en `api/`
   automáticamente; no requiere configuración extra.
3. Te da una URL pública tipo `https://preciosbasicos.vercel.app`
   → ábrela desde el celular.
   El plan Hobby (free) permite conexiones salientes arbitrarias, así el
   proxy al SNIIM funciona sin restricción.

## Opción B: Render (cuando se resuelva su incidente actual)

El repo ya tiene `render.yaml` (Blueprint) y `Procfile`: crea un Web Service
free desde el repo y Render hará todo solo.

## Opción C: PythonAnywhere — ⚠️ NO recomendada

Su plan free bloquea conexiones salientes hacia sitios que no estén en su
whitelist (el SNIIM no lo está), así que el proxy fallaría. Solo sirve si
tienes cuenta de pago.

## Uso local (sin publicar)

```
python server.py
```
y abre http://127.0.0.1:8765 — o desde el celular con `http://TU_IP_LOCAL:8765`
si estás en la misma red Wi-Fi.

## API (mismas rutas en Vercel y Render)

- `GET /api/metadatos` → mercados, productos y orígenes
- `GET /api/precios?fecha=AAAA-MM-DD&destino=100&origen=-1&modo=2`
  → `{mercado, categorias:[{categoria, productos:[{producto, calidad,
  presentacion, origen, precio_min, precio_max, precio_frecuente, obs}]}]}`

Parámetros: `fecha` (vacío = hoy), `destino` (100 = CEDA Iztapalapa por
defecto), `origen` (-1 = todos), `modo` (2 = kg calculado, 1 = presentación).
