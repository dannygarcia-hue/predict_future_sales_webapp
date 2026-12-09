"""El menu lateral de dos tarjetas (inciso 2.c).

Se construye a mano en vez de con `st.navigation` porque el enunciado pide
tarjetas con icono, nombre y una frase descriptiva, y la navegacion nativa
solo admite icono y nombre.
"""

import streamlit as st

from core import config

CLAVE = "pagina_activa"


def pagina_activa() -> str:
    """Devuelve la pagina seleccionada, por defecto la primera.

    Returns:
        La clave de la pagina.
    """
    return st.session_state.get(CLAVE, config.PAGINAS[0]["clave"])


def dibujar(api_viva: bool) -> str:
    """Dibuja el menu y devuelve la pagina elegida.

    Args:
        api_viva: Si el API responde, para el indicador de estado.

    Returns:
        La clave de la pagina activa despues de dibujar el menu.
    """
    activa = pagina_activa()
    with st.sidebar:
        st.markdown(f"### {config.TITULO}")
        st.caption(config.SUBTITULO)
        st.divider()
        for pagina in config.PAGINAS:
            es_activa = pagina["clave"] == activa
            with st.container(border=True):
                st.markdown(f"**{pagina['nombre']}**")
                st.caption(pagina["frase"])
                st.button(
                    "Ver" if not es_activa else "Estas aqui",
                    key=f"ir_a_{pagina['clave']}",
                    icon=pagina["icono"],
                    type="primary" if es_activa else "secondary",
                    disabled=es_activa,
                    width="stretch",
                    on_click=_ir_a,
                    args=(pagina["clave"],),
                )
        st.divider()
        estado(api_viva)
    return pagina_activa()


def estado(api_viva: bool) -> None:
    """Ensena si el API esta disponible y donde se esta buscando.

    Se ensena siempre, no solo cuando falla: que el usuario sepa a que
    direccion se esta llamando ahorra la mitad de las confusiones cuando la
    prediccion no responde.

    Args:
        api_viva: Si el API responde.
    """
    if api_viva:
        st.success("API disponible", icon=":material/check_circle:")
    else:
        st.error("API sin responder", icon=":material/error:")
    st.caption(f"`{config.URL_API}`")


def _ir_a(clave: str) -> None:
    """Cambia la pagina activa.

    Args:
        clave: Pagina a la que ir.
    """
    st.session_state[CLAVE] = clave
