import json
import os
from datetime import datetime, timezone

from filter_engine import evaluar_inmueble
from notifier import notificar_subasta
from scrapers import (
    buscar_boe,
    buscar_hacienda,
    buscar_seguridad_social,
    buscar_procuradores,
)

CONFIG_FILE = "config.json"
DATA_FILE = os.path.join("data", "alertas.json")
HTML_OUT = os.path.join("docs", "index.html")
TEMPLATE_FILE = os.path.join("templates", "index.html")

# Límite de avisos (Issues/Telegram/email) por ejecución, para evitar
# una avalancha si un scraper devuelve muchos resultados de golpe.
MAX_AVISOS_POR_EJECUCION = 15



def cargar_json(ruta: str, defecto):
    if not os.path.exists(ruta):
        return defecto
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def guardar_json(ruta: str, datos):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)


def generar_web_paginas(alertas: list, config: dict, ultima_ejecucion: str):
    os.makedirs("docs", exist_ok=True)
    with open(TEMPLATE_FILE, "r", encoding="utf-8") as f:
        plantilla = f.read()
    # Evita que un "</script>" dentro de los datos rompa el <script> de la página
    def a_js(obj):
        return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")
    html_final = (
        plantilla
        .replace("__CONFIG_JSON__", a_js(config))
        .replace("__AUCTIONS_JSON__", a_js(alertas))
        .replace("__LAST_RUN__", ultima_ejecucion)
    )
    with open(HTML_OUT, "w", encoding="utf-8") as f:
        f.write(html_final)


def main():
    config = cargar_json(CONFIG_FILE, {})
    plats = config.get("plataformas", {})
    guardadas = cargar_json(DATA_FILE, [])
    ids_vistos = {item["id"] for item in guardadas}
    urls_vistas = {item.get("url") for item in guardadas if item.get("url")}

    brutas = []
    if plats.get("boe"):
        brutas.extend(buscar_boe())
    if plats.get("aeat_hacienda"):
        brutas.extend(buscar_hacienda())
    if plats.get("seguridad_social"):
        brutas.extend(buscar_seguridad_social())
    if plats.get("subastas_procuradores"):
        brutas.extend(buscar_procuradores())

    ahora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    nuevas = []

    for subasta in brutas:
        # BOE y Hacienda pueden devolver la misma subasta (mismo enlace): se avisa una sola vez
        if subasta["id"] in ids_vistos or subasta.get("url") in urls_vistas:
            continue
        es_valida, tipos_ok, lugares_ok = evaluar_inmueble(subasta, config)
        if not es_valida:
            continue

        subasta["tipos_coincidentes"] = tipos_ok
        subasta["lugares_coincidentes"] = lugares_ok
        subasta["detectada_el"] = ahora

        if len(nuevas) < MAX_AVISOS_POR_EJECUCION:
            notificar_subasta(subasta)
        nuevas.append(subasta)
        ids_vistos.add(subasta["id"])
        if subasta.get("url"):
            urls_vistas.add(subasta["url"])

    todas = (nuevas + guardadas)[:500]
    guardar_json(DATA_FILE, todas)
    generar_web_paginas(todas, config, ahora)
    print(f"[{ahora}] Analizadas: {len(brutas)} | Coincidencias nuevas: {len(nuevas)} | "
          f"Avisos enviados: {min(len(nuevas), MAX_AVISOS_POR_EJECUCION)}")


if __name__ == "__main__":
    main()
