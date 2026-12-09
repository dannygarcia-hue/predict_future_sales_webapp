"""Los formularios de prediccion y sus modales (incisos 2.f y 2.g).

Por que el formulario tiene dos controles y no ocho
---------------------------------------------------
El pipeline entrenado recibe `shop_id`, `item_id` y, opcionalmente,
`date_block_num`: todo lo demas (rezagos, medias, precio, codificaciones)
lo deriva el por dentro a partir del historico que lleva incrustado. Pedir
al usuario un precio o una media movil seria pedir un dato que el modelo
ignora, y la cifra que devolviese no cambiaria al moverlo. Asi que los
controles son los dos que de verdad entran, y lo que el modelo deducira se
ensena al lado como lectura, no como entrada.

No se usa `st.form` a proposito: con un formulario, el panel de contexto no
se actualizaria hasta pulsar el boton, y entonces dejaria de servir para lo
que esta: ver en que se apoya la prediccion *antes* de pedirla.
"""

import pandas as pd
import streamlit as st

from components import estilo, graficas
from core import config, formato
from services import api, datos

TODAS = "Todas las categorias"

CLAVE_PARES = "varias_cuantos"


@st.cache_data(show_spinner=False)
def _tipico(_d: datos.Datos) -> tuple[int, int]:
    """Par con el que arrancan los dos formularios (inciso 2.e.iii).

    Se cachea porque recorre el panel entero, y Streamlit vuelve a
    ejecutar el script en cada interaccion: sin cache, mover un
    desplegable costaria un barrido de 1,6 millones de filas para rellenar
    un valor por omision que ya estaba puesto.

    Devuelve identificadores y no etiquetas a proposito: la matriz y el
    formulario de una sola combinacion rotulan la tienda de forma distinta
    -- una con el ID y la otra sin el -- y reconstruir un ID a partir de un
    rotulo es la clase de ida y vuelta que se rompe en cuanto el rotulo
    cambia.

    Args:
        _d: Datos cargados. El guion bajo le dice a Streamlit que no
            intente calcularle un hash a cinco DataFrame.

    Returns:
        El `shop_id` y el `item_id` del par tipico.
    """
    return datos.par_tipico(_d.panel)


def _opciones_de_producto(
    d: datos.Datos, categoria: int | None
) -> pd.DataFrame:
    """Productos disponibles, acotados por categoria si se eligio una.

    Args:
        d: Datos cargados.
        categoria: `item_category_id`, o `None` para no acotar.

    Returns:
        El catalogo de productos, filtrado.
    """
    if categoria is None:
        return d.productos
    return d.productos[d.productos["item_category_id"] == categoria]


def _selector_de_categoria(d: datos.Datos, clave: str) -> int | None:
    """Selector de categoria que sirve para acotar la lista de productos.

    Args:
        d: Datos cargados.
        clave: Clave del widget.

    Returns:
        El `item_category_id` elegido, o `None` si se dejo en todas.
    """
    por_nombre = dict(
        zip(
            d.categorias["nombre_es"],
            d.categorias["item_category_id"],
            strict=False,
        )
    )
    elegida = st.selectbox(
        "Categoria",
        options=[TODAS, *sorted(por_nombre)],
        key=clave,
        help="Solo acota la lista de productos; no se envia al API.",
    )
    return None if elegida == TODAS else por_nombre[elegida]


# ------------------------------------------------- una sola combinacion


def una_combinacion(d: datos.Datos) -> dict | None:
    """Formulario de una combinacion tienda-producto.

    Args:
        d: Datos cargados.

    Returns:
        El cuerpo a enviar al API, o `None` si todavia no se pidio nada.
    """
    izquierda, derecha = st.columns([5, 6], gap="large")

    with izquierda, st.container(border=True):
        estilo.encabezado(
            "Combinacion a predecir",
            "Solo dos datos entran al modelo: la tienda y el producto. "
            "La categoria acota la lista; no se envia.",
        )
        por_tienda = dict(
            zip(d.tiendas["nombre_es"], d.tiendas["shop_id"], strict=False)
        )
        tienda_tipica, producto_tipico = _tipico(d)
        nombres = sorted(por_tienda)
        inicial_tienda = dict(
            zip(d.tiendas["shop_id"], d.tiendas["nombre_es"], strict=False)
        )[tienda_tipica]
        nombre_tienda = st.selectbox(
            "Tienda",
            options=nombres,
            index=nombres.index(inicial_tienda),
            key="una_tienda",
        )
        categoria = _selector_de_categoria(d, "una_categoria")
        catalogo = _opciones_de_producto(d, categoria)
        etiquetas = datos.etiqueta_de_producto(catalogo)
        if not etiquetas:
            st.warning("Esa categoria no tiene productos en el catalogo.")
            return None
        opciones = sorted(etiquetas.values())
        rotulo_tipico = etiquetas.get(producto_tipico)
        inicial = (
            opciones.index(rotulo_tipico) if rotulo_tipico in opciones else 0
        )
        etiqueta = st.selectbox(
            "Producto",
            options=opciones,
            index=inicial,
            key="una_producto",
            help="Se puede escribir para buscar dentro de la lista.",
        )
        item_id = {v: k for k, v in etiquetas.items()}[etiqueta]
        shop_id = int(por_tienda[nombre_tienda])

    with derecha:
        contexto(d, shop_id, item_id)

    st.html(
        f'<div class="pfs-pie" style="margin:0.9rem 0 0.5rem 0">'
        f"Se predice el mes {config.MES_A_PREDECIR} "
        f"(noviembre de 2015), el primero sin datos observados.</div>"
    )
    if st.button(
        "Predecir",
        icon=":material/insights:",
        type="primary",
        width="content",
        key="una_enviar",
    ):
        return {
            "shop_id": shop_id,
            "item_id": int(item_id),
            "date_block_num": config.MES_A_PREDECIR,
        }
    return None


def contexto(d: datos.Datos, shop_id: int, item_id: int) -> None:
    """Panel de lectura con lo que el pipeline derivara del par.

    Es un panel de lectura, no un formulario: ninguno de estos valores se
    envia. Estan aqui para que la prediccion se pueda juzgar, no para que
    se pueda manipular.

    Args:
        d: Datos cargados.
        shop_id: Tienda elegida.
        item_id: Producto elegido.
    """
    h = datos.historial_del_par(
        d.panel, shop_id, item_id, config.MES_A_PREDECIR
    )
    with st.container(border=True):
        estilo.encabezado(
            "En que se apoya el modelo",
            "El pipeline recalcula todo esto por dentro a partir del "
            "historico. Se ensena para leer la prediccion con criterio.",
        )
        if not h["meses_con_venta"]:
            st.warning(
                "Este par no tiene ventas registradas. El modelo lo "
                "tratara como un arranque desde cero, asi que la "
                "prediccion sera baja por construccion.",
                icon=":material/info:",
            )
        st.metric(
            "Unidades vendidas en los 34 meses",
            formato.decimal(h["unidades_historicas"], 0),
            delta_description=(
                f"{h['meses_con_venta']} meses con venta de 34"
            ),
            chart_data=h["serie"] or None,
            chart_type="area",
            border=True,
        )
        uno, dos, tres = st.columns(3)
        for columna, titulo, valor in (
            (uno, "Mes 33", h["rezagos"][0]),
            (dos, "Mes 32", h["rezagos"][1]),
            (tres, "Mes 31", h["rezagos"][2]),
        ):
            columna.metric(titulo, formato.decimal(valor, 1), border=True)
        st.html(
            f'<div class="pfs-pie">Media de los tres meses previos: '
            f"<b>{formato.decimal(h['media_3'], 2)}</b> &middot; "
            f"precio medio observado: "
            f"<b>{formato.moneda(h['precio_medio'])}</b></div>"
        )


@st.dialog("Resultado de la prediccion", width="large")
def modal_una(
    prediccion: api.Prediccion,
    titulo: str,
    contexto_del_par: dict | None = None,
    meses: list[str] | None = None,
    color: dict | None = None,
) -> None:
    """Modal con el resultado de una sola prediccion (inciso 2.f.ii).

    La cifra va acompanada de su propia serie historica. Un numero suelto
    no se puede juzgar: 0,46 unidades es mucho o poco segun lo que venia
    pasando en ese par, y puesto al final de su curva se lee solo.

    Args:
        prediccion: Lo que devolvio el API.
        titulo: Descripcion legible del par predicho.
        contexto_del_par: Salida de `datos.historial_del_par`, si se
            quiere dibujar la serie.
        meses: Etiqueta de cada mes del historial.
        color: Paleta del tema activo.
    """
    st.html(
        f'<div class="pfs-pie">{titulo}</div>'
        f'<div class="pfs-cifra">'
        f"{formato.decimal(prediccion.unidades, 2)}"
        f"<small>unidades estimadas para noviembre de 2015</small></div>"
    )
    if contexto_del_par and meses and color:
        st.plotly_chart(
            graficas.prediccion_en_contexto(
                contexto_del_par["serie"],
                meses,
                prediccion.unidades,
                "nov 2015",
                color,
            ),
            theme=None,
            width="stretch",
            config={"displayModeBar": False},
        )
        st.caption(
            "El punto hueco y la linea discontinua marcan la prediccion: "
            "no es un dato observado y no se dibuja como si lo fuera."
        )
    st.html(
        f'<div class="pfs-pie">UUID de la solicitud '
        f"<code>{prediccion.uuid}</code><br>"
        f"Fecha y hora <code>{prediccion.fecha}</code></div>"
    )


# ------------------------------------------------ varias combinaciones

COLUMNA_TIENDA = "Tienda"
COLUMNA_PRODUCTO = "Producto (ID)"


def varias_combinaciones(d: datos.Datos) -> list[dict] | None:
    """Matriz editable de 1 a 8 pares (inciso 2.f.iii).

    La tienda se elige de una lista porque son sesenta. El producto se
    escribe por ID porque son veintidos mil: una lista desplegable de ese
    tamano en ocho celdas a la vez no se puede usar. Debajo hay un buscador
    para encontrar el ID, y lo escrito se valida contra el catalogo antes de
    enviar nada.

    Args:
        d: Datos cargados.

    Returns:
        Un cuerpo por par, o `None` si todavia no se pidio nada o si lo
        escrito no es valido.
    """
    estilo.encabezado(
        "Matriz de combinaciones",
        "Una fila por combinacion. La tienda se elige de la lista; el "
        "producto se escribe por ID y se valida contra el catalogo antes "
        "de enviar nada.",
    )
    cuantos = _contador()
    nombres = sorted(d.tiendas["nombre_es"].tolist())
    por_tienda = dict(
        zip(d.tiendas["nombre_es"], d.tiendas["shop_id"], strict=False)
    )
    tienda_tipica, producto_tipico = _tipico(d)
    rotulo_tipico = dict(
        zip(d.tiendas["shop_id"], d.tiendas["nombre_es"], strict=False)
    )[tienda_tipica]

    inicial = pd.DataFrame(
        {
            COLUMNA_TIENDA: [rotulo_tipico] * cuantos,
            COLUMNA_PRODUCTO: [producto_tipico] * cuantos,
        }
    )
    editada = st.data_editor(
        inicial,
        num_rows="fixed",
        width="stretch",
        key="varias_matriz",
        column_config={
            COLUMNA_TIENDA: st.column_config.SelectboxColumn(
                options=nombres,
                required=True,
                width="large",
            ),
            COLUMNA_PRODUCTO: st.column_config.NumberColumn(
                min_value=0,
                step=1,
                required=True,
                help="ID del producto; se valida contra el catalogo.",
            ),
        },
    )
    buscador(d)

    if not st.button(
        f"Predecir las {cuantos} combinaciones",
        icon=":material/table_rows:",
        type="primary",
        width="content",
        key="varias_enviar",
    ):
        return None

    conocidos = set(d.productos["item_id"].astype(int))
    desconocidos = sorted(
        {
            int(v)
            for v in editada[COLUMNA_PRODUCTO]
            if pd.notna(v) and int(v) not in conocidos
        }
    )
    if desconocidos:
        st.error(
            "Estos IDs de producto no estan en el catalogo: "
            + ", ".join(str(v) for v in desconocidos)
            + ". El API los rechazaria con un 422.",
            icon=":material/error:",
        )
        return None

    return [
        {
            "shop_id": int(por_tienda[fila[COLUMNA_TIENDA]]),
            "item_id": int(fila[COLUMNA_PRODUCTO]),
            "date_block_num": config.MES_A_PREDECIR,
        }
        for _, fila in editada.iterrows()
    ]


def _contador() -> int:
    """Botones + y - para fijar cuantos pares se predicen (inciso 2.f.iii).

    Se usan botones y no un deslizador porque el enunciado los pide, y
    porque con solo ocho valores posibles un deslizador obliga a apuntar
    con el raton a una fraccion de pixel para acertar el numero.

    Returns:
        Cuantas combinaciones hay que ensenar en la matriz.
    """
    if CLAVE_PARES not in st.session_state:
        st.session_state[CLAVE_PARES] = 3
    cuantos = st.session_state[CLAVE_PARES]

    menos, mas, texto = st.columns([1, 1, 8], vertical_alignment="center")
    menos.button(
        # El signo menos tipografico (U+2212), no el guion: junto al "+"
        # de al lado, un guion se ve mas corto y mas alto que el signo que
        # le toca. ruff avisa de que se parecen; aqui es deliberado.
        "−",  # noqa: RUF001
        key="varias_menos",
        width="stretch",
        disabled=cuantos <= config.MINIMO_DE_PARES,
        on_click=_sumar,
        args=(-1,),
        help="Quitar una combinacion",
    )
    mas.button(
        "+",
        key="varias_mas",
        width="stretch",
        disabled=cuantos >= config.MAXIMO_DE_PARES,
        on_click=_sumar,
        args=(1,),
        help="Anadir una combinacion",
    )
    texto.markdown(f"**{cuantos}** de {config.MAXIMO_DE_PARES} combinaciones")
    return cuantos


def _sumar(paso: int) -> None:
    """Cambia el numero de pares sin salirse de los limites.

    Args:
        paso: `1` o `-1`.
    """
    nuevo = st.session_state[CLAVE_PARES] + paso
    st.session_state[CLAVE_PARES] = max(
        config.MINIMO_DE_PARES, min(config.MAXIMO_DE_PARES, nuevo)
    )


def buscador(d: datos.Datos) -> None:
    """Buscador de IDs de producto, para rellenar la matriz.

    Args:
        d: Datos cargados.
    """
    with st.expander("Buscar el ID de un producto"):
        texto = st.text_input(
            "Parte del nombre",
            key="buscador_texto",
            placeholder="por ejemplo: FIFA, Sony, ABBYY",
            help="Los nombres de producto estan en ruso, tal como vienen "
            "en los datos originales.",
        )
        categoria = _selector_de_categoria(d, "buscador_categoria")
        catalogo = _opciones_de_producto(d, categoria)
        if texto:
            catalogo = catalogo[
                catalogo["nombre_original"].str.contains(
                    texto, case=False, na=False, regex=False
                )
            ]
        st.caption(f"{len(catalogo):,} productos coinciden".replace(",", " "))
        st.dataframe(
            catalogo[["item_id", "nombre_original"]].head(200),
            width="stretch",
            hide_index=True,
            column_config={
                "item_id": "ID",
                "nombre_original": "Nombre (original)",
            },
        )


@st.dialog("Resultados del lote", width="large")
def modal_varias(
    predicciones: list[api.Prediccion], etiquetas: list[str]
) -> None:
    """Modal con la tabla de resultados del lote (inciso 2.f.iv).

    Args:
        predicciones: Lo que devolvio el API, en el orden enviado.
        etiquetas: Descripcion legible de cada par, en el mismo orden.
    """
    validas = [p.unidades for p in predicciones if p.unidades is not None]
    fallidas = len(predicciones) - len(validas)

    if validas:
        st.html(
            f'<div class="pfs-pie">Suma de las {len(validas)} '
            f"combinaciones predichas</div>"
            f'<div class="pfs-cifra">'
            f"{formato.decimal(sum(validas), 2)}"
            f"<small>unidades estimadas en total</small></div>"
        )

    tabla = pd.DataFrame(
        {
            "#": range(1, len(predicciones) + 1),
            "Combinacion": etiquetas,
            "Unidades estimadas": [p.unidades for p in predicciones],
            "Estado": [p.error or "correcto" for p in predicciones],
            "Fecha y hora": [p.fecha for p in predicciones],
            "UUID": [p.uuid for p in predicciones],
        }
    )
    st.dataframe(
        tabla,
        width="stretch",
        hide_index=True,
        column_config={
            "#": st.column_config.NumberColumn(width="small"),
            "Unidades estimadas": st.column_config.NumberColumn(format="%.2f"),
        },
    )

    if validas:
        uno, dos = st.columns(2)
        uno.metric(
            "Promedio por combinacion",
            formato.decimal(sum(validas) / len(validas), 2),
            border=True,
        )
        dos.metric(
            "Mayor de las estimaciones",
            formato.decimal(max(validas), 2),
            border=True,
        )
    if fallidas:
        st.warning(
            f"{fallidas} de {len(predicciones)} combinaciones no se "
            "pudieron predecir. El motivo esta en la columna Estado.",
            icon=":material/warning:",
        )
