"""Prueba de humo de la aplicacion completa.

`AppTest` ejecuta `app.py` como lo haria el servidor, pero sin navegador:
construye el arbol de widgets, corre las dos vistas y recoge cualquier
excepcion. Es lo unico que detecta un fallo de integracion -- una vista que
llama a un agregado con el nombre cambiado, un widget con una clave
repetida -- que ninguna prueba unitaria de `services` puede ver, porque
ninguna de ellas ejecuta Streamlit.

Lee los datos reales, asi que tarda unos segundos. Es el precio de probar
la aplicacion de verdad y no una maqueta de ella.

El API no hace falta: sin el, el indicador del menu se pone en rojo y las
dos paginas siguen dibujandose, que es justamente una de las cosas que
conviene comprobar.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from components import formulario

ESPERA = 120
# AppTest resuelve las rutas relativas contra el archivo que la llama, que
# aqui es `tests/`, no la raiz del repositorio.
APP = str(Path(__file__).resolve().parents[1] / "app.py")


def titulo(app: AppTest) -> str:
    """Devuelve el titulo de la pagina que se esta ensenando.

    El titulo va dentro de la cabecera de la pagina, que se dibuja con
    HTML propio y no con `st.title`: la aplicacion necesita titulo,
    subtitulo y pildoras de contexto en un solo bloque con su propia
    tipografia, y `st.title` solo da la primera linea.

    Args:
        app: La aplicacion ya ejecutada.

    Returns:
        El texto del `h1`, o una cadena vacia si no hay ninguno.
    """
    for elemento in app.get("html"):
        cuerpo = elemento.body
        if "<h1>" in cuerpo:
            return cuerpo.split("<h1>")[1].split("</h1>")[0]
    return ""


@pytest.fixture(scope="module")
def aplicacion() -> AppTest:
    """Ejecuta la aplicacion una vez y la deja lista para inspeccionar.

    Returns:
        La aplicacion ya ejecutada.
    """
    app = AppTest.from_file(APP, default_timeout=ESPERA)
    app.run()
    return app


def test_arranca_sin_excepciones(aplicacion):
    """La pagina inicial se dibuja entera."""
    assert not aplicacion.exception


def test_el_dashboard_es_la_pagina_inicial(aplicacion):
    """Se entra por la analitica, no por el formulario."""
    assert titulo(aplicacion) == "Ventas de 1C Company"


def test_el_dashboard_dibuja_los_cuatro_indicadores(aplicacion):
    """Los cuatro KPIs del inciso 2.d.iii estan presentes."""
    assert len(aplicacion.metric) == 4


def test_cada_indicador_lleva_su_propia_minigrafica(aplicacion):
    """Cuatro series distintas, no la misma curva repetida.

    Dos tarjetas con la misma curva debajo se leen como un error de la
    aplicacion, aunque las cifras de arriba sean correctas.
    """
    series = [tuple(m.proto.chart_data) for m in aplicacion.metric]
    assert all(series), "algun indicador se quedo sin minigrafica"
    assert len(set(series)) == len(series)


def test_el_dashboard_dibuja_las_cinco_graficas(aplicacion):
    """Las cinco graficas del inciso 2.d.iv estan presentes."""
    graficas = [
        e
        for e in aplicacion.get("arrow_vega_lite_chart")
        + aplicacion.get("plotly_chart")
    ]
    assert len(graficas) == 5


def test_el_dashboard_tiene_los_tres_filtros(aplicacion):
    """Dos multiselect y un deslizador de rango, en una fila."""
    assert len(aplicacion.multiselect) == 2
    assert len(aplicacion.select_slider) == 1


def test_el_menu_tiene_las_dos_paginas(aplicacion):
    """El menu lateral ensena las dos tarjetas del inciso 2.c."""
    claves = {b.key for b in aplicacion.sidebar.button}
    assert claves == {"ir_a_dashboard", "ir_a_prediccion"}


def test_se_puede_ir_a_prediccion_y_volver():
    """La navegacion funciona en los dos sentidos.

    Se usa una instancia propia y no la compartida porque esta prueba
    cambia de pagina, y dejar el estado movido afectaria a las demas.
    """
    app = AppTest.from_file(APP, default_timeout=ESPERA)
    app.run()

    app.sidebar.button(key="ir_a_prediccion").click().run()
    assert not app.exception
    assert titulo(app) == "Predicción de ventas"

    app.sidebar.button(key="ir_a_dashboard").click().run()
    assert not app.exception
    assert titulo(app) == "Ventas de 1C Company"


def test_la_pagina_de_prediccion_pide_tienda_y_producto():
    """El formulario tiene los dos controles que de verdad entran al modelo.

    Si alguien anadiese campos de precio o de rezago, esta cuenta subiria:
    son datos que el pipeline no recibe y que darian la falsa impresion de
    influir en el resultado.
    """
    app = AppTest.from_file(APP, default_timeout=ESPERA)
    app.run()
    app.sidebar.button(key="ir_a_prediccion").click().run()

    claves = {s.key for s in app.selectbox}
    assert {"una_tienda", "una_producto", "una_categoria"} <= claves
    assert not app.number_input


def test_la_matriz_se_controla_con_botones_mas_y_menos():
    """El inciso 2.f.iii pide botones + y -, no un deslizador.

    Se comprueba ademas que no se pueda bajar de 1 ni subir de 8: los dos
    limites se aplican deshabilitando el boton, asi que un limite mal
    puesto no daria error, solo dejaria pedir un lote imposible.
    """
    app = AppTest.from_file(APP, default_timeout=ESPERA)
    app.run()
    app.sidebar.button(key="ir_a_prediccion").click().run()

    assert not app.slider
    assert app.button(key="varias_menos") is not None
    assert app.button(key="varias_mas") is not None

    # AppTest se niega a pulsar un boton deshabilitado, igual que un
    # navegador, asi que el propio bucle demuestra donde esta el tope.
    for _ in range(10):
        if app.button(key="varias_mas").disabled:
            break
        app.button(key="varias_mas").click().run()
    assert app.session_state["varias_cuantos"] == 8

    for _ in range(10):
        if app.button(key="varias_menos").disabled:
            break
        app.button(key="varias_menos").click().run()
    assert app.session_state["varias_cuantos"] == 1


def test_el_formulario_arranca_en_una_combinacion_tipica():
    """No arranca en el primer elemento del catalogo (inciso 2.e.iii).

    El producto con el ID 0 es un DVD descatalogado cuyo nombre empieza
    por un signo de admiracion, que es lo que lo pone el primero de la
    lista. Arrancar ahi daria una prediccion de cero como primera
    impresion de la aplicacion.
    """
    app = AppTest.from_file(APP, default_timeout=ESPERA)
    app.run()
    app.sidebar.button(key="ir_a_prediccion").click().run()

    assert not app.selectbox(key="una_producto").value.endswith("(0)")
    assert app.selectbox(key="una_categoria").value == formulario.TODAS


def test_un_cero_por_ciento_no_lleva_flecha(aplicacion):
    """Sin filtros, la variacion es cero y no apunta a ninguna parte.

    Una flecha hacia arriba sobre un "0,0 %" dice que subio, y no subio:
    el total comparado consigo mismo no se desvia.
    """
    # En el protocolo la flecha es `direction`, y `NONE` (2) es la
    # ausencia de flecha.
    sin_flecha = 2
    con_delta = [m for m in aplicacion.metric if m.proto.delta]
    assert con_delta, "ningun indicador ensena variacion"
    for indicador in con_delta:
        if indicador.proto.delta.startswith("0,0"):
            assert indicador.proto.direction == sin_flecha


def test_ninguna_cifra_de_indicador_se_corta(aplicacion):
    """Los valores caben en su tarjeta sin puntos suspensivos.

    Streamlit corta con una elipsis lo que no cabe, que es el peor final
    posible para un numero. Por eso las cifras grandes van abreviadas.
    """
    for indicador in aplicacion.metric:
        assert len(indicador.proto.body) <= 14, indicador.proto.body


def test_la_textura_del_fondo_no_entra_debajo_de_los_datos(aplicacion):
    """La reticula se queda en el plano de la pagina.

    La paleta midio sus contrastes contra dos superficies exactas. Una
    textura por debajo de una serie cambiaria ese fondo punto por punto y
    la medicion dejaria de valer. El adorno se queda en el marco.
    """
    hojas = [e.body for e in aplicacion.get("html") if "<style>" in e.body]
    assert hojas, "no se inyecto la hoja de estilo"
    hoja = hojas[0]
    assert '[data-testid="stApp"]' in hoja
    # La textura se declara una sola vez, sobre el armazon de la
    # aplicacion, y nunca sobre un contenedor de grafica.
    assert hoja.count("linear-gradient(to right") == 1
    assert "stPlotlyChart" not in hoja


def test_el_formulario_deja_elegir_el_mes():
    """El inciso 2.e.i cuenta el mes entre las variables del formulario.

    Y es un control de verdad: el pipeline usa `date_block_num` para el
    calendario y para saber de que meses tomar los rezagos, asi que
    cambiarlo cambia la cifra.
    """
    app = AppTest.from_file(APP, default_timeout=ESPERA)
    app.run()
    app.sidebar.button(key="ir_a_prediccion").click().run()

    selector = app.selectbox(key="una_mes")
    assert selector is not None
    # Por omision, el unico mes sin datos observados.
    assert selector.value == "nov 2015"
    # No se ofrecen los tres primeros: sin tres meses previos, los
    # rezagos se construirian sobre ceros que son ausencia de dato.
    assert "ene 2013" not in selector.options
    assert "abr 2013" in selector.options


def test_la_matriz_lleva_el_mes_como_columna():
    """En la matriz el mes es una variable mas, una por par."""
    app = AppTest.from_file(APP, default_timeout=ESPERA)
    app.run()
    app.sidebar.button(key="ir_a_prediccion").click().run()

    editor = app.get("data_editor")[0]
    assert "Mes a predecir" in editor.value.columns
    assert set(editor.value["Mes a predecir"]) == {"nov 2015"}
