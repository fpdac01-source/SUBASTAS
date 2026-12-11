import hashlib
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


def buscar_seguridad_social() -> list:
    resultados = []
    ss_url = "https://www.seg-social.es/wps/portal/wss/internet/InformacionUtil/5300/2748"

    try:
        resp = requests.get(ss_url, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            for link in soup.select("a[href*='subasta'], a[href*='Subasta']"):
                texto = link.get_text(" ", strip=True)
                href = link.get("href", "")
                if len(texto) < 12:
                    continue
                url_completa = href if href.startswith("http") else f"https://www.seg-social.es{href}"
                uid = "TGSS-" + hashlib.md5((url_completa + texto).encode("utf-8")).hexdigest()[:12]
                resultados.append({
                    "id": uid,
                    "plataforma": "Seguridad Social",
                    "titulo": texto[:180],
                    "descripcion": f"Subasta de bien inmueble embargado por la TGSS: {texto}",
                    "direccion": texto,
                    "localidad": "",
                    "provincia": "",
                    "direccion_completa": texto,
                    "precio": None,
                    "fecha_fin": "",
                    "url": url_completa
                })
    except Exception as e:
        print(f"[Seguridad Social Warning] {e}")

    return resultados
