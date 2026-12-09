"""Los tres filtros del dashboard, en una sola fila (inciso 2.d.ii).

Van arriba de las graficas y no en la barra lateral: la barra lateral ya es
el menu, y un filtro separado de lo que filtra obliga a mirar en dos sitios
para entender una cifra.
"""

import pandas as pd
import streamlit as st

Seleccion = tuple[list[int], list[int], tuple[int, int]]


def dibujar(
    tiendas: pd.DataFrame, categorias: pd.DataFrame, meses: pd.DataFrame
) -> Seleccion:
    """Dibuja los filtros y devuelve lo seleccionado.

    Los multiselect vacios significan "todas". Es deliberado: obligar a
    marcar las 60 tiendas para ver el total seria absurdo, y un estado
    vacio que no filtra nada es mas facil de entender que uno que no
    devuelve nada.

    Args:
        tiendas: Catalogo de tiendas.
        categorias: Catalogo de categorias.
        meses: Catalogo de meses.

    Returns:
        Las tiendas, las categorias y el rango de meses elegidos.
    """
    nombre_tienda = dict(
        zip(tiendas["nombre_es"], tiendas["shop_id"], strict=False)
    )
    nombre_categoria = dict(
        zip(
            categorias["nombre_es"],
            categorias["item_category_id"],
            strict=False,
        )
    )
    etiquetas = meses.sort_values("date_block_num")["etiqueta"].tolist()
    bloque = dict(
        zip(meses["etiqueta"], meses["date_block_num"], strict=False)
    )

    izquierda, centro, derecha = st.columns(3, gap="medium")
    elegidas = izquierda.multiselect(
        "Tiendas",
        options=sorted(nombre_tienda),
        placeholder="Todas las tiendas",
        help="Sin seleccion se incluyen las 60 tiendas.",
    )
    elegidas_cat = centro.multiselect(
        "Categorias",
        options=sorted(nombre_categoria),
        placeholder="Todas las categorias",
        help="Sin seleccion se incluyen las 84 categorias.",
    )
    desde, hasta = derecha.select_slider(
        "Periodo",
        options=etiquetas,
        value=(etiquetas[0], etiquetas[-1]),
        help="Rango de meses, inclusivo en los dos extremos.",
    )

    return (
        [nombre_tienda[n] for n in elegidas],
        [nombre_categoria[n] for n in elegidas_cat],
        (bloque[desde], bloque[hasta]),
    )
