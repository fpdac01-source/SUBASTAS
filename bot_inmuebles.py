import json
import os
from datetime import datetime, timezone

from filter_engine import evaluar_inmueble
from notifier import notificar_subasta
from scrapers import (
    buscar_todas_espana,
    buscar_seguridad_social,
    buscar_procuradores,
)

CONFIG_FILE = "config.json"
DATA_FILE = os.path.join("data", "alertas.json")
HTML_OUT = os.path.join("docs", "index.html")
TEMPLATE_FILE = os.path.join("templates", "index.html")
# Todas las subastas activas de España (lo que muestra el buscador de la app)
CATALOGO_FILE = os.path.join("docs", "subastas.json")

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


def actualizar_catalogo_espana(ahora: str) -> list:
    """Actualiza docs/subastas.json con todas las subastas activas de España.
    Devuelve las subastas que aparecen por primera vez."""
    catalogo = cargar_json(CATALOGO_FILE, {})
    previas = {s["id"]: s for s in catalogo.get("subastas", [])}
    activas, completo = buscar_todas_espana(previas, ahora)

    if not completo:
        # Si alguna búsqueda falló, se conservan las que aún no han terminado
        ids = {s["id"] for s in activas}
        hoy = datetime.now(timezone.utc).isoformat()
        activas += [s for s in previas.values()
                    if s["id"] not in ids and (s.get("fecha_fin") or "9999") >= hoy[:10]]

    activas.sort(key=lambda s: s.get("fecha_fin") or "9999")
    # Una subasta por línea: el archivo pesa menos y los cambios diarios se ven claros en GitHub
    os.makedirs(os.path.dirname(CATALOGO_FILE), exist_ok=True)
    with open(CATALOGO_FILE, "w", encoding="utf-8") as f:
        f.write('{"actualizado": %s, "total": %d, "subastas": [\n' % (json.dumps(ahora), len(activas)))
        f.write(",\n".join(json.dumps(s, ensure_ascii=False, separators=(",", ":")) for s in activas))
        f.write("\n]}\n")
    return [s for s in activas if s["id"] not in previas]


def main():
    config = cargar_json(CONFIG_FILE, {})
    plats = config.get("plataformas", {})
    guardadas = cargar_json(DATA_FILE, [])
    ids_vistos = {item["id"] for item in guardadas}
    urls_vistas = {item.get("url") for item in guardadas if item.get("url")}
    ahora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Portal de Subastas del BOE: juzgados, notarios, Hacienda (AEAT) y otras administraciones
    recien_publicadas = actualizar_catalogo_espana(ahora)
    brutas = [
        s for s in recien_publicadas
        if (plats.get("aeat_hacienda") if s.get("origen") == "Hacienda (AEAT)" else plats.get("boe"))
    ]
    if plats.get("seguridad_social"):
        brutas.extend(buscar_seguridad_social())
    if plats.get("subastas_procuradores"):
        brutas.extend(buscar_procuradores())

    nuevas = []

    for subasta in brutas:
        if subasta["id"] in ids_vistos or subasta.get("url") in urls_vistas:
            continue
        es_valida, tipos_ok, lugares_ok = evaluar_inmueble(subasta, config)
        if not es_valida:
            continue

        subasta = dict(subasta)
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
    print(f"[{ahora}] Subastas nuevas en España: {len(recien_publicadas)} | "
          f"Coincidencias con tus filtros: {len(nuevas)} | "
          f"Avisos enviados: {min(len(nuevas), MAX_AVISOS_POR_EJECUCION)}")


if __name__ == "__main__":
    main()
