"""
Lee TODAS las subastas activas de España del Portal de Subastas del BOE
(subastas.boe.es), que es donde publican los juzgados, notarios, Hacienda (AEAT),
las demás administraciones tributarias y otras administraciones.

- Busca las subastas "Celebrándose" y "Próxima apertura" de cada origen.
- Para cada subasta nueva abre su ficha (datos generales + bien) para sacar
  provincia, localidad, dirección, tipo de bien y valor de subasta.
- Las fichas ya leídas se reutilizan (caché), así cada día solo se abren las nuevas.
"""
import re
import time

import requests
from bs4 import BeautifulSoup

BASE = "https://subastas.boe.es"
BUSQUEDA = f"{BASE}/subastas_ava.php"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9",
}

ORIGENES = {
    "J": "Judicial",
    "A": "Hacienda (AEAT)",
    "R": "Otras administraciones tributarias",
    "N": "Notarial",
    "G": "Administrativa general",
}
ESTADOS = {"EJ": "Celebrándose", "PU": "Próxima apertura"}

PAUSA = 0.25            # segundos entre peticiones, para no cargar el portal
MAX_FICHAS = 2500       # fichas nuevas como máximo por ejecución
MAX_SEGUNDOS = 40 * 60  # tiempo máximo leyendo fichas por ejecución


def _limpiar(t: str) -> str:
    return re.sub(r"\s+", " ", t or "").strip()


def _importe(texto: str):
    m = re.search(r"([0-9][0-9.]*,[0-9]{2})\s*€", texto or "")
    if not m:
        return None
    try:
        return float(m.group(1).replace(".", "").replace(",", "."))
    except ValueError:
        return None


def _iso(texto: str) -> str:
    m = re.search(r"ISO:\s*([0-9T:+\-]+)", texto or "")
    return m.group(1) if m else ""


def _tabla(soup) -> dict:
    datos = {}
    for tr in soup.select("table tr"):
        th, td = tr.find("th"), tr.find("td")
        if th and td:
            clave = _limpiar(th.get_text(" ")).lower()
            datos.setdefault(clave, _limpiar(td.get_text(" ")))
    return datos


def _buscar(session, origen: str, estado: str) -> list:
    """Devuelve la lista resumida de subastas de un origen y estado (todas las páginas)."""
    payload = {
        "campo[0]": "SUBASTA.ORIGEN", "dato[0]": origen,
        "campo[2]": "SUBASTA.ESTADO.CODIGO", "dato[2]": estado,
        "page_hits": "500",
        "sort_field[0]": "SUBASTA.FECHA_FIN", "sort_order[0]": "asc",
        "accion": "Buscar",
    }
    resp = session.post(BUSQUEDA, data=payload, timeout=60)
    resp.raise_for_status()
    resultados, vistas = [], set()
    for _ in range(40):  # tope de páginas por seguridad
        soup = BeautifulSoup(resp.text, "lxml")
        for li in soup.select("li.resultado-busqueda"):
            h3 = li.find("h3")
            m = re.search(r"(SUB-[A-Z0-9\-]+)", h3.get_text(" ") if h3 else "")
            if not m or m.group(1) in vistas:
                continue
            vistas.add(m.group(1))
            ps = [_limpiar(p.get_text(" ")) for p in li.find_all("p")]
            resumen = next((p for p in ps if not p.startswith(("Expediente:", "Estado:"))), "")
            h4 = li.find("h4")
            resultados.append({
                "id": m.group(1),
                "autoridad": _limpiar(h4.get_text(" ")) if h4 else "",
                "resumen": resumen,
            })
        siguiente = None
        for a in soup.select("a[href*='accion=Mas']"):
            if re.search(r"-\d+-\d+$", a.get("href", "")) and "siguiente" in (a.get_text(" ") + (a.get("title") or "")).lower():
                siguiente = a["href"]
                break
        if not siguiente:
            break
        time.sleep(PAUSA)
        resp = session.get(f"{BASE}/{siguiente.lstrip('./')}", timeout=60)
    return resultados


def _ficha(session, id_sub: str) -> dict:
    """Lee la ficha de una subasta: datos generales (ver=1) y bien/lote 1 (ver=3)."""
    url = f"{BASE}/detalleSubasta.php?idSub={id_sub}"
    gen_soup = BeautifulSoup(session.get(url, timeout=30).text, "lxml")
    gen = _tabla(gen_soup)
    time.sleep(PAUSA)
    bien_soup = BeautifulSoup(session.get(url + "&ver=3", timeout=30).text, "lxml")
    bien = _tabla(bien_soup)

    clase, subtipo = "", ""
    for h in bien_soup.select("h4, h3"):
        m = re.search(r"Bien\s+\d+\s*-\s*([^()]+?)\s*(?:\(([^)]+)\))?$", _limpiar(h.get_text(" ")))
        if m:
            clase, subtipo = m.group(1).strip(), (m.group(2) or "").strip()
            break
    num_bienes = len([h for h in bien_soup.select("h4, h3") if re.match(r"Bien\s+\d+", _limpiar(h.get_text(" ")))])

    lotes_txt = gen.get("lotes", "")
    lotes = int(lotes_txt) if lotes_txt.isdigit() else 1
    precio = _importe(gen.get("valor subasta", "")) or _importe(bien.get("valor subasta", ""))
    tasacion = _importe(gen.get("tasación", "")) or _importe(bien.get("valor de tasación", ""))
    deposito = _importe(gen.get("importe del depósito", "")) or _importe(bien.get("importe del depósito", ""))

    return {
        "tipo_subasta": gen.get("tipo de subasta", ""),
        "fecha_inicio": _iso(gen.get("fecha de inicio", "")),
        "fecha_fin": _iso(gen.get("fecha de conclusión", "")),
        "lotes": lotes,
        "bienes": max(num_bienes, 1),
        "clase_bien": clase,       # Inmueble / Vehículo / Mueble...
        "subtipo": subtipo,        # Vivienda / Garaje / Turismo...
        "descripcion": bien.get("descripción", "")[:400],
        "direccion": bien.get("dirección", ""),
        "cp": bien.get("código postal", ""),
        "localidad": bien.get("localidad", ""),
        "provincia": bien.get("provincia", ""),
        "precio": precio,
        "tasacion": tasacion,
        "deposito": deposito,
        "url": url,
    }


def _titulo(s: dict) -> str:
    que = s.get("subtipo") or s.get("clase_bien") or "Subasta"
    donde = s.get("localidad") or s.get("provincia")
    t = f"{que} en {donde.title() if donde else 'ubicación sin indicar'}"
    if s.get("provincia") and s.get("localidad") and s["provincia"].lower() not in s["localidad"].lower():
        t += f" ({s['provincia']})"
    if s.get("lotes", 1) > 1:
        t += f" · {s['lotes']} lotes"
    return t


def buscar_todas_espana(cache: dict, ahora: str) -> tuple[list, bool]:
    """
    Devuelve (subastas_activas, completo). `cache` es {id: subasta} de la ejecución anterior.
    `completo` es False si alguna búsqueda falló (en ese caso no se deben borrar las viejas).
    """
    session = requests.Session()
    session.headers.update(HEADERS)
    activas, completo = {}, True

    try:
        session.get(BUSQUEDA, timeout=30)
    except Exception as e:
        print(f"[Portal Subastas] No responde: {e}")
        return list(cache.values()), False

    for cod_estado, estado in ESTADOS.items():
        for cod_origen, origen in ORIGENES.items():
            lista, error = [], None
            for intento in range(3):  # el portal a veces devuelve la página vacía
                try:
                    lista, error = _buscar(session, cod_origen, cod_estado), None
                except Exception as e:
                    error = e
                if lista:
                    break
                time.sleep(2 + intento * 3)
            if error:
                print(f"[Portal Subastas] Error buscando {origen}/{estado}: {error}")
                completo = False
                continue
            print(f"[Portal Subastas] {origen} · {estado}: {len(lista)}")
            for r in lista:
                r.update({"origen": origen, "estado": estado})
                activas[r["id"]] = r
            time.sleep(PAUSA)

    inicio, leidas, resultado = time.time(), 0, []
    for id_sub, r in activas.items():
        previa = cache.get(id_sub)
        if previa and previa.get("url"):
            s = dict(previa)
            s.update({"estado": r["estado"], "origen": r["origen"], "autoridad": r["autoridad"]})
        else:
            if leidas >= MAX_FICHAS or time.time() - inicio > MAX_SEGUNDOS:
                continue  # se leerá en la próxima ejecución
            try:
                s = {**r, **_ficha(session, id_sub)}
                s["detectada_el"] = ahora
                leidas += 1
            except Exception as e:
                print(f"[Portal Subastas] No se pudo leer {id_sub}: {e}")
                continue
            time.sleep(PAUSA)
        s["plataforma"] = "Hacienda (AEAT)" if s["origen"] == "Hacienda (AEAT)" else f"BOE · {s['origen']}"
        s["titulo"] = _titulo(s)
        if not s.get("descripcion"):
            s["descripcion"] = r.get("resumen", "")
        s["direccion_completa"] = " - ".join(
            x for x in [s.get("direccion"), s.get("cp"), s.get("localidad"), s.get("provincia")] if x
        )
        resultado.append(s)

    print(f"[Portal Subastas] Activas: {len(activas)} | Fichas nuevas leídas: {leidas}")
    return resultado, completo
