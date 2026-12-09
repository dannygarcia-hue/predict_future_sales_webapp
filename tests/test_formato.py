"""Pruebas del formato de numeros.

Son cortas pero valen la pena: un `None` convertido en `0` en una de estas
funciones ensena un cero donde no hay dato, y eso es un dato inventado en
la cara del usuario.
"""

import pytest

from core import formato


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (0, "0"),
        (1234, "1\u2009234"),
        (1234567, "1\u2009234\u2009567"),
        (1234.6, "1\u2009235"),
        (None, "—"),
    ],
)
def test_entero(entrada, esperado):
    """El separador de miles es el del espanol y el vacio es un guion."""
    assert formato.entero(entrada) == esperado


def test_decimal_usa_coma():
    """La coma decimal es la convencion en espanol."""
    assert formato.decimal(1234.56) == "1\u2009234,56"


def test_moneda_lleva_el_simbolo_del_rublo():
    """Los importes del dataset estan en rublos, no en dolares."""
    assert formato.moneda(1000).endswith("\u20bd")


def test_porcentaje_lleva_signo():
    """Una caida se distingue de una subida sin mirar el color."""
    assert formato.porcentaje(-12.345).startswith("-12,3")


def test_porcentaje_vacio_es_none():
    """Un `None` oculta la flecha de `st.metric` en vez de ensenar 0 %.

    Devolver la cadena "0 %" diria que no hubo variacion, que no es lo
    mismo que no poder calcularla.
    """
    assert formato.porcentaje(None) is None


def test_ninguno_de_los_formatos_inventa_un_cero():
    """Sin dato, todos escriben un guion."""
    assert formato.entero(None) == formato.decimal(None) == "—"
    assert formato.moneda(None) == "—"


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (0, "0"),
        (999_999, "999\u2009999"),
        (3_648_206, "3,6 M"),
        (3_398_926_453, "3\u2009399 M"),
        (None, "—"),
    ],
)
def test_compacto(entrada, esperado):
    """Una cifra grande se abrevia para que quepa en una tarjeta."""
    assert formato.compacto(entrada) == esperado


def test_compacto_usa_un_solo_sufijo():
    """Nunca aparece una escala de dos letras.

    "MM" significa millones en unos paises y miles de millones en otros,
    y una cifra que se puede leer de dos formas no es una cifra.
    """
    for valor in (1e6, 1e9, 1e12):
        assert "MM" not in formato.compacto(valor)


def test_moneda_compacta_lleva_el_simbolo():
    """El importe abreviado sigue diciendo en que moneda esta."""
    assert formato.moneda_compacta(3_398_926_453) == "3\u2009399 M \u20bd"
