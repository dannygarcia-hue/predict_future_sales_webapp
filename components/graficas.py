"""Las cinco graficas del dashboard.

No importa Streamlit: el tema entra como dato y la figura sale como valor.
Asi se pueden construir y exportar a imagen fuera del servidor, que es la
unica forma de comprobar que de verdad se leen bien.

Reglas que siguen las cinco, y que no son de estilo:

- **Ningun doble eje Y.** Dos medidas de escalas distintas van en dos
  paneles, nunca compartiendo eje. Lo pide el inciso 2.d.iv.5 y ademas es el
  error de grafica mas comun que existe.
- **Una serie por panel**, asi que no hace falta leyenda: el titulo la nombra.
- **El color va en la marca; el texto lleva tinta de texto.** Un numero
  pintado del color de la serie deja de ser legible en cuanto cambia el tema.
- **Ninguna cifra sobre cada marca.** Para los valores exactos esta la tabla
  desplegable del inciso 2.d.v.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ALTURA = 420
ALTURA_DOBLE = 520
MARGEN = {"l": 10, "r": 20, "t": 60, "b": 24}


def _base(
    fig: go.Figure, color: dict, titulo: str, altura: int = ALTURA
) -> go.Figure:
    """Aplica a cualquier figura la cromatica y el aire comunes.

    Args:
        fig: Figura a vestir.
        color: Paleta del tema activo.
        titulo: Titulo, alineado a la izquierda.
        altura: Altura en pixeles.

    Returns:
        La misma figura, ya vestida.
    """
    fig.update_layout(
        title={
            "text": titulo,
            "x": 0,
            "xanchor": "left",
            "font": {"size": 17, "color": color["tinta"]},
        },
        height=altura,
        margin=MARGEN,
        paper_bgcolor=color["superficie"],
        plot_bgcolor=color["superficie"],
        font={"color": color["tinta_suave"], "size": 12},
        showlegend=False,
        # Extremos redondeados de 4 px en las barras. Va en el layout y no
        # en cada traza: en la traza, Plotly lo acepta y lo ignora.
        barcornerradius=4,
        hoverlabel={
            "bgcolor": color["superficie"],
            "font": {"color": color["tinta"]},
        },
    )
    fig.update_xaxes(
        gridcolor=color["rejilla"],
        linecolor=color["eje"],
        zeroline=False,
        tickfont={"color": color["tinta_suave"]},
        title_font={"color": color["tinta_suave"]},
    )
    fig.update_yaxes(
        gridcolor=color["rejilla"],
        linecolor=color["eje"],
        zeroline=False,
        tickfont={"color": color["tinta_suave"]},
        title_font={"color": color["tinta_suave"]},
    )
    return fig


def _ordenar(tabla: pd.DataFrame) -> pd.DataFrame:
    """Ordena una serie plegada para una grafica de barras horizontales.

    Las entradas reales van de menor a mayor, y la fila agrupada se queda
    abajo del todo pase lo que pase. Si se ordenara con las demas subiria
    a la primera posicion -- la suma de cuarenta y cinco tiendas supera a
    la mayor de ellas -- y se leeria como si "Otras tiendas" fuese la
    tienda lider.

    Args:
        tabla: Salida de `datos.por_tienda`, `por_categoria` o
            `top_productos`.

    Returns:
        La tabla reordenada, de abajo hacia arriba.
    """
    agregada = tabla[tabla["agregada"]]
    reales = tabla[~tabla["agregada"]].sort_values("unidades")
    return pd.concat([agregada, reales], ignore_index=True)


def _tonos(tabla: pd.DataFrame, tono: str, apagado: str) -> list[str]:
    """Da color a cada barra, apagando la fila agrupada.

    La fila agrupada no es una entidad comparable con las demas, asi que
    tampoco lleva su color: en gris se lee como lo que es, un resto.

    Args:
        tabla: Serie ya ordenada.
        tono: Color de las barras reales.
        apagado: Color de la fila agrupada.

    Returns:
        Un color por fila.
    """
    return [apagado if a else tono for a in tabla["agregada"]]


def evolucion_mensual(serie: pd.DataFrame, color: dict) -> go.Figure:
    """Como evolucionan las ventas mes a mes.

    Dos paneles apilados que comparten el eje de tiempo: unidades arriba,
    ingresos abajo. **No** un doble eje Y.

    Args:
        serie: Salida de `datos.por_mes`.
        color: Paleta del tema activo.

    Returns:
        La figura.
    """
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.09,
        subplot_titles=("Unidades vendidas", "Ingresos"),
    )
    for fila, (columna, tono) in enumerate(
        (("unidades", color["serie_1"]), ("ingresos", color["serie_2"])), 1
    ):
        fig.add_trace(
            go.Scatter(
                x=serie["etiqueta"],
                y=serie[columna],
                mode="lines+markers",
                line={"color": tono, "width": 2},
                marker={"size": 5, "color": tono},
                name=columna,
                hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>",
            ),
            row=fila,
            col=1,
        )
    for anotacion in fig.layout.annotations:
        anotacion.font.color = color["tinta_suave"]
        anotacion.font.size = 12
        anotacion.x = 0
        anotacion.xanchor = "left"
    fig.update_layout(hovermode="x unified")
    return _base(fig, color, "Evolucion mensual de las ventas", ALTURA_DOBLE)


def ventas_por_tienda(serie: pd.DataFrame, color: dict) -> go.Figure:
    """Que tiendas venden mas, en barras ordenadas.

    Args:
        serie: Salida de `datos.por_tienda`.
        color: Paleta del tema activo.

    Returns:
        La figura.
    """
    serie = _ordenar(serie)
    fig = go.Figure(
        go.Bar(
            x=serie["unidades"],
            y=serie["nombre_es"],
            orientation="h",
            marker={"color": _tonos(serie, color["serie_1"], color["eje"])},
            hovertemplate="%{y}<br>%{x:,.0f} unidades<extra></extra>",
        )
    )
    fig.update_layout(bargap=0.3)
    fig.update_xaxes(title="unidades")
    return _base(
        fig, color, "Ventas por tienda", max(ALTURA, 26 * len(serie) + 120)
    )


def categorias_y_productos(
    categorias: pd.DataFrame, productos: pd.DataFrame, color: dict
) -> go.Figure:
    """Que categorias y que productos concentran la venta.

    Van juntos en una fila porque responden a la misma pregunta a dos
    niveles de detalle, y compararlos de un vistazo es el punto.

    Args:
        categorias: Salida de `datos.por_categoria`.
        productos: Salida de `datos.top_productos`.
        color: Paleta del tema activo.

    Returns:
        La figura.
    """
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.32,
        subplot_titles=("Por categoria", "Productos mas vendidos"),
    )
    for columna, tabla, tono in (
        (1, _ordenar(categorias), color["serie_1"]),
        (2, _ordenar(productos), color["serie_2"]),
    ):
        fig.add_trace(
            go.Bar(
                x=tabla["unidades"],
                y=tabla["nombre_es"],
                orientation="h",
                marker={"color": _tonos(tabla, tono, color["eje"])},
                hovertemplate="%{y}<br>%{x:,.0f} unidades<extra></extra>",
            ),
            row=1,
            col=columna,
        )
    for anotacion in fig.layout.annotations:
        anotacion.font.color = color["tinta_suave"]
        anotacion.font.size = 12
    fig.update_layout(bargap=0.3)
    alto = max(ALTURA, 24 * max(len(categorias), len(productos)) + 140)
    return _base(fig, color, "Ventas por categoria y producto", alto)


def mapa_de_calor(tabla: pd.DataFrame, color: dict) -> go.Figure:
    """Cuando vende cada categoria, como porcentaje de su propio pico.

    Magnitud continua, asi que la escala es de **un solo tono**, de claro a
    oscuro. Nada de arcoiris: un degradado multicolor inventa fronteras
    donde los datos no las tienen.

    Los valores llegan ya normalizados por fila desde `datos`, y el rango
    de color se fija a 0-100 a mano para que no cambie de un filtro a otro:
    una escala que se reajusta sola hace que dos capturas de la misma
    pagina no sean comparables.

    Args:
        tabla: Salida de `datos.mapa_de_calor`, en formato ancho.
        color: Paleta del tema activo.

    Returns:
        La figura.
    """
    fig = go.Figure(
        go.Heatmap(
            z=tabla.values,
            x=list(tabla.columns),
            y=list(tabla.index),
            colorscale=[
                [i / (len(color["rampa"]) - 1), tono]
                for i, tono in enumerate(color["rampa"])
            ],
            zmin=0,
            zmax=100,
            hovertemplate=(
                "%{y}<br>%{x}<br>%{z:.0f} % de su mejor mes<extra></extra>"
            ),
            colorbar={
                "title": {
                    "text": "% del<br>mejor mes",
                    "font": {"color": color["tinta_suave"]},
                },
                "tickfont": {"color": color["tinta_suave"]},
                "outlinewidth": 0,
                "thickness": 12,
            },
        )
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)
    return _base(
        fig,
        color,
        "Estacionalidad por categoria",
        max(ALTURA, 26 * len(tabla) + 150),
    )


def estacionalidad(serie: pd.DataFrame, color: dict) -> go.Figure:
    """Que meses del ano venden mas, promediando los anos disponibles.

    Dos paneles, de nuevo, porque unidades e ingresos no comparten escala.

    Args:
        serie: Salida de `datos.estacionalidad`.
        color: Paleta del tema activo.

    Returns:
        La figura.
    """
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.12,
        subplot_titles=(
            "Unidades (promedio por mes)",
            "Ingresos (promedio por mes)",
        ),
    )
    for columna, campo, tono in (
        (1, "unidades", color["serie_1"]),
        (2, "ingresos", color["serie_2"]),
    ):
        fig.add_trace(
            go.Bar(
                x=serie["nombre"],
                y=serie[campo],
                marker={"color": tono},
                hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>",
            ),
            row=1,
            col=columna,
        )
    for anotacion in fig.layout.annotations:
        anotacion.font.color = color["tinta_suave"]
        anotacion.font.size = 12
    fig.update_layout(bargap=0.25)
    return _base(fig, color, "Estacionalidad: promedio por mes del ano")


def sin_datos(color: dict, mensaje: str) -> go.Figure:
    """Figura vacia con una explicacion, para cuando el filtro no deja nada.

    Args:
        color: Paleta del tema activo.
        mensaje: Que decirle a quien mira.

    Returns:
        La figura.
    """
    fig = go.Figure()
    fig.add_annotation(
        text=mensaje,
        showarrow=False,
        font={"color": color["tinta_suave"], "size": 14},
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _base(fig, color, "", 220)
