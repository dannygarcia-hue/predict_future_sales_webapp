"""La fila de indicadores del dashboard (inciso 2.d.iii).

Son cinco: los cuatro que enumera el inciso y el precio medio, que es un
anadido nuestro.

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
    "moneda_compacta": formato.moneda_compacta,
    "compacto": formato.compacto,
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
        delta = indicador["delta"]
        # Una flecha hacia arriba sobre un "0,0 %" dice que subio, y no
        # subio: sin filtros, el total comparado consigo mismo no se
        # desvia. Se ensena la cifra sin flecha.
        sin_cambio = delta is not None and abs(delta) < 0.05
        with columna:
            st.metric(
                label=indicador["titulo"],
                value=escribir(indicador["valor"]),
                delta=formato.porcentaje(delta),
                delta_arrow="off" if sin_cambio else "auto",
                delta_description=indicador["nota"],
                icon=indicador["icono"],
                help=indicador.get("ayuda"),
                chart_data=indicador["serie"] or None,
                chart_type="area",
                border=True,
                height="stretch",
            )


def nota(meses: int, filas: int) -> None:
    """Explica, debajo de la fila, contra que se compara la variacion.

    Sin esta linea, un "0,0 %" en todas las tarjetas parece un fallo. Es
    lo correcto cuando no hay filtros puestos -- el total comparado
    consigo mismo no se desvia -- pero eso hay que decirlo.

    Args:
        meses: Cuantos meses distintos entran en el filtro.
        filas: Cuantas filas del panel entran en el filtro.
    """
    # El separador de miles se aplica **solo al numero**. Aplicarlo
    # a la frase entera, que es lo que se hacia antes, se llevaba
    # por delante todas sus comas: "con el total historico no con
    # el mes anterior".
    st.caption(
        f"{meses} meses y {formato.entero(filas)} registros en el "
        "filtro. La variación compara el subconjunto filtrado con "
        "el total histórico, no con el mes anterior: sin filtros "
        "puestos es cero por definición."
    )
