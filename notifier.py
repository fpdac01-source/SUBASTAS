import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests


def enviar_telegram(subasta: dict) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False

    precio_str = f"{subasta['precio']:,.2f} €" if subasta.get("precio") else "Consultar en ficha"
    mensaje = (
        f"🏠 *¡NUEVA SUBASTA DE INMUEBLE DETECTADA!*\n"
        f"🏛️ *Plataforma:* {subasta['plataforma']}\n\n"
        f"📌 *{subasta['titulo']}*\n"
        f"📍 *Lugar / Dirección:* {subasta.get('direccion_completa', 'Ver descripción')}\n"
        f"🏷️ *Coincide con:* {', '.join(subasta.get('tipos_coincidentes', []))} en {', '.join(subasta.get('lugares_coincidentes', []))}\n"
        f"💶 *Valoración / Puja:* {precio_str}\n"
        f"⏳ *Fin subasta:* {subasta.get('fecha_fin', 'Ver enlace')}\n\n"
        f"🔗 [Abrir subasta oficial]({subasta['url']})"
    )

    try:
        api = f"https://api.telegram.org/bot{token}/sendMessage"
        r = requests.post(api, json={"chat_id": chat_id, "text": mensaje, "parse_mode": "Markdown"}, timeout=15)
        if r.status_code != 200:
            # Títulos con "_", "*" o "[" rompen el formato Markdown: se reenvía como texto plano
            r = requests.post(api, json={"chat_id": chat_id, "text": mensaje.replace("*", "")}, timeout=15)
        if r.status_code != 200:
            print(f"[Telegram Error] {r.status_code}: {r.text[:200]}")
        return r.status_code == 200
    except Exception as e:
        print(f"[Telegram Error] {e}")
        return False


def enviar_email(subasta: dict) -> bool:
    sender = os.getenv("EMAIL_SENDER", "").strip()
    password = os.getenv("EMAIL_PASSWORD", "").strip()
    recipient = os.getenv("EMAIL_RECIPIENT", "").strip()
    if not sender or not password or not recipient:
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"🏠 Alerta Subasta ({subasta['plataforma']}): {subasta['titulo'][:65]}"
        msg["From"] = sender
        msg["To"] = recipient

        precio_str = f"{subasta['precio']:,.2f} €" if subasta.get("precio") else "Consultar"
        html = f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #1f2328;">
            <h2 style="color: #0969da;">🏠 Nueva subasta encontrada en {subasta['plataforma']}</h2>
            <p><strong>Inmueble:</strong> {subasta['titulo']}</p>
            <p><strong>Lugar / Dirección:</strong> {subasta.get('direccion_completa', '')}</p>
            <p><strong>Filtros detectados:</strong> {', '.join(subasta.get('tipos_coincidentes', []))} · {', '.join(subasta.get('lugares_coincidentes', []))}</p>
            <p><strong>Valor subasta:</strong> {precio_str}</p>
            <p><strong>Detalle:</strong> {subasta.get('descripcion', '')}</p>
            <p><a href="{subasta['url']}" style="background:#1f883d;color:#fff;padding:10px 18px;text-decoration:none;border-radius:6px;font-weight:bold;">Ver subasta oficial</a></p>
          </body>
        </html>
        """
        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender, password)
            server.sendmail(sender, recipient, msg.as_string())
        return True
    except Exception as e:
        print(f"[Email Error] {e}")
        return False


def crear_aviso_github_issue(subasta: dict) -> bool:
    token = os.getenv("GITHUB_TOKEN", "").strip()
    repo = os.getenv("GITHUB_REPOSITORY", "").strip()
    if not token or not repo:
        return False

    precio_str = f"{subasta['precio']:,.2f} €" if subasta.get("precio") else "Consultar"
    titulo = f"🏠 [{subasta['plataforma']}] {subasta['titulo'][:85]}"
    cuerpo = (
        f"### 🔔 Alerta de Inmueble en Subasta\n\n"
        f"- **Plataforma:** {subasta['plataforma']}\n"
        f"- **Lugar / Dirección:** {subasta.get('direccion_completa', 'Ver descripción')}\n"
        f"- **Tipo detectado:** `{', '.join(subasta.get('tipos_coincidentes', []))}`\n"
        f"- **Zona / Dirección coincidente:** `{', '.join(subasta.get('lugares_coincidentes', []))}`\n"
        f"- **Importe / Valor:** {precio_str}\n"
        f"- **Fecha de cierre:** {subasta.get('fecha_fin', 'Ver enlace oficial')}\n\n"
        f"#### Descripción completa\n{subasta.get('descripcion', '')}\n\n"
        f"👉 **[Ir directamente a la subasta oficial]({subasta['url']})**"
    )

    try:
        r = requests.post(
            f"https://api.github.com/repos/{repo}/issues",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json"
            },
            json={"title": titulo, "body": cuerpo, "labels": ["alerta-inmueble", subasta["plataforma"]]},
            timeout=15
        )
        return r.status_code in (200, 201)
    except Exception as e:
        print(f"[GitHub Issue Error] {e}")
        return False


def notificar_subasta(subasta: dict):
    crear_aviso_github_issue(subasta)
    enviar_telegram(subasta)
    enviar_email(subasta)
