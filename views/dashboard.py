"""Pagina de analitica: filtros, indicadores, cinco graficas y tabla.

Corresponde al inciso 2.d del enunciado.

Cada grafica vive en su propia tarjeta, con un encabezado que dice que se
esta viendo y una linea que dice como leerlo. El titulo **no** va dentro de
la figura: asi todas las tarjetas comparten tipografia y distancia al
contenido, cosa que Plotly no puede garantizar porque dibuja su titulo con
sus propias reglas.
"""

from contextlib import contextmanager

import streamlit as st

from components import estilo, filtros, graficas, kpis
from core import config, estado, formato

# Plotly recibe nuestra paleta ya aplicada; `theme=None` evita que
# Streamlit la sobrescriba con la suya.
GRAFICA = {
    "theme": None,
    "width": "stretch",
    "config": {
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "select2d",
            "lasso2d",
            "autoScale2d",
            "toggleSpikelines",
            "hoverClosestCartesian",
            "hoverCompareCartesian",
        ],
    },
}


@contextmanager
def tarjeta(titulo: str, subtitulo: str):
    """Tarjeta con encabezado para una grafica.

    Args:
        titulo: Que se esta viendo.
        subtitulo: Como leerlo, en una frase.

    Yields:
        El contenedor, para dibujar dentro.
    """
    with st.container(border=True) as caja:
        estilo.encabezado(titulo, subtitulo)
        yield caja


def dibujar() -> None:
    """Dibuja la pagina completa."""
    d = estado.obtener_datos()
    color = config.paleta(estado.tema())

    estilo.hero(
        "Ventas de 1C Company",
        "Treinta y cuatro meses observados, de enero de 2013 a octubre de "
        "2015. Los filtros de abajo afectan a todo lo que sigue: "
        "indicadores, graficas y tabla.",
        [
            ("Tiendas", "60"),
            ("Productos", formato.entero(len(d.productos))),
            ("Categorias", "84"),
            ("Registros", formato.entero(len(d.panel))),
        ],
    )

    with st.container(border=True):
        tiendas, categorias, meses = filtros.dibujar(
            d.tiendas, d.categorias, d.meses
        )
    agregado = estado.agregados(tuple(tiendas), tuple(categorias), meses)

    if agregado["vacio"]:
        st.warning(
            "Ninguna venta cumple los filtros elegidos. Prueba a ampliar "
            "el periodo o a quitar alguna categoria.",
            icon=":material/filter_alt_off:",
        )
        return

    estilo.seccion("Resumen")
    kpis.dibujar(agregado["kpis"])
    kpis.nota(agregado["meses"], agregado["filas"])

    estilo.seccion("Evolucion en el tiempo")
    with tarjeta(
        "Evolucion mensual",
        "Unidades e ingresos en paneles separados, nunca sobre un doble "
        "eje: sus escalas no son comparables y el cruce de dos lineas "
        "asi no significaria nada.",
    ):
        st.plotly_chart(
            graficas.evolucion_mensual(agregado["por_mes"], color), **GRAFICA
        )

    with tarjeta(
        "Estacionalidad",
        "Promedio de cada mes del ano sobre los anos disponibles, no la "
        "suma: responde cuanto vende un diciembre, no cuanto vendieron "
        "todos los diciembres juntos.",
    ):
        st.plotly_chart(
            graficas.estacionalidad(agregado["estacionalidad"], color),
            **GRAFICA,
        )

    estilo.seccion("Donde y que se vende")
    with tarjeta(
        "Ventas por tienda",
        "Las quince primeras; el resto se agrupa en una barra gris al "
        "final, que no es una tienda y por eso no lleva su color.",
    ):
        st.plotly_chart(
            graficas.ventas_por_tienda(agregado["por_tienda"], color),
            **GRAFICA,
        )

    with tarjeta(
        "Categorias y productos",
        "La misma pregunta a dos niveles de detalle. Los nombres de "
        "producto estan en ruso, como en los datos originales, con su ID "
        "al lado.",
    ):
        st.plotly_chart(
            graficas.categorias_y_productos(
                agregado["por_categoria"], agregado["top_productos"], color
            ),
            **GRAFICA,
        )

    with tarjeta(
        "Estacionalidad por categoria",
        "Cada fila esta normalizada a su propio mejor mes, asi que el "
        "color dice *cuando* vende cada categoria, no cuanto. Para el "
        "cuanto esta la grafica de barras de arriba.",
    ):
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

    estilo.seccion("Datos")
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
    with st.expander(titulo, icon=":material/table_chart:"):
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
