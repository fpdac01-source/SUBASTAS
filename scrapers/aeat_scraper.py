import hashlib
import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


def buscar_hacienda() -> list:
    resultados = []
    aeat_portal = "https://sede.agenciatributaria.gob.es/Sede/deudas-apremios-embargos-subastas/subastas.html"
    boe_aeat_url = "https://subastas.boe.es/subastas_ava.php"

    try:
        session = requests.Session()
        session.headers.update(HEADERS)
        session.get(boe_aeat_url, timeout=15)

        payload = {
            "campo[0]": "SUBASTA.ORIGEN",
            "dato[0]": "AEAT",
            "campo[2]": "SUBASTA.ESTADO.CODIGO",
            "dato[2]": "EJ",
            "page_hits": "60",
            "accion": "Buscar"
        }
        resp = session.post(boe_aeat_url, data=payload, timeout=20)
        soup = BeautifulSoup(resp.text, "lxml")

        for item in soup.select("li.resultado-busqueda"):
            title_el = item.select_one("h3, h4, a")
            titulo = title_el.get_text(" ", strip=True) if title_el else "Subasta Hacienda (AEAT)"
            link_el = item.select_one("a[href*='detalleSubasta']")
            href = link_el["href"] if link_el else ""
            url_completa = f"https://subastas.boe.es/{href.lstrip('./')}" if href else aeat_portal

            desc = item.get_text(" | ", strip=True)
            prov_m = re.search(r"Provincia:\s*([^|]+)", desc, re.IGNORECASE)
            provincia = prov_m.group(1).strip() if prov_m else ""

            loc_m = re.search(r"Localidad:\s*([^|]+)", desc, re.IGNORECASE)
            localidad = loc_m.group(1).strip() if loc_m else ""

            dir_m = re.search(r"Direcci[oó]n:\s*([^|]+)", desc, re.IGNORECASE)
            direccion = dir_m.group(1).strip() if dir_m else ""

            dir_completa = " - ".join([x for x in [direccion, localidad, provincia] if x]) or provincia

            precio_m = re.search(r"Valor subasta:\s*([0-9.,]+)", desc, re.IGNORECASE)
            precio = None
            if precio_m:
                try:
                    precio = float(precio_m.group(1).replace(".", "").replace(",", "."))
                except ValueError:
                    precio = None

            uid = "AEAT-" + hashlib.md5(url_completa.encode("utf-8")).hexdigest()[:12]
            resultados.append({
                "id": uid,
                "plataforma": "Hacienda (AEAT)",
                "titulo": titulo[:180],
                "descripcion": desc[:550],
                "direccion": direccion,
                "localidad": localidad,
                "provincia": provincia,
                "direccion_completa": dir_completa,
                "precio": precio,
                "fecha_fin": "",
                "url": url_completa
            })
    except Exception as e:
        print(f"[Hacienda Warning] {e}")

    return resultados
