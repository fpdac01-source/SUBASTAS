# 🏠 Radar Automático de Subastas de Inmuebles (Casas, Viviendas, Trasteros)

Aplicación lista para subir a **GitHub** que vigila diariamente **BOE, Hacienda (AEAT), Seguridad Social y Subastas Procuradores** buscando **casas, viviendas, trasteros, garajes o solares** en los **lugares y direcciones exactas** que tú le indiques.

## 🔔 ¿Cómo te avisa cuando sale una subasta con tus características?

Cada vez que el robot encuentra una subasta nueva que coincide con tus inmuebles y direcciones, dispara automáticamente:
1. **Mensaje emergente en la web de la aplicación** (`GitHub Pages`), con notificación del navegador/móvil y tarjeta destacada.
2. **Notificación push en tu móvil vía GitHub Issues:** Abre un aviso en tu repositorio con todos los datos y enlace directo.
3. **Mensaje a tu Telegram y/o Correo Electrónico** (si añades tus claves en *Settings → Secrets* de GitHub).

## 🚀 Puesta en marcha en GitHub (en 4 pasos)

1. **Sube todos los archivos de este ZIP a un repositorio en GitHub** (incluyendo la carpeta `.github`).
2. **Activa permisos de escritura para Actions:**
   - Ve a **Settings → Actions → General → Workflow permissions**, marca **Read and write permissions** y guarda.
3. **Activa la web en GitHub Pages:**
   - Ve a **Settings → Pages**, elige `Deploy from a branch`, selecciona la rama `main` y la carpeta `/docs`, y guarda.
4. **Indica tus inmuebles y direcciones:**
   - Puedes añadirlos desde la propia web publicada en GitHub Pages (introduciendo tu `usuario/repo` y un Personal Access Token para guardar directo en `config.json`) o editando `config.json` en GitHub.
5. **(Opcional) Avisos por Telegram o Email:**
   - Añade en **Settings → Secrets and variables → Actions** los secretos `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `EMAIL_SENDER`, `EMAIL_PASSWORD` y `EMAIL_RECIPIENT`.
