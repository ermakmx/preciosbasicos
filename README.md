# Precios SNIIM — frontend mejorado (desplegable)

App que consulta en vivo los precios al mayoreo de frutas y hortalizas del
SNIIM (Secretaría de Economía, México) y los muestra en una interfaz moderna
y responsiva (funciona en celular).

## Archivos

- `app.py` — backend Flask (proxy + parser del sitio del SNIIM)
- `index.html` — frontend (se sirve solo, sin depender de nada externo)
- `requirements.txt`, `wsgi.py`, `Procfile` — para despliegue
- `server.py` — versión para correr en local sin Flask

## Opción A: PythonAnywhere (recomendada, 100% gratuita)

1. Crea cuenta gratuita en https://www.pythonanywhere.com (nivel "Beginner").
2. Abre una **Files** (o consola) y sube los 3 archivos a tu carpeta home:
   `app.py`, `index.html`, `requirements.txt`.
3. Ve a la pestaña **Web** → crea un nuevo web app (Python, ruta vacía,
   manual config).
4. En el archivo de configuración WSGI (puedes editarlo en "Edit your WSGI file")
   deja solo:
   ```python
   import sys
   path = '/home/TUUSUARIO'
   if path not in sys.path:
       sys.path.append(path)
   from app import app as application
   ```
   (o usa el archivo `wsgi.py` de este paquete con la misma idea).
5. Ejecuta en la consola de PythonAnywhere: `pip3 install --user flask`
   (no es necesario gunicorn ahí).
6. **Reload** el web app y visita: `http://TUUSUARIO.pythonanywhere.com`
   — ábrelo desde el celular con ese enlace.

## Opción B: Render (también gratuita)

1. Crea un repo (GitHub/GitLab) con estos archivos.
2. En https://render.com crea un **Web Service** free del repo.
3. Render detecta el `Procfile` y usa `requirements.txt` automáticamente.
4. Te da una URL pública tipo `https://tu-app.onrender.com`.
   Nota: el plan free "duerme" tras ~15 min sin uso; la primera carga
   después puede tardar ~30 s.

## Uso local

```
python server.py
```
y abre http://127.0.0.1:8765

## API (si quieres consumirla desde otra app)

- `GET /api/metadatos` → `{"mercados":[{id,nombre}...], "productos":[...], "origenes":[...]}`
- `GET /api/precios?fecha=2026-12-18&destino=100&origen=-1&modo=2`
  → `{"mercado":...,"categorias":[{"categoria":"Frutas","productos":[{producto,
  calidad,presentacion,origen,precio_min,precio_max,precio_frecuente,obs}]}]}`

Parámetros: `fecha` (AAAA-MM-DD o vacío = hoy), `destino` (id de mercado,
100 = CEDA Iztapalapa por defecto), `origen` (-1 = todos), `modo`
(2 = por kilogramo calculado, 1 = presentación comercial).
