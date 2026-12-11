import hashlib
import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


def buscar_procuradores() -> list:
    resultados = []
    url = "https://www.subastasprocuradores.com/"

    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            cards = soup.select(".auction-item, .subasta-card, article, .card")
            for card in cards[:40]:
                title_el = card.select_one("h2, h3, h4, .title, a")
                if not title_el:
                    continue
                titulo = title_el.get_text(" ", strip=True)
                if len(titulo) < 8:
                    continue
                link_el = card.select_one("a[href]")
                href = link_el["href"] if link_el else url
                url_completa = href if href.startswith("http") else f"https://www.subastasprocuradores.com/{href.lstrip('/')}"
                desc = card.get_text(" | ", strip=True)

                precio_m = re.search(r"([0-9.,]+)\s*€", desc)
                precio = None
                if precio_m:
                    try:
                        precio = float(precio_m.group(1).replace(".", "").replace(",", "."))
                    except ValueError:
                        precio = None

                uid = "PROC-" + hashlib.md5(url_completa.encode("utf-8")).hexdigest()[:12]
                resultados.append({
                    "id": uid,
                    "plataforma": "Subastas Procuradores",
                    "titulo": titulo[:180],
                    "descripcion": desc[:550],
                    "direccion": desc[:150],
                    "localidad": "",
                    "provincia": "",
                    "direccion_completa": desc[:150],
                    "precio": precio,
                    "fecha_fin": "",
                    "url": url_completa
                })
    except Exception as e:
        print(f"[Procuradores Warning] {e}")

    return resultados
