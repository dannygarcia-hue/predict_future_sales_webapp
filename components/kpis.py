"""La fila de cuatro indicadores del dashboard (inciso 2.d.iii).

Cada tarjeta sigue el contrato de una figura estadistica: rotulo, cifra,
variacion con su referencia dicha en palabras, y una minigrafica de la
serie que hay detras. La minigrafica no adorna: una cifra sola no dice si
llego ahi subiendo o bajando, y esa es casi siempre la pregunta siguiente.

La variacion se dibuja con el `delta` nativo de `st.metric`: la flecha y el
color los pone Streamlit segun el tema, asi que siguen siendo legibles en
claro y en oscuro sin fijar ningun color a mano.
"""

import streamlit as st

from core import formato

_ESCRITORES = {
    "entero": formato.entero,
    "moneda": formato.moneda,
    "texto": str,
}


def dibujar(indicadores: list[dict]) -> None:
    """Dibuja los indicadores en una sola fila.

    Args:
        indicadores: Salida de `datos.kpis`.
    """
    columnas = st.columns(len(indicadores), gap="medium")
    for columna, indicador in zip(columnas, indicadores, strict=True):
        escribir = _ESCRITORES[indicador["formato"]]
        with columna:
            st.metric(
                label=indicador["titulo"],
                value=escribir(indicador["valor"]),
                delta=formato.porcentaje(indicador["delta"]),
                delta_description=indicador["nota"],
                icon=indicador["icono"],
                chart_data=indicador["serie"] or None,
                chart_type="area",
                border=True,
                height="stretch",
            )
