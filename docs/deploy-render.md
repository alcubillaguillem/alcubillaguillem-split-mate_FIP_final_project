# Desplegar SplitMate en Render

La app se construye desde el `Dockerfile`; `render.yaml` describe el servicio. Ningún secreto está en el repositorio: los valores se escriben en el panel de Render.

## 1. Crear el servicio
1. Entra en https://dashboard.render.com con tu cuenta de GitHub.
2. **New → Blueprint** → elige el repositorio `alcubillaguillem-split-mate_FIP_final_project`, rama `main`.
3. Render lee `render.yaml` y pide los valores marcados `sync: false`. Cópialos de tu `.env`:
   - `DATABASE_URL`: la cadena de Neon.
   - `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GEMINI_API_KEY`.
   - `PUBLIC_BASE_URL`: de momento `https://splitmate.onrender.com` (si Render te da otro nombre, lo cambias en el paso 3).
4. **Apply**. El primer build tarda unos minutos; el log termina con `Your service is live`.

## 2. Comprobar
```
curl -s https://<tu-app>.onrender.com/health
```
Debe responder `{"status":"ok","db":"ok"}`. Las migraciones se aplican solas al arrancar, contra la misma base de Neon.

## 3. Ajustar la dirección real
Si la URL no es `https://splitmate.onrender.com`: Render → tu servicio → **Environment** → `PUBLIC_BASE_URL` = la URL real, sin barra final. Se vuelve a desplegar solo.

## 4. Google sign-in
Google Cloud → **APIs y servicios → Credenciales** → tu cliente web → **URIs de redireccionamiento autorizados → Agregar URI**:
```
https://<tu-app>.onrender.com/auth/google/callback
```
Deja también la de `http://localhost:3000/auth/google/callback`. **Guardar** y espera unos minutos.

## 5. Entregar
- En `course.json`: `"liveUrl": "https://<tu-app>.onrender.com"` (sin barra final).
- `node checks/ex4.mjs` comprueba el despliegue.
- Opcional (lo pide el ejercicio 4): Render → **Settings → Auto-Deploy → After CI Checks Pass**.

## Notas
- El plan gratuito se duerme tras unos 15 minutos sin visitas: la primera petición tarda unos 30-60 s. Ábrelo un rato antes de la defensa.
- `SESSION_SECRET` aparece en `.env.example` pero la app no lo usa: las sesiones son ids aleatorios guardados en la base de datos.
