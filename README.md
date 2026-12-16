# 🏠 Radar Automático de Subastas de Inmuebles (Casas, Viviendas, Trasteros)

Aplicación lista para subir a **GitHub** que vigila diariamente **BOE, Hacienda (AEAT), Seguridad Social y Subastas Procuradores** buscando **casas, viviendas, trasteros, garajes o solares** en los **lugares y direcciones exactas** que tú le indiques.

## 🔎 Buscador de todas las subastas de España

La app tiene una pestaña **"Buscar en toda España"** con todas las subastas activas (celebrándose y de próxima apertura) del **Portal de Subastas del BOE**, que es donde publican los juzgados, los notarios, **Hacienda (AEAT)**, las demás administraciones tributarias (ayuntamientos, diputaciones, haciendas forales) y otras administraciones.

Puedes filtrar por provincia, localidad, tipo de bien (vivienda, garaje, trastero, local, solar, vehículos...), quién subasta, estado y precio. Con el botón **"Avisarme de subastas como estas"** la búsqueda pasa a *Mis avisos* para que el robot te avise de las nuevas.

El robot descarga el listado dos veces al día en `docs/subastas.json` (solo abre la ficha de las subastas nuevas).

## 🔔 ¿Cómo te avisa cuando sale una subasta con tus características?

Cada vez que el robot encuentra una subasta nueva que coincide con tus inmuebles y direcciones, dispara automáticamente:
1. **Mensaje emergente en la web de la aplicación** (`GitHub Pages`), con notificación del navegador/móvil y tarjeta destacada.
2. **Notificación push en tu móvil vía GitHub Issues:** Abre un aviso en tu repositorio con todos los datos y enlace directo.
3. **Mensaje a tu Telegram y/o Correo Electrónico** (si añades tus claves en *Settings → Secrets* de GitHub).

## 🚀 Puesta en marcha en GitHub (en 4 pasos)

1. **Sube los archivos respetando las carpetas** (en especial `.github/workflows/`, que es donde GitHub busca el robot).
2. **Activa permisos de escritura para Actions:**
   - Ve a **Settings → Actions → General → Workflow permissions**, marca **Read and write permissions** y guarda.
3. **Activa la web en GitHub Pages:**
   - Ve a **Settings → Pages**, elige `Deploy from a branch`, selecciona la rama `main` y la carpeta `/docs`, y guarda.
4. **Indica tus inmuebles y direcciones:**
   - Puedes añadirlos desde la propia web publicada en GitHub Pages (introduciendo tu `usuario/repo` y un Personal Access Token para guardar directo en `config.json`) o editando `config.json` en GitHub.
5. **(Opcional) Avisos por Telegram o Email:**
   - Añade en **Settings → Secrets and variables → Actions** los secretos `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `EMAIL_SENDER`, `EMAIL_PASSWORD` y `EMAIL_RECIPIENT`.

## 📁 Estructura del repositorio
```
.github/workflows/radar_inmuebles.yml  → robot diario (GitHub Actions)
bot_inmuebles.py                       → programa principal
filter_engine.py / notifier.py         → filtros y avisos (Issues, Telegram, email)
scrapers/                              → Portal de Subastas BOE (toda España), Seguridad Social, Procuradores
docs/subastas.json                     → todas las subastas activas de España (buscador)
templates/index.html                   → plantilla de la web
docs/index.html                        → web generada (GitHub Pages)
data/alertas.json                      → subastas ya avisadas
config.json                            → tus inmuebles, lugares y precios
```

> Para no recibir una avalancha de avisos, el robot envía como máximo 15 por ejecución (`MAX_AVISOS_POR_EJECUCION` en `bot_inmuebles.py`); el resto aparece igualmente en la web.

## 📱 App para Android (APK)
El robot **"Compilar APK Android"** (`.github/workflows/build_apk.yml`) crea la app con Capacitor y la publica en **Releases → "Radar Subastas · APK Android"**.
1. Descarga `RadarSubastas.apk` desde el móvil e instálala (Android pedirá permitir apps de origen desconocido).
2. La app abre la web del radar en GitHub Pages, así que siempre muestra las últimas alertas sin reinstalar nada.
3. Para recompilarla: pestaña **Actions → Compilar APK Android → Run workflow** (también se recompila sola al cambiar la carpeta `android/`).

También puedes instalar la web directamente desde Chrome (menú ⋮ → *Instalar aplicación*), ya que es una PWA.
