"""Pagina de analitica: filtros, indicadores, cinco graficas y tabla.

Corresponde al inciso 2.d del enunciado.
"""

import streamlit as st

from components import filtros, graficas, kpis
from core import config, estado, formato

# Plotly recibe nuestra paleta ya aplicada; `theme=None` evita que
# Streamlit la sobrescriba con la suya.
GRAFICA = {"theme": None, "config": {"displaylogo": False}, "width": "stretch"}


def dibujar() -> None:
    """Dibuja la pagina completa."""
    d = estado.obtener_datos()
    color = config.paleta(estado.tema())

    st.title("Dashboard de ventas")
    st.caption(
        "1C Company — 60 tiendas, 22 170 productos, 34 meses observados "
        "(enero de 2013 a octubre de 2015)."
    )

    tiendas, categorias, meses = filtros.dibujar(
        d.tiendas, d.categorias, d.meses
    )
    agregado = estado.agregados(tuple(tiendas), tuple(categorias), meses)

    if agregado["vacio"]:
        st.warning(
            "Ninguna venta cumple los filtros elegidos. Prueba a ampliar el "
            "periodo o a quitar alguna categoria.",
            icon=":material/filter_alt_off:",
        )
        return

    st.divider()
    kpis.dibujar(agregado["kpis"])
    st.divider()

    st.plotly_chart(
        graficas.evolucion_mensual(agregado["por_mes"], color), **GRAFICA
    )
    st.plotly_chart(
        graficas.ventas_por_tienda(agregado["por_tienda"], color), **GRAFICA
    )
    st.plotly_chart(
        graficas.categorias_y_productos(
            agregado["por_categoria"], agregado["top_productos"], color
        ),
        **GRAFICA,
    )
    if agregado["mapa_de_calor"].empty:
        st.plotly_chart(
            graficas.sin_datos(
                color, "No hay suficientes meses para el mapa de calor"
            ),
            **GRAFICA,
        )
    else:
        st.plotly_chart(
            graficas.mapa_de_calor(agregado["mapa_de_calor"], color),
            **GRAFICA,
        )
    st.plotly_chart(
        graficas.estacionalidad(agregado["estacionalidad"], color), **GRAFICA
    )

    detalle(agregado)


def detalle(agregado: dict) -> None:
    """Tabla desplegable con las filas de mayor venta (inciso 2.d.v).

    Va plegada: son miles de filas y la pagina trata de leer tendencias,
    no valores exactos. Quien necesita el numero exacto la abre.

    Args:
        agregado: Salida de `estado.agregados`.
    """
    tabla = agregado["detalle"]
    titulo = (
        f"Ver el detalle ({formato.entero(len(tabla))} de "
        f"{formato.entero(agregado['filas'])} filas)"
    )
    with st.expander(titulo):
        st.dataframe(
            tabla,
            width="stretch",
            hide_index=True,
            height=420,
            column_config={
                "Unidades": st.column_config.NumberColumn(format="%.0f"),
                "Ingresos": st.column_config.NumberColumn(format="%.2f"),
            },
        )
        st.caption(
            "Se ensenan las filas de mayor venta, hasta 2 000. La "
            "descarga de la tabla completa esta en el menu de la esquina "
            "superior derecha de la propia tabla."
        )
