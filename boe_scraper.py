import hashlib
import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9"
}


def _parse_precio(texto: str):
    if not texto:
        return None
    limpio = re.sub(r"[^0-9,]", "", texto).replace(",", ".")
    try:
        return float(limpio)
    except ValueError:
        return None


def buscar_boe() -> list:
    resultados = []
    base_url = "https://subastas.boe.es"
    search_url = f"{base_url}/subastas_ava.php"

    try:
        session = requests.Session()
        session.headers.update(HEADERS)
        session.get(search_url, timeout=15)

        payload = {
            "campo[2]": "SUBASTA.ESTADO.CODIGO",
            "dato[2]": "EJ",
            "page_hits": "60",
            "sort_field[0]": "SUBASTA.FECHA_INICIO",
            "sort_order[0]": "desc",
            "accion": "Buscar"
        }

        resp = session.post(search_url, data=payload, timeout=20)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        for item in soup.select("li.resultado-busqueda"):
            title_el = item.select_one("h3, h4, .titulo-subasta, a")
            titulo = title_el.get_text(" ", strip=True) if title_el else "Subasta de Inmueble BOE"
            link_el = item.select_one("a[href*='detalleSubasta']")
            href = link_el["href"] if link_el else ""
            url_completa = f"{base_url}/{href.lstrip('./')}" if href and not href.startswith("http") else (href or search_url)

            desc = item.get_text(" | ", strip=True)
            prov_m = re.search(r"Provincia:\s*([^|]+)", desc, re.IGNORECASE)
            provincia = prov_m.group(1).strip() if prov_m else ""

            loc_m = re.search(r"Localidad:\s*([^|]+)", desc, re.IGNORECASE)
            localidad = loc_m.group(1).strip() if loc_m else ""

            dir_m = re.search(r"Direcci[oó]n:\s*([^|]+)", desc, re.IGNORECASE)
            direccion = dir_m.group(1).strip() if dir_m else ""

            dir_completa = " - ".join([x for x in [direccion, localidad, provincia] if x]) or desc[:140]

            precio_m = re.search(r"Valor subasta:\s*([0-9.,]+\s*€)", desc, re.IGNORECASE)
            precio = _parse_precio(precio_m.group(1)) if precio_m else None

            fin_m = re.search(r"Fecha de conclusi[oó]n:\s*([^|]+)", desc, re.IGNORECASE)
            fecha_fin = fin_m.group(1).strip() if fin_m else ""

            uid = "BOE-" + hashlib.md5(url_completa.encode("utf-8")).hexdigest()[:12]
            resultados.append({
                "id": uid,
                "plataforma": "BOE",
                "titulo": titulo[:180],
                "descripcion": desc[:550],
                "direccion": direccion,
                "localidad": localidad,
                "provincia": provincia,
                "direccion_completa": dir_completa,
                "precio": precio,
                "fecha_fin": fecha_fin,
                "url": url_completa
            })
    except Exception as e:
        print(f"[BOE Warning] {e}")

    return resultados
