"""Pagina de prediccion: una combinacion o un lote (incisos 2.e a 2.h).

Las dos pestanas llaman al mismo API y comparten el mismo tratamiento de
errores: un fallo del API se traduce a una frase que dice **que** paso y
**que hacer**, nunca a una traza. La traza no le sirve a quien mira la
pantalla, y el texto crudo de una excepcion de `requests` menciona
direcciones internas que no vienen al caso.
"""

import streamlit as st

from components import estilo, formulario
from core import config, estado
from services import api, datos

AYUDA = {
    api.ApiNoDisponible: (
        "Levanta el API con `make servir` en el repositorio "
        "`predict_future_sales_api` y vuelve a intentarlo."
    ),
    api.ApiTardoDemasiado: (
        "El API está tardando más de lo esperado. Si es la primera "
        "petición, puede estar cargando el modelo todavía."
    ),
    api.DatosRechazados: (
        "El API rechazó los datos enviados. El motivo está arriba, tal "
        "como lo describió el propio API."
    ),
    api.RespuestaInesperada: (
        "El API respondió algo que esta aplicación no sabe leer. Revisa "
        "que las dos partes estén en la misma versión."
    ),
}


def dibujar() -> None:
    """Dibuja la pagina completa."""
    d = estado.obtener_datos()

    estilo.hero(
        "Predicción de ventas",
        "Las predicciones las calcula el API, no esta aplicación. Aquí "
        "solo se arman las combinaciones y se enseña lo que devuelve, "
        "junto al histórico que permite juzgarlo. Noviembre de 2015 es la "
        "previsión; cualquier mes anterior es una comprobación contra lo "
        "que ocurrió de verdad.",
        [
            ("Mes por omisión", "nov 2015"),
            ("Endpoint", f"{config.URL_API}"),
            ("Máximo por lote", str(config.MAXIMO_DE_PARES)),
        ],
    )

    una, varias = st.tabs(
        [
            "Una combinación",
            f"Varias combinaciones (1 a {config.MAXIMO_DE_PARES})",
        ]
    )
    with una:
        _una(d)
    with varias:
        _varias(d)


def _una(d: datos.Datos) -> None:
    """Pestana de una sola combinacion.

    Args:
        d: Datos cargados.
    """
    cuerpo = formulario.una_combinacion(d)
    if cuerpo is None:
        return
    with st.spinner("Consultando el API..."):
        try:
            prediccion = api.predecir_una(
                config.URL_API, cuerpo, config.ESPERA_SEGUNDOS
            )
        except api.ErrorDeApi as error:
            _fallo(error)
            return
    mes = cuerpo["date_block_num"]
    historial = datos.historial_del_par(
        d.panel, cuerpo["shop_id"], cuerpo["item_id"], mes
    )
    meses = (
        d.meses.sort_values("date_block_num")["etiqueta"].head(mes).tolist()
    )
    formulario.modal_una(
        prediccion,
        _etiqueta(d, cuerpo),
        historial,
        meses,
        config.paleta(estado.tema()),
        datos.etiquetas_de_mes(d.meses).get(mes, str(mes)),
        datos.observado(d.panel, cuerpo["shop_id"], cuerpo["item_id"], mes),
    )


def _varias(d: datos.Datos) -> None:
    """Pestana del lote.

    Args:
        d: Datos cargados.
    """
    cuerpos = formulario.varias_combinaciones(d)
    if cuerpos is None:
        return
    with st.spinner(f"Consultando el API para {len(cuerpos)} pares..."):
        try:
            predicciones = api.predecir_varias(
                config.URL_API, cuerpos, config.ESPERA_SEGUNDOS
            )
        except api.ErrorDeApi as error:
            _fallo(error)
            return
    formulario.modal_varias(predicciones, [_etiqueta(d, c) for c in cuerpos])


def _etiqueta(d: datos.Datos, cuerpo: dict) -> str:
    """Describe un par en palabras, para ensenarlo junto al resultado.

    Args:
        d: Datos cargados.
        cuerpo: Cuerpo enviado al API.

    Returns:
        Un texto con el nombre de la tienda y del producto.
    """
    tienda = datos.etiqueta_de_tienda(d.tiendas).get(
        cuerpo["shop_id"], str(cuerpo["shop_id"])
    )
    producto = datos.etiqueta_de_producto(d.productos).get(
        cuerpo["item_id"], str(cuerpo["item_id"])
    )
    # El separador va como caracter, no como entidad HTML: esta
    # etiqueta se ensena tanto dentro de un st.html como en una celda
    # de tabla, y una celda no interpreta HTML.
    return f"{tienda} · {producto}"


def _fallo(error: api.ErrorDeApi) -> None:
    """Ensena un fallo del API en terminos de que hacer a continuacion.

    Args:
        error: El fallo traducido por `services.api`.
    """
    st.error(str(error), icon=":material/error:")
    consejo = AYUDA.get(type(error))
    if consejo:
        st.info(consejo, icon=":material/lightbulb:")
