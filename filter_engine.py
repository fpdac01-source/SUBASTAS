import unicodedata


def normalizar(texto: str) -> str:
    if not texto:
        return ""
    texto = texto.lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def evaluar_inmueble(subasta: dict, config: dict) -> tuple[bool, list, list]:
    """
    Comprueba si la subasta coincide con:
      1. Tipo de inmueble (casa, vivienda, trastero, garaje, etc.)
      2. Lugar o dirección exacta (provincia, municipio, barrio, calle, avenida...)
      3. Rango de precio y sin palabras excluidas.
    """
    texto_completo = normalizar(
        f"{subasta.get('titulo', '')} {subasta.get('descripcion', '')} "
        f"{subasta.get('direccion', '')} {subasta.get('localidad', '')} {subasta.get('provincia', '')}"
    )

    excluidas = [normalizar(w) for w in config.get("palabras_excluidas", []) if w.strip()]
    for ex in excluidas:
        if ex in texto_completo:
            return False, [], []

    precio = subasta.get("precio")
    p_max = config.get("precio_max")
    p_min = config.get("precio_min", 0)
    if precio is not None:
        if p_max and p_max > 0 and precio > p_max:
            return False, [], []
        if p_min and precio < p_min:
            return False, [], []

    tipos = [t.strip() for t in config.get("tipos_inmueble", []) if t.strip()]
    tipos_coincidentes = []
    if tipos:
        for t in tipos:
            if normalizar(t) in texto_completo:
                tipos_coincidentes.append(t)
        if not tipos_coincidentes:
            return False, [], []

    lugares = [l.strip() for l in config.get("lugares_y_direcciones", []) if l.strip()]
    lugares_coincidentes = []
    if lugares:
        for l in lugares:
            if normalizar(l) in texto_completo:
                lugares_coincidentes.append(l)
        if not lugares_coincidentes:
            return False, [], []

    return True, tipos_coincidentes, lugares_coincidentes
