"""Carga, cache y tema activo: lo unico que habla con Streamlit aqui.

Separar esto de `services` tiene un motivo practico: `services` no importa
Streamlit, asi que se puede probar y ejecutar sin servidor. El cache es lo
que obliga a tocar Streamlit, y vive aqui.

Dos caches distintos, a proposito:

- `st.cache_resource` para las tablas. Devuelve **el mismo objeto** a todas
  las sesiones; con un panel de 1.6 millones de filas, `cache_data` haria
  una copia en cada acceso y eso solo seria tiempo perdido. Nada muta esas
  tablas, asi que compartirlas es seguro.
- `st.cache_data` para los agregados, con la seleccion de filtros como
  clave. Si se le pasaran los DataFrame como argumento habria que
  calcularles un hash de 1.6 millones de filas en cada interaccion, que es
  mas caro que la propia agregacion; asi la clave son tres tuplas cortas.
"""

import streamlit as st

from core import config
from services import datos


@st.cache_resource(show_spinner="Cargando los datos...")
def obtener_datos() -> datos.Datos:
    """Lee los datos una sola vez por proceso.

    Returns:
        Las tablas cargadas.
    """
    return datos.cargar(config.CARPETA_DATOS)


@st.cache_data(show_spinner=False)
def agregados(
    tiendas: tuple[int, ...],
    categorias: tuple[int, ...],
    meses: tuple[int, int],
) -> dict:
    """Calcula todo lo que el dashboard dibuja, para una seleccion dada.

    Se calcula de una vez en lugar de grafica por grafica para que el
    filtrado del panel ocurra una sola vez por interaccion.

    Args:
        tiendas: `shop_id` seleccionados; tupla vacia es todas.
        categorias: `item_category_id` seleccionados; vacia es todas.
        meses: Rango inclusivo de `date_block_num`.

    Returns:
        Los indicadores, las cinco series de las graficas y la tabla.
    """
    d = obtener_datos()
    filtrado = datos.filtrar(d.panel, list(tiendas), list(categorias), meses)
    tope = config.TOPE_DE_BARRAS
    return {
        "vacio": bool(filtrado.empty),
        "filas": len(filtrado),
        "meses": int(filtrado["date_block_num"].nunique()),
        "kpis": datos.kpis(filtrado, d.panel, d.tiendas),
        "por_mes": datos.por_mes(filtrado, d.meses),
        "por_tienda": datos.por_tienda(filtrado, d.tiendas, tope),
        "por_categoria": datos.por_categoria(filtrado, d.categorias, tope),
        "top_productos": datos.top_productos(filtrado, d.productos, tope),
        "mapa_de_calor": datos.mapa_de_calor(
            filtrado, d.categorias, d.meses, tope
        ),
        "estacionalidad": datos.estacionalidad(filtrado, d.meses),
        "detalle": datos.tabla_de_detalle(
            filtrado, d.tiendas, d.categorias, d.meses
        ),
    }


def tema() -> str:
    """Devuelve el tema activo del navegador.

    Las graficas de Plotly no heredan el tema de Streamlit, asi que hay que
    preguntarselo y pasarselo. Si la version de Streamlit no expone el
    contexto, se asume claro: es el defecto del navegador y fallar hacia el
    tema mas probable es mejor que fallar hacia una pagina ilegible.

    Returns:
        `claro` u `oscuro`.
    """
    try:
        tipo = st.context.theme.type
    except AttributeError:
        return "claro"
    return "oscuro" if tipo == "dark" else "claro"
