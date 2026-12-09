"""Datos sinteticos para las pruebas.

No se usan los archivos reales a proposito: son 8,5 MB y 1,6 millones de
filas, y una prueba que tarda en cargarlos deja de ejecutarse. Ademas, con
datos inventados se sabe cual es la respuesta correcta, que con los reales
habria que calcular con el mismo codigo que se esta probando.

El panel sintetico cubre dos tiendas, tres productos de dos categorias y
cinco meses repartidos en dos anos, que es lo minimo para que tengan
sentido la estacionalidad, el plegado y el filtro por rango.
"""

import pandas as pd
import pytest

from services import datos


@pytest.fixture
def panel() -> pd.DataFrame:
    """Panel mensual de juguete, con la categoria ya pegada.

    Returns:
        Un panel de ocho filas.
    """
    return pd.DataFrame(
        {
            "date_block_num": [0, 0, 1, 11, 12, 23, 23, 24],
            "shop_id": [1, 2, 1, 1, 2, 1, 2, 1],
            "item_id": [10, 20, 10, 30, 10, 20, 30, 10],
            "unidades": [5.0, 3.0, 7.0, 2.0, 4.0, 6.0, 1.0, 8.0],
            "ingresos": [
                500.0,
                300.0,
                700.0,
                200.0,
                400.0,
                600.0,
                100.0,
                800.0,
            ],
            "item_category_id": [1, 2, 1, 2, 1, 2, 2, 1],
        }
    )


@pytest.fixture
def tiendas() -> pd.DataFrame:
    """Catalogo de dos tiendas.

    Returns:
        El catalogo.
    """
    return pd.DataFrame(
        {
            "shop_id": [1, 2],
            "nombre_es": ["Moscu - CC Uno", "Kazan - CC Dos"],
            "ciudad": ["Moscu", "Kazan"],
            "tipo_local": ["Centro comercial", "Centro comercial"],
            "shop_id_canonico": [1, 2],
            "en_test": [True, True],
            "nombre_original": ["Москва 1", "Казань 2"],
        }
    )


@pytest.fixture
def categorias() -> pd.DataFrame:
    """Catalogo de dos categorias.

    Returns:
        El catalogo.
    """
    return pd.DataFrame(
        {
            "item_category_id": [1, 2],
            "nombre_es": ["Cine - DVD", "Videojuegos - PS4"],
            "grupo_es": ["Cine", "Videojuegos"],
            "nombre_original": ["Кино - DVD", "Игры - PS4"],
        }
    )


@pytest.fixture
def productos() -> pd.DataFrame:
    """Catalogo de tres productos.

    Returns:
        El catalogo.
    """
    return pd.DataFrame(
        {
            "item_id": [10, 20, 30],
            "nombre_original": [
                "Товар corto",
                "Un nombre de producto deliberadamente larguisimo para el "
                "recorte",
                "Otro",
            ],
            "item_category_id": [1, 2, 2],
        }
    )


@pytest.fixture
def meses() -> pd.DataFrame:
    """Catalogo de los 35 meses, igual que el real.

    Returns:
        El catalogo.
    """
    nombres = [
        "enero",
        "febrero",
        "marzo",
        "abril",
        "mayo",
        "junio",
        "julio",
        "agosto",
        "septiembre",
        "octubre",
        "noviembre",
        "diciembre",
    ]
    cortos = [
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
    ]
    filas = []
    for bloque in range(35):
        anio = 2013 + bloque // 12
        mes = bloque % 12 + 1
        filas.append(
            {
                "date_block_num": bloque,
                "anio": anio,
                "mes": mes,
                "nombre_mes": nombres[mes - 1],
                "etiqueta": f"{cortos[mes - 1]} {anio}",
            }
        )
    return pd.DataFrame(filas)


@pytest.fixture
def d(panel, tiendas, categorias, productos, meses) -> datos.Datos:
    """Las cinco tablas juntas, como las devuelve `datos.cargar`.

    Returns:
        Los datos de juguete.
    """
    return datos.Datos(panel, tiendas, categorias, productos, meses)
