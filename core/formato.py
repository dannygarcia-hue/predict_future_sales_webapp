"""Como se escriben los numeros en pantalla.

Vive aparte porque lo usan las vistas y los componentes, y porque un mismo
numero escrito de dos formas distintas en dos sitios de la misma pagina es
un defecto que nadie reporta pero todos notan.

Se usa el separador de miles con espacio fino y la coma decimal, que es la
convencion en espanol.
"""

MESES_ABREVIADOS = (
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
)


def _separar(texto: str) -> str:
    """Cambia los separadores anglosajones por los del espanol.

    Args:
        texto: Numero ya formateado con coma de miles y punto decimal.

    Returns:
        El mismo numero con punto de miles y coma decimal.
    """
    return texto.replace(",", "\u2009").replace(".", ",")


def entero(valor: float | None) -> str:
    """Formatea una cantidad sin decimales.

    Args:
        valor: Numero a escribir.

    Returns:
        El numero, o un guion si no hay dato.
    """
    if valor is None:
        return "—"
    return _separar(f"{valor:,.0f}")


def decimal(valor: float | None, cifras: int = 2) -> str:
    """Formatea una cantidad con decimales.

    Args:
        valor: Numero a escribir.
        cifras: Cuantos decimales.

    Returns:
        El numero, o un guion si no hay dato.
    """
    if valor is None:
        return "—"
    return _separar(f"{valor:,.{cifras}f}")


def moneda(valor: float | None) -> str:
    """Formatea un importe en rublos, la moneda de los datos.

    Args:
        valor: Importe.

    Returns:
        El importe con su simbolo, o un guion si no hay dato.
    """
    if valor is None:
        return "—"
    return f"{_separar(f'{valor:,.0f}')} \u20bd"


def porcentaje(valor: float | None, cifras: int = 1) -> str | None:
    """Formatea una variacion con su signo.

    Args:
        valor: Variacion en porcentaje.
        cifras: Cuantos decimales.

    Returns:
        El porcentaje con signo, o `None` si no hay dato, para que
        `st.metric` oculte la flecha en vez de ensenar un cero enganoso.
    """
    if valor is None:
        return None
    return f"{_separar(f'{valor:,.{cifras}f}')} %"


def compacto(valor: float | None, unidad: str = "") -> str:
    """Abrevia una cifra grande para que quepa en una tarjeta.

    Una tarjeta de indicador tiene un cuarto del ancho de la pagina y la
    cifra va a tamano de figura: diez digitos no caben, y lo que hace
    Streamlit cuando no caben es cortarlos con puntos suspensivos, que es
    el peor final posible para un numero.

    Se usa un solo sufijo, **M de millones**, y por debajo del millon el
    numero entero. Nada de escalas con dos letras: "MM" significa millones
    en unos paises y miles de millones en otros, y una cifra que se puede
    leer de dos formas no es una cifra.

    Args:
        valor: La cifra.
        unidad: Sufijo que va despues, por ejemplo el simbolo de la moneda.

    Returns:
        El numero abreviado, o un guion si no hay dato.
    """
    if valor is None:
        return "—"
    cola = f" {unidad}" if unidad else ""
    if abs(valor) < 1_000_000:
        return f"{entero(valor)}{cola}"
    millones = valor / 1_000_000
    if abs(millones) >= 1000:
        return f"{entero(millones)} M{cola}"
    return f"{decimal(millones, 1)} M{cola}"


def moneda_compacta(valor: float | None) -> str:
    """Abrevia un importe en rublos.

    Args:
        valor: Importe.

    Returns:
        El importe abreviado con su simbolo, o un guion si no hay dato.
    """
    return compacto(valor, "\u20bd")
