# Precios SNIIM — frontend mejorado (desplegable)

App que consulta en vivo los precios al mayoreo de los **mercados agrícolas**
del SNIIM (Secretaría de Economía, México) y los muestra en una interfaz
moderna y responsiva (funciona en celular).

Cubre las 5 secciones de precios del portal:

| Sección | Tipo de consulta |
|---|---|
| Frutas y hortalizas | por fecha |
| Flores | por fecha |
| Granos básicos | por semana del mes |
| Aceites y grasas | por semana del mes |
| Insumos agrícolas | por quincena del mes |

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

- `GET /api/metadatos?seccion=frutas` → mercados, productos y orígenes de la sección
  (secciones: `frutas`, `flores`, `granos`, `aceites`, `insumos`)
- `GET /api/precios?seccion=...&destino=100&...`
  → `{categorias:[{categoria, productos:[{producto, calidad,
  presentacion, origen, precio_min, precio_max, precio_frecuente, obs}]}],
  desde, hasta}`

Parámetros por sección:
- `frutas`/`flores`: `fecha` (AAAA-MM-DD, vacío = hoy), `origen` (-1 = todos),
  `modo` (2 = kg calculado, 1 = presentación).
- `granos`/`aceites`: `semana` (1-5), `mes` (1-12), `anio`.
- `insumos`: `quincena` (1-2), `mes`, `anio`.
- `destino`: id del mercado/estado; si no existe en la sección se usa el primero.

Los datos se actualizan los días hábiles (lunes a viernes); las secciones
semanales y quincenas muestran la última quincena/semana publicada.
