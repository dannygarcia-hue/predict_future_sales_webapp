"""Las cinco graficas del dashboard.

No importa Streamlit: el tema entra como dato y la figura sale como valor.
Asi se pueden construir y exportar a imagen fuera del servidor, que es la
unica forma de comprobar que de verdad se leen bien.

Reglas que siguen las cinco, y que no son de estilo:

- **Ningun doble eje Y.** Dos medidas de escalas distintas van en dos
  paneles, nunca compartiendo eje. Lo pide el inciso 2.d.iv.5 y ademas es
  el error de grafica mas comun que existe.
- **Una serie por panel**, asi que no hace falta leyenda: el encabezado de
  la tarjeta la nombra.
- **El color va en la marca; el texto lleva tinta de texto.** Un numero
  pintado del color de la serie deja de ser legible en cuanto cambia el
  tema.
- **Etiqueta selectiva, nunca una cifra sobre cada marca.** Se rotula el
  extremo de cada linea, que es donde esta la lectura, y nada mas. Para
  los valores exactos esta la tabla desplegable del inciso 2.d.v.
- **El titulo va en la tarjeta, no en la figura.** Asi todas comparten
  tipografia y distancia al contenido, cosa que Plotly no puede garantizar
  porque dibuja su titulo con sus propias reglas. `titulo` existe para la
  exportacion a PNG, donde la figura viaja sola y tiene que decir que es.

Especificaciones fijas de marca, iguales en las cinco: linea de 2 px con
union redonda, punto de extremo de 9 px con un anillo de 2 px del color de
la superficie, barras con las esquinas de 4 px por el lado del dato y
topadas a 24 px de grosor, y rejilla de un solo paso sobre el fondo.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ALTURA = 400
ALTURA_DOBLE = 520
# El margen derecho no es decoracion: es donde viven las etiquetas del
# extremo de las barras y de las lineas. Sin el, la ultima cifra -- que
# suele ser la mayor -- se corta justo por la mitad.
MARGEN = {"l": 8, "r": 64, "t": 16, "b": 20}
MARGEN_TITULADO = {"l": 8, "r": 64, "t": 60, "b": 20}

GROSOR_LINEA = 2
PUNTO_EXTREMO = 9
ANILLO = 2
RADIO_BARRA = 4
SEPARACION_CELDA = 2


def _base(
    fig: go.Figure,
    color: dict,
    titulo: str | None = None,
    altura: int = ALTURA,
) -> go.Figure:
    """Aplica a cualquier figura la cromatica y el aire comunes.

    Args:
        fig: Figura a vestir.
        color: Paleta del tema activo.
        titulo: Titulo dentro de la figura. Normalmente `None`, porque lo
            pone la tarjeta; se usa al exportar a PNG.
        altura: Altura en pixeles.

    Returns:
        La misma figura, ya vestida.
    """
    fig.update_layout(
        height=altura,
        # Separadores en espanol: coma decimal y espacio fino para los
        # miles. Por omision Plotly escribe "1.5" y "1,234", que en
        # espanol se leen como otra cifra. Afecta a los ejes y a todos
        # los hover a la vez.
        separators=",\u2009",
        margin=MARGEN_TITULADO if titulo else MARGEN,
        paper_bgcolor=color["superficie"],
        plot_bgcolor=color["superficie"],
        font={"color": color["tinta_suave"], "size": 12},
        showlegend=False,
        barcornerradius=RADIO_BARRA,
        hoverlabel={
            "bgcolor": color["superficie"],
            "bordercolor": color["rejilla"],
            "font": {"color": color["tinta"], "size": 12},
        },
    )
    if titulo:
        fig.update_layout(
            title={
                "text": titulo,
                "x": 0,
                "xanchor": "left",
                "font": {"size": 17, "color": color["tinta"]},
            }
        )
    ejes = {
        "gridcolor": color["rejilla"],
        "linecolor": color["eje"],
        "zeroline": False,
        "tickfont": {"color": color["tinta_suave"], "size": 11},
        "title_font": {"color": color["tinta_suave"], "size": 11},
        # El margen de MARGEN es un minimo, no un tope: con automargin
        # cada eje reserva lo que de verdad miden sus etiquetas. Sin
        # esto, dentro del modal (mas estrecho que la exportacion) se
        # cortaba el primer caracter de cada rotulo.
        "automargin": True,
    }
    fig.update_xaxes(**ejes)
    fig.update_yaxes(**ejes)
    return fig


def _subtitulos(fig: go.Figure, color: dict) -> None:
    """Da a los titulos de panel el peso de un rotulo, no el de un titulo.

    Cada rotulo se alinea con el borde izquierdo **de su propio panel**, no
    con el de la figura. Alinearlos todos a cero funciona mientras los
    paneles estan apilados; en cuanto van uno al lado del otro, los dos
    rotulos aterrizan en el mismo sitio y se pisan.

    Args:
        fig: Figura con subpaneles.
        color: Paleta del tema activo.
    """
    for indice, anotacion in enumerate(fig.layout.annotations):
        anotacion.font.color = color["tinta_suave"]
        anotacion.font.size = 11
        anotacion.xanchor = "left"
        eje = fig.layout[f"xaxis{indice + 1 if indice else ''}"]
        if eje is not None and eje.domain is not None:
            anotacion.x = eje.domain[0]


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


def _hueco(filas: int, alto: int, tope: int = 24) -> float:
    """Calcula el hueco entre barras para que ninguna pase del tope.

    Una barra que llena su carril entero se lee como un bloque de color,
    no como una medida. El aire sobrante del carril es parte de la marca.

    Args:
        filas: Cuantas barras hay.
        alto: Pixeles disponibles para el area de dibujo.
        tope: Grosor maximo de una barra, en pixeles.

    Returns:
        La proporcion de hueco, entre 0,15 y 0,7.
    """
    if filas <= 0:
        return 0.3
    carril = alto / filas
    return min(0.7, max(0.15, 1 - tope / carril))


def _compacto(valor: float) -> str:
    """Escribe una cifra de forma breve para una etiqueta de extremo.

    Args:
        valor: La cifra.

    Returns:
        El numero abreviado con su sufijo.
    """
    for corte, sufijo in ((1e9, "MM"), (1e6, "M"), (1e3, "k")):
        if abs(valor) >= corte:
            return f"{valor / corte:,.1f} {sufijo}".replace(".", ",")
    return f"{valor:,.0f}".replace(",", "\u2009")


def evolucion_mensual(
    serie: pd.DataFrame, color: dict, titulo: str | None = None
) -> go.Figure:
    """Como evolucionan las ventas mes a mes.

    Dos paneles apilados que comparten el eje de tiempo: unidades arriba,
    ingresos abajo. **No** un doble eje Y.

    Solo se rotula el ultimo punto de cada linea. Una cifra sobre cada uno
    de los treinta y cinco meses no se lee; la del extremo si, porque es
    la que cierra la lectura.

    Args:
        serie: Salida de `datos.por_mes`.
        color: Paleta del tema activo.
        titulo: Titulo dentro de la figura, solo para exportar a PNG.

    Returns:
        La figura.
    """
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=("UNIDADES VENDIDAS", "INGRESOS"),
    )
    for fila, (columna, tono) in enumerate(
        (("unidades", color["serie_1"]), ("ingresos", color["serie_2"])), 1
    ):
        fig.add_trace(
            go.Scatter(
                x=serie["etiqueta"],
                y=serie[columna],
                mode="lines",
                line={
                    "color": tono,
                    "width": GROSOR_LINEA,
                    "shape": "spline",
                    "smoothing": 0.4,
                },
                fill="tozeroy",
                fillcolor=_lavado(tono),
                name=columna,
                hovertemplate="%{y:,.0f}<extra></extra>",
            ),
            row=fila,
            col=1,
        )
        if serie.empty:
            continue
        ultimo = serie.iloc[-1]
        fig.add_trace(
            go.Scatter(
                x=[ultimo["etiqueta"]],
                y=[ultimo[columna]],
                mode="markers+text",
                marker={
                    "size": PUNTO_EXTREMO,
                    "color": tono,
                    "line": {"width": ANILLO, "color": color["superficie"]},
                },
                text=[f"  {_compacto(float(ultimo[columna]))}"],
                textposition="middle right",
                textfont={"color": color["tinta"], "size": 12},
                cliponaxis=False,
                hoverinfo="skip",
            ),
            row=fila,
            col=1,
        )
    _subtitulos(fig, color)
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(
        showspikes=True,
        spikemode="across",
        spikethickness=1,
        spikedash="solid",
        spikecolor=color["eje"],
    )
    fig.update_xaxes(showgrid=False)
    return _base(fig, color, titulo, ALTURA_DOBLE)


def _lavado(tono: str) -> str:
    """Convierte un color de serie en su relleno de area.

    El relleno es un lavado del mismo tono, no un bloque saturado: su
    trabajo es decir "de aqui hacia abajo", no competir con la linea.

    Args:
        tono: Color de la serie, en `#rrggbb`.

    Returns:
        El mismo color con transparencia.
    """
    r, g, b = (int(tono[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},0.10)"


def ventas_por_tienda(
    serie: pd.DataFrame, color: dict, titulo: str | None = None
) -> go.Figure:
    """Que tiendas venden mas, en barras ordenadas.

    Args:
        serie: Salida de `datos.por_tienda`.
        color: Paleta del tema activo.
        titulo: Titulo dentro de la figura, solo para exportar a PNG.

    Returns:
        La figura.
    """
    serie = _ordenar(serie)
    alto = max(ALTURA, 30 * len(serie) + 80)
    fig = go.Figure(
        go.Bar(
            x=serie["unidades"],
            y=serie["nombre_es"],
            orientation="h",
            marker={"color": _tonos(serie, color["serie_1"], color["eje"])},
            text=[_compacto(float(v)) for v in serie["unidades"]],
            textposition="outside",
            textfont={"color": color["tinta_suave"], "size": 11},
            cliponaxis=False,
            hovertemplate="%{y}<br>%{x:,.0f} unidades<extra></extra>",
        )
    )
    fig.update_layout(bargap=_hueco(len(serie), alto - 80))
    fig.update_xaxes(showticklabels=False, showgrid=False, visible=False)
    fig.update_yaxes(showgrid=False, ticklabelposition="outside")
    return _base(fig, color, titulo, alto)


def categorias_y_productos(
    categorias: pd.DataFrame,
    productos: pd.DataFrame,
    color: dict,
    titulo: str | None = None,
) -> go.Figure:
    """Que categorias y que productos concentran la venta.

    Van juntos en una fila porque responden a la misma pregunta a dos
    niveles de detalle, y compararlos de un vistazo es el punto.

    Args:
        categorias: Salida de `datos.por_categoria`.
        productos: Salida de `datos.top_productos`.
        color: Paleta del tema activo.
        titulo: Titulo dentro de la figura, solo para exportar a PNG.

    Returns:
        La figura.
    """
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.33,
        subplot_titles=("POR CATEGORÍA", "PRODUCTOS MÁS VENDIDOS"),
    )
    filas = max(len(categorias), len(productos))
    alto = max(ALTURA, 30 * filas + 110)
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
                text=[_compacto(float(v)) for v in tabla["unidades"]],
                textposition="outside",
                textfont={"color": color["tinta_suave"], "size": 11},
                cliponaxis=False,
                hovertemplate="%{y}<br>%{x:,.0f} unidades<extra></extra>",
            ),
            row=1,
            col=columna,
        )
    _subtitulos(fig, color)
    fig.update_layout(bargap=_hueco(filas, alto - 110))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(showgrid=False)
    return _base(fig, color, titulo, alto)


def mapa_de_calor(
    tabla: pd.DataFrame, color: dict, titulo: str | None = None
) -> go.Figure:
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
        titulo: Titulo dentro de la figura, solo para exportar a PNG.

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
            # El hueco entre celdas lo hace el color de la superficie, no
            # un borde: un borde anade tinta que no es dato.
            xgap=SEPARACION_CELDA,
            ygap=SEPARACION_CELDA,
            hovertemplate=(
                "%{y}<br>%{x}<br>%{z:.0f} % de su mejor mes<extra></extra>"
            ),
            colorbar={
                "title": {
                    "text": "% del<br>mejor mes",
                    "font": {"color": color["tinta_suave"], "size": 11},
                },
                "tickfont": {"color": color["tinta_suave"], "size": 11},
                "outlinewidth": 0,
                "thickness": 10,
                "len": 0.85,
            },
        )
    )
    fig.update_xaxes(showgrid=False, showline=False)
    fig.update_yaxes(showgrid=False, showline=False)
    return _base(fig, color, titulo, max(ALTURA, 28 * len(tabla) + 130))


def estacionalidad(
    serie: pd.DataFrame, color: dict, titulo: str | None = None
) -> go.Figure:
    """Que meses del ano venden mas, promediando los anos disponibles.

    Dos paneles, de nuevo, porque unidades e ingresos no comparten escala.

    Args:
        serie: Salida de `datos.estacionalidad`.
        color: Paleta del tema activo.
        titulo: Titulo dentro de la figura, solo para exportar a PNG.

    Returns:
        La figura.
    """
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.1,
        subplot_titles=(
            "UNIDADES, PROMEDIO POR MES",
            "INGRESOS, PROMEDIO POR MES",
        ),
    )
    for columna, campo, tono in (
        (1, "unidades", color["serie_1"]),
        (2, "ingresos", color["serie_2"]),
    ):
        # El mes mas fuerte se queda con el color pleno y el resto se
        # atenua: el punto de la grafica es cual destaca, y resaltarlo es
        # mas directo que obligar a comparar doce alturas parecidas.
        if serie.empty:
            tonos = []
        else:
            cima = serie[campo].max()
            tonos = [
                tono if v == cima else color["atenuado"] for v in serie[campo]
            ]
        fig.add_trace(
            go.Bar(
                x=serie["nombre"],
                y=serie[campo],
                marker={"color": tonos},
                hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>",
            ),
            row=1,
            col=columna,
        )
    _subtitulos(fig, color)
    fig.update_layout(bargap=0.45)
    fig.update_xaxes(showgrid=False)
    return _base(fig, color, titulo, ALTURA)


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
    return _base(fig, color, None, 220)


def prediccion_en_contexto(
    historial: list[float],
    etiquetas: list[str],
    prediccion: float | None,
    etiqueta_prediccion: str,
    color: dict,
    observado: float | None = None,
) -> go.Figure:
    """La prediccion dibujada al final del historial del par.

    Un numero solo no se puede juzgar: 0,46 unidades puede ser mucho o
    poco segun lo que venia pasando. Puesto al final de su propia serie,
    se lee de inmediato.

    El punto predicho **no se dibuja como los observados**: va en otro
    color, en un circulo vacio, y unido por una linea discontinua.
    Dibujarlo igual que el resto diria que es un dato medido, y no lo
    es.

    Args:
        historial: Unidades observadas, mes a mes.
        etiquetas: Nombre de cada mes del historial.
        prediccion: Unidades estimadas, o `None` si la fila fallo.
        etiqueta_prediccion: Nombre del mes que se predice.
        color: Paleta del tema activo.
        observado: Unidades reales de ese mes, cuando el mes pertenece al
            historico. Se dibuja **relleno**, como el resto de los datos
            medidos, para que la diferencia con el circulo vacio de la
            prediccion sea la distancia entre las dos marcas y no haya que
            leer ninguna leyenda para entenderla.

    Returns:
        La figura.
    """
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=etiquetas,
            y=historial,
            mode="lines",
            line={"color": color["serie_1"], "width": GROSOR_LINEA},
            fill="tozeroy",
            fillcolor=_lavado(color["serie_1"]),
            name="observado",
            hovertemplate="%{x}<br>%{y:,.0f} unidades<extra></extra>",
        )
    )
    if prediccion is not None and historial:
        fig.add_trace(
            go.Scatter(
                x=[etiquetas[-1], etiqueta_prediccion],
                y=[historial[-1], prediccion],
                mode="lines",
                line={
                    "color": color["serie_2"],
                    "width": GROSOR_LINEA,
                    "dash": "dot",
                },
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[etiqueta_prediccion],
                y=[prediccion],
                mode="markers+text",
                marker={
                    "size": PUNTO_EXTREMO + 2,
                    "color": color["superficie"],
                    "line": {"width": 2, "color": color["serie_2"]},
                },
                text=[f"  {prediccion:,.2f}".replace(".", ",")],
                textposition="middle right",
                textfont={"color": color["tinta"], "size": 12},
                cliponaxis=False,
                hovertemplate=(
                    "%{x}<br>%{y:,.2f} unidades estimadas<extra></extra>"
                ),
            )
        )
    # Treinta y cinco rotulos en una figura de 230 px de alto no se leen;
    # se dejan unos doce y la curva se entiende igual.
    if observado is not None:
        fig.add_trace(
            go.Scatter(
                x=[etiqueta_prediccion],
                y=[observado],
                mode="markers+text",
                marker={
                    "size": PUNTO_EXTREMO,
                    "color": color["serie_1"],
                    "line": {"width": ANILLO, "color": color["superficie"]},
                },
                text=[f"{_compacto(observado)}  "],
                textposition="middle left",
                textfont={"color": color["tinta_suave"], "size": 11},
                cliponaxis=False,
                hovertemplate=(
                    "%{x}<br>%{y:,.0f} unidades observadas<extra></extra>"
                ),
            )
        )
    # Treinta y cinco rotulos en una figura de 230 px de alto no se leen;
    # se dejan unos doce y la curva se entiende igual.
    fig.update_xaxes(showgrid=False, nticks=12)
    return _base(fig, color, None, 230)
