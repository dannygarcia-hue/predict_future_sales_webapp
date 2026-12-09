"""Punto de entrada de la aplicacion.

Se ejecuta con `streamlit run app.py`.

Solo hace tres cosas: configurar la pagina, dibujar el menu y despachar a
la vista activa. Toda la logica esta en `services`, el estado y el cache en
`core.estado` y la interfaz en `components` y `views`. Es la estructura por
capas que pide el inciso 2.b, y el motivo practico es que `services` no
importa Streamlit: se puede probar sin servidor.
"""

import streamlit as st

from components import estilo, menu
from core import config, estado
from services import api
from views import dashboard, prediccion

VISTAS = {
    "dashboard": dashboard.dibujar,
    "prediccion": prediccion.dibujar,
}


def principal() -> None:
    """Configura la pagina y dibuja la vista activa."""
    st.set_page_config(
        page_title=config.TITULO,
        page_icon=":material/analytics:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    estilo.aplicar(estado.tema())
    activa = menu.dibujar(_api_viva())
    VISTAS[activa]()


@st.cache_data(ttl=10, show_spinner=False)
def _api_viva() -> bool:
    """Comprueba si el API responde, sin preguntar en cada rerun.

    Streamlit vuelve a ejecutar el script entero ante cualquier
    interaccion. Sin cache, mover un filtro del dashboard dispararia una
    peticion de salud al API, que no tiene nada que ver con lo que se pidio.
    Diez segundos es poco como para no notarse y suficiente para que
    arrancar el API se refleje solo.

    Returns:
        Si el API responde y tiene el modelo cargado.
    """
    return api.esta_vivo(config.URL_API)


if __name__ == "__main__":
    principal()
