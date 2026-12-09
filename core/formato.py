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
