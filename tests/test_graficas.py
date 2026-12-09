"""Pruebas de las graficas.

Una prueba no puede decir si una grafica se ve bien; para eso estan las
imagenes que exporta `make figuras`. Lo que si puede comprobar es que no
se reintroduzca ninguno de los defectos que ya se encontraron mirandolas:
el doble eje Y, la fila agrupada tratada como una tienda mas, y la escala
de color que se reajusta sola entre capturas.

Que `components.graficas` no importe Streamlit es lo que hace posible
ejecutar esto sin servidor, y la primera prueba lo deja fijado.
"""

import plotly.graph_objects as go
import pytest

from components import graficas
from core import config
from services import datos

TEMAS = ["claro", "oscuro"]


def test_las_graficas_no_dependen_de_streamlit():
    """El modulo se puede importar y usar sin servidor.

    No es una formalidad: si alguien mete un `st.something` aqui, dejan de
    poder exportarse las imagenes de revision y la unica forma de ver una
    grafica vuelve a ser levantar la aplicacion.
    """
    import components.graficas as modulo

    assert "streamlit" not in dir(modulo)


@pytest.mark.parametrize("tema", TEMAS)
def test_evolucion_usa_dos_paneles_y_no_dos_ejes(panel, meses, tema):
    """Unidades e ingresos van en paneles separados.

    Es el error de grafica mas comun que existe y el enunciado lo prohibe
    expresamente: dos escalas distintas en un mismo eje hacen que el cruce
    de las dos lineas parezca significar algo cuando no significa nada.
    """
    fig = graficas.evolucion_mensual(
        datos.por_mes(panel, meses), config.paleta(tema)
    )
    ejes = [k for k in fig.layout if k.startswith("yaxis")]
    assert len(ejes) == 2
    for nombre in ejes:
        assert fig.layout[nombre].overlaying is None


@pytest.mark.parametrize("tema", TEMAS)
def test_la_fila_agrupada_va_abajo_y_apagada(panel, tiendas, tema):
    """`Otras tiendas` no se pinta como si fuese la tienda que mas vende."""
    color = config.paleta(tema)
    serie = datos.por_tienda(panel, tiendas, tope=1)
    fig = graficas.ventas_por_tienda(serie, color)
    etiquetas = list(fig.data[0].y)
    colores = list(fig.data[0].marker.color)
    assert "Otras" in etiquetas[0]
    assert colores[0] == color["eje"]
    assert colores[1] == color["serie_1"]


@pytest.mark.parametrize("tema", TEMAS)
def test_las_barras_reales_van_de_menor_a_mayor(panel, tiendas, tema):
    """Sin la agrupada, el orden sigue siendo por magnitud."""
    serie = datos.por_tienda(panel, tiendas, tope=10)
    fig = graficas.ventas_por_tienda(serie, config.paleta(tema))
    valores = list(fig.data[0].x)
    assert valores == sorted(valores)


@pytest.mark.parametrize("tema", TEMAS)
def test_el_mapa_de_calor_fija_su_escala(panel, categorias, meses, tema):
    """El rango de color no se reajusta solo entre un filtro y otro.

    Si lo hiciera, dos capturas de la misma pagina con filtros distintos no
    se podrian comparar aunque los colores pareciesen decir que si.
    """
    tabla = datos.mapa_de_calor(panel, categorias, meses, tope=10)
    fig = graficas.mapa_de_calor(tabla, config.paleta(tema))
    assert fig.data[0].zmin == 0
    assert fig.data[0].zmax == 100


@pytest.mark.parametrize("tema", TEMAS)
def test_el_mapa_de_calor_usa_un_solo_tono(panel, categorias, meses, tema):
    """La escala secuencial es de un color, nunca un arcoiris."""
    tabla = datos.mapa_de_calor(panel, categorias, meses, tope=10)
    fig = graficas.mapa_de_calor(tabla, config.paleta(tema))
    tonos = [t[1] for t in fig.data[0].colorscale]
    assert tonos == config.paleta(tema)["rampa"]


@pytest.mark.parametrize("tema", TEMAS)
def test_todas_las_graficas_se_construyen(panel, d, tema):
    """Las cinco se construyen con datos reales en los dos temas."""
    color = config.paleta(tema)
    tope = config.TOPE_DE_BARRAS
    figuras = [
        graficas.evolucion_mensual(datos.por_mes(panel, d.meses), color),
        graficas.ventas_por_tienda(
            datos.por_tienda(panel, d.tiendas, tope), color
        ),
        graficas.categorias_y_productos(
            datos.por_categoria(panel, d.categorias, tope),
            datos.top_productos(panel, d.productos, tope),
            color,
        ),
        graficas.mapa_de_calor(
            datos.mapa_de_calor(panel, d.categorias, d.meses, tope), color
        ),
        graficas.estacionalidad(datos.estacionalidad(panel, d.meses), color),
    ]
    assert all(isinstance(f, go.Figure) for f in figuras)


@pytest.mark.parametrize("tema", TEMAS)
def test_las_graficas_se_pintan_sobre_la_superficie_del_tema(
    panel, meses, tema
):
    """El fondo de la figura es el del tema, no el blanco de Plotly.

    En oscuro, una figura con fondo blanco es un rectangulo que deslumbra
    en medio de la pagina.
    """
    color = config.paleta(tema)
    fig = graficas.evolucion_mensual(datos.por_mes(panel, meses), color)
    assert fig.layout.paper_bgcolor == color["superficie"]
    assert fig.layout.plot_bgcolor == color["superficie"]


@pytest.mark.parametrize("tema", TEMAS)
def test_ninguna_grafica_lleva_leyenda(panel, meses, tema):
    """Con una serie por panel, el titulo ya la nombra."""
    fig = graficas.evolucion_mensual(
        datos.por_mes(panel, meses), config.paleta(tema)
    )
    assert fig.layout.showlegend is False
