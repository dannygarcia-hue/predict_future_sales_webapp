"""La fila de cuatro indicadores del dashboard (inciso 2.d.iii)."""

import streamlit as st

from core import formato

_ESCRITORES = {
    "entero": formato.entero,
    "moneda": formato.moneda,
    "texto": str,
}


def dibujar(indicadores: list[dict]) -> None:
    """Dibuja los indicadores en una sola fila.

    La variacion se ensena como `delta` nativo de `st.metric`: la flecha y
    el color los pone Streamlit segun el tema, asi que siguen siendo
    legibles en claro y en oscuro sin fijar ningun color a mano.

    Args:
        indicadores: Salida de `datos.kpis`.
    """
    columnas = st.columns(len(indicadores), gap="medium")
    for columna, indicador in zip(columnas, indicadores, strict=True):
        escribir = _ESCRITORES[indicador["formato"]]
        with columna, st.container(border=True):
            st.metric(
                label=indicador["titulo"],
                value=escribir(indicador["valor"]),
                delta=formato.porcentaje(indicador["delta"]),
                help=indicador.get("ayuda"),
            )
    st.caption(
        "La variacion compara el subconjunto filtrado con el total "
        "historico, no con el mes anterior."
    )
