"""Lectura, filtrado y agregacion de los datos del dashboard.

Esta capa **no dibuja nada**: devuelve tablas. Asi puede probarse sin
levantar Streamlit, que es lo que hace que las pruebas valgan algo.

Los datos son los cinco archivos que genera el repositorio de modelado. El
`sales_train.csv` original pesa 94.6 MB y no cabe en un repositorio; el panel
agregado pesa 6.9 MB y responde a todo lo que el dashboard pregunta.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from core import formato

MESES_DEL_ANIO = [
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
]


@dataclass(frozen=True)
class Datos:
    """Las cinco tablas que alimentan el dashboard.

    Attributes:
        panel: Ventas por mes, tienda y producto, con su categoria.
        tiendas: Catalogo de tiendas con su nombre en espanol.
        categorias: Catalogo de categorias con su nombre y grupo.
        productos: Catalogo de productos, con el nombre original.
        meses: Equivalencia entre `date_block_num` y mes de calendario.
    """

    panel: pd.DataFrame
    tiendas: pd.DataFrame
    categorias: pd.DataFrame
    productos: pd.DataFrame
    meses: pd.DataFrame


def cargar(carpeta: Path) -> Datos:
    """Lee los cinco archivos y deja el panel listo para agregar.

    La categoria se pega aqui, una sola vez, en lugar de en cada agregacion:
    el panel tiene 1.6 millones de filas y cruzarlo en cada interaccion
    seria el grueso del tiempo de respuesta.

    Args:
        carpeta: Carpeta que contiene los cinco archivos.

    Returns:
        Las tablas cargadas.

    Raises:
        FileNotFoundError: Si falta alguno de los archivos.
    """
    faltan = [
        n
        for n in (
            "panel_mensual.parquet",
            "tiendas.csv",
            "categorias.csv",
            "productos.csv",
            "meses.csv",
        )
        if not (carpeta / n).is_file()
    ]
    if faltan:
        raise FileNotFoundError(
            f"Faltan datos en {carpeta}: {', '.join(faltan)}"
        )

    panel = pd.read_parquet(carpeta / "panel_mensual.parquet")
    tiendas = pd.read_csv(carpeta / "tiendas.csv")
    categorias = pd.read_csv(carpeta / "categorias.csv")
    productos = pd.read_csv(carpeta / "productos.csv")
    meses = pd.read_csv(carpeta / "meses.csv")

    panel = panel.merge(
        productos[["item_id", "item_category_id"]], on="item_id", how="left"
    )
    return Datos(panel, tiendas, categorias, productos, meses)


def etiqueta_de_tienda(tiendas: pd.DataFrame) -> dict[int, str]:
    """Construye el texto que se ensena por cada tienda.

    El inciso 2.d.vi pide ensenar el nombre junto con su ID, y ademas hay
    cuatro pares de tiendas con nombre practicamente igual: sin el ID no se
    podrian distinguir en un desplegable.

    Args:
        tiendas: Catalogo de tiendas.

    Returns:
        Un texto por `shop_id`.
    """
    return {
        int(f.shop_id): f"{f.nombre_es} ({f.shop_id})"
        for f in tiendas.itertuples()
    }


def etiqueta_de_producto(productos: pd.DataFrame) -> dict[int, str]:
    """Construye el texto que se ensena por cada producto.

    Los nombres estan en ruso y no se traducen: son 22 170 y se buscan por
    nombre original o por ID.

    Args:
        productos: Catalogo de productos.

    Returns:
        Un texto por `item_id`.
    """
    return {
        int(f.item_id): f"{f.nombre_original} ({f.item_id})"
        for f in productos.itertuples()
    }


def filtrar(
    panel: pd.DataFrame,
    tiendas: list[int] | None = None,
    categorias: list[int] | None = None,
    meses: tuple[int, int] | None = None,
) -> pd.DataFrame:
    """Aplica los tres filtros del dashboard.

    Args:
        panel: Panel completo.
        tiendas: `shop_id` seleccionados; `None` o vacio es todas.
        categorias: `item_category_id` seleccionados; `None` o vacio es todas.
        meses: Rango inclusivo de `date_block_num`; `None` es todo.

    Returns:
        El panel filtrado.
    """
    filtrado = panel
    if tiendas:
        filtrado = filtrado[filtrado["shop_id"].isin(tiendas)]
    if categorias:
        filtrado = filtrado[filtrado["item_category_id"].isin(categorias)]
    if meses:
        desde, hasta = meses
        filtrado = filtrado[filtrado["date_block_num"].between(desde, hasta)]
    return filtrado


def variacion(parcial: float, total: float) -> float | None:
    """Cuanto se desvia un valor filtrado del total, en porcentaje.

    Args:
        parcial: Valor con los filtros aplicados.
        total: Valor sin filtrar.

    Returns:
        La variacion en porcentaje, o `None` si el total es cero.
    """
    if not total:
        return None
    return (parcial - total) / total * 100


def kpis(
    filtrado: pd.DataFrame, total: pd.DataFrame, tiendas: pd.DataFrame
) -> list[dict]:
    """Calcula los indicadores de la cabecera.

    Los cuatro primeros son los que enumera el inciso 2.d.iii: unidades
    vendidas, ingresos, ventas mensuales promedio y tienda con mas ventas.
    El quinto, el precio medio por unidad, es un anadido nuestro: explica
    buena parte del movimiento de los ingresos cuando las unidades apenas
    se mueven.

    Cada uno lleva, ademas del valor y su variacion, **su propia serie
    mensual** para la minigrafica de la tarjeta. Son cinco series distintas
    a proposito: dos tarjetas con la misma curva debajo se leen como un
    error de la aplicacion, aunque las cifras de arriba sean correctas.

    Cada serie guarda ademas una relacion exacta con su cifra: la del total
    acumula, asi que **termina** en el total; la del promedio mensual es la
    serie mensual, asi que su **media** es el promedio. Esa correspondencia
    es la que hace que la minigrafica se pueda leer sin leyenda.

    El cuarto es categorico, asi que en vez de una variacion ensena el peso
    de la tienda lider sobre el total filtrado: un porcentaje de variacion
    no significaria nada sobre un nombre.

    Args:
        filtrado: Panel con los filtros aplicados.
        total: Panel completo.
        tiendas: Catalogo de tiendas, para el nombre de la lider.

    Returns:
        Un diccionario por indicador, con `titulo`, `valor`, `formato`,
        `delta`, `icono`, `nota`, `ayuda` y `serie`.
    """
    nombres = dict(zip(tiendas["shop_id"], tiendas["nombre_es"], strict=False))
    ciudades = dict(zip(tiendas["shop_id"], tiendas["ciudad"], strict=False))

    unidades = float(filtrado["unidades"].sum())
    ingresos = float(filtrado["ingresos"].sum())
    n_meses = int(filtrado["date_block_num"].nunique()) or 1

    unidades_total = float(total["unidades"].sum())
    ingresos_total = float(total["ingresos"].sum())
    meses_total = int(total["date_block_num"].nunique()) or 1
    precio = ingresos / unidades if unidades else None
    precio_total = ingresos_total / unidades_total if unidades_total else None
    mensual_medio = unidades / n_meses
    mensual_medio_total = unidades_total / meses_total

    mensual = (
        filtrado.groupby("date_block_num")
        .agg(unidades=("unidades", "sum"), ingresos=("ingresos", "sum"))
        .sort_index()
    )
    serie_unidades = [float(v) for v in mensual["unidades"]]
    serie_acumulada = [float(v) for v in mensual["unidades"].cumsum()]
    serie_ingresos = [float(v) for v in mensual["ingresos"]]
    serie_precio = [
        float(i / u) if u else 0.0
        for i, u in zip(mensual["ingresos"], mensual["unidades"], strict=False)
    ]
    serie_tiendas = [
        float(v)
        for v in filtrado.groupby("date_block_num")["shop_id"]
        .nunique()
        .sort_index()
    ]

    if filtrado.empty:
        lider, ciudad, peso = "sin datos", "sin datos", None
    else:
        por_tienda = filtrado.groupby("shop_id")["unidades"].sum()
        mejor = int(por_tienda.idxmax())
        lider = nombres.get(mejor, str(mejor))
        ciudad = ciudades.get(mejor, lider)
        peso = float(por_tienda.max() / unidades * 100) if unidades else None

    return [
        {
            "titulo": "Unidades vendidas",
            "valor": unidades,
            "formato": "compacto",
            "delta": variacion(unidades, unidades_total),
            "icono": ":material/shopping_cart:",
            "nota": "frente al total histórico",
            "ayuda": f"{unidades:,.0f} unidades en {n_meses} meses",
            "serie": serie_acumulada,
        },
        {
            "titulo": "Ingresos",
            "valor": ingresos,
            "formato": "moneda_compacta",
            "delta": variacion(ingresos, ingresos_total),
            "icono": ":material/payments:",
            "nota": "frente al total histórico",
            "ayuda": f"{ingresos:,.2f} rublos",
            "serie": serie_ingresos,
        },
        {
            "titulo": "Ventas mensuales promedio",
            "valor": mensual_medio,
            "formato": "compacto",
            "delta": variacion(mensual_medio, mensual_medio_total),
            "icono": ":material/calendar_month:",
            "nota": "frente al promedio mensual histórico",
            "ayuda": (
                f"{unidades:,.0f} unidades repartidas en {n_meses} meses"
            ),
            "serie": serie_unidades,
        },
        {
            # El valor es la ciudad y no el nombre completo de la tienda:
            # "Moscu - CC MEGA Tioply Stan II" no cabe a tamano de cifra y
            # Streamlit lo cortaria con puntos suspensivos. El nombre
            # entero va debajo, donde si cabe.
            "titulo": "Tienda con más ventas",
            "valor": ciudad,
            "formato": "texto",
            "delta": None,
            "icono": ":material/storefront:",
            "nota": (
                f"{lider} · {formato.decimal(peso, 1)} % de las unidades"
                if peso is not None
                else "sin datos en el filtro"
            ),
            "ayuda": lider,
            "serie": serie_tiendas,
        },
        # Quinto, fuera de los cuatro que enumera el enunciado: el precio
        # medio explica buena parte del movimiento de los ingresos cuando
        # las unidades apenas se mueven, y sin el ese cruce no se ve.
        {
            "titulo": "Precio medio por unidad",
            "valor": precio,
            "formato": "moneda",
            "delta": (
                variacion(precio, precio_total)
                if precio is not None and precio_total
                else None
            ),
            "icono": ":material/sell:",
            "nota": "frente al precio medio histórico",
            "ayuda": "Ingresos entre unidades del subconjunto filtrado",
            "serie": serie_precio,
        },
    ]


# ------------------------------------------------------------ agregaciones
def por_mes(filtrado: pd.DataFrame, meses: pd.DataFrame) -> pd.DataFrame:
    """Serie mensual de unidades e ingresos.

    Args:
        filtrado: Panel filtrado.
        meses: Catalogo de meses, para la etiqueta legible.

    Returns:
        Una fila por mes, ordenada en el tiempo.
    """
    serie = filtrado.groupby("date_block_num", as_index=False).agg(
        unidades=("unidades", "sum"), ingresos=("ingresos", "sum")
    )
    return serie.merge(meses, on="date_block_num", how="left").sort_values(
        "date_block_num"
    )


def por_tienda(
    filtrado: pd.DataFrame, tiendas: pd.DataFrame, tope: int
) -> pd.DataFrame:
    """Unidades por tienda, de mayor a menor.

    Args:
        filtrado: Panel filtrado.
        tiendas: Catalogo de tiendas.
        tope: Cuantas tiendas se ensenan antes de plegar el resto.

    Returns:
        Una fila por tienda, con el resto agrupado en `Otras`.
    """
    serie = (
        filtrado.groupby("shop_id", as_index=False)["unidades"]
        .sum()
        .merge(
            tiendas[["shop_id", "nombre_es", "ciudad"]],
            on="shop_id",
            how="left",
        )
        .sort_values("unidades", ascending=False)
    )
    return _plegar(serie, "nombre_es", tope, "Otras tiendas")


def por_categoria(
    filtrado: pd.DataFrame, categorias: pd.DataFrame, tope: int
) -> pd.DataFrame:
    """Unidades por categoria, de mayor a menor.

    Args:
        filtrado: Panel filtrado.
        categorias: Catalogo de categorias.
        tope: Cuantas categorias se ensenan.

    Returns:
        Una fila por categoria, con el resto agrupado.
    """
    serie = (
        filtrado.groupby("item_category_id", as_index=False)["unidades"]
        .sum()
        .merge(
            categorias[["item_category_id", "nombre_es"]],
            on="item_category_id",
            how="left",
        )
        .sort_values("unidades", ascending=False)
    )
    return _plegar(serie, "nombre_es", tope, "Otras categorías")


def top_productos(
    filtrado: pd.DataFrame, productos: pd.DataFrame, tope: int
) -> pd.DataFrame:
    """Los productos mas vendidos.

    Args:
        filtrado: Panel filtrado.
        productos: Catalogo de productos.
        tope: Cuantos productos se ensenan.

    Returns:
        Una fila por producto, con el nombre recortado para que quepa.
    """
    serie = (
        filtrado.groupby("item_id", as_index=False)["unidades"]
        .sum()
        .sort_values("unidades", ascending=False)
        .head(tope)
        .merge(
            productos[["item_id", "nombre_original"]], on="item_id", how="left"
        )
    )
    serie["nombre_es"] = [
        f"{str(n)[:30]}... ({i})" if len(str(n)) > 30 else f"{n} ({i})"
        for n, i in zip(
            serie["nombre_original"], serie["item_id"], strict=False
        )
    ]
    serie["agregada"] = False
    return serie


def mapa_de_calor(
    filtrado: pd.DataFrame,
    categorias: pd.DataFrame,
    meses: pd.DataFrame,
    tope: int,
) -> pd.DataFrame:
    """Peso de cada mes dentro de cada categoria, en formato ancho.

    Se usa la categoria y no la tienda porque son menos filas y la lectura
    de negocio es mas directa: que se vende y cuando.

    **Cada fila se normaliza a su propio maximo**, y el valor que se
    devuelve es el porcentaje que representa ese mes sobre el mejor mes de
    la categoria. Sin normalizar, el mapa no se lee: las ventas estan tan
    concentradas que la categoria lider se lleva todo el rango de color y
    las otras catorce filas quedan en un unico tono plano. Comparar
    magnitudes entre categorias ya lo hace la grafica de barras; lo que
    esta tabla responde es *cuando* vende cada una, y eso es precisamente
    lo que la normalizacion deja ver.

    Args:
        filtrado: Panel filtrado.
        categorias: Catalogo de categorias.
        meses: Catalogo de meses.
        tope: Cuantas categorias entran en el mapa.

    Returns:
        Una tabla con las categorias en el indice, los meses en columnas y
        el porcentaje sobre el mejor mes de cada categoria como valor.
    """
    mejores = (
        filtrado.groupby("item_category_id")["unidades"]
        .sum()
        .sort_values(ascending=False)
        .head(tope)
        .index
    )
    recorte = filtrado[filtrado["item_category_id"].isin(mejores)]
    tabla = (
        recorte.groupby(
            ["item_category_id", "date_block_num"], as_index=False
        )["unidades"]
        .sum()
        .merge(
            categorias[["item_category_id", "nombre_es"]],
            on="item_category_id",
            how="left",
        )
        .merge(
            meses[["date_block_num", "etiqueta"]],
            on="date_block_num",
            how="left",
        )
    )
    if tabla.empty:
        return pd.DataFrame()
    orden = (
        tabla.groupby("nombre_es")["unidades"]
        .sum()
        .sort_values()
        .index.tolist()
    )
    ancha = tabla.pivot_table(
        index="nombre_es",
        columns="date_block_num",
        values="unidades",
        aggfunc="sum",
        fill_value=0,
    )
    ancha = ancha.reindex(orden)
    maximos = ancha.max(axis=1).replace(0, 1)
    ancha = ancha.div(maximos, axis=0) * 100
    nombres = dict(
        zip(meses["date_block_num"], meses["etiqueta"], strict=False)
    )
    ancha.columns = [nombres.get(c, str(c)) for c in ancha.columns]
    return ancha


def estacionalidad(
    filtrado: pd.DataFrame, meses: pd.DataFrame
) -> pd.DataFrame:
    """Promedio de ventas por mes del ano.

    Args:
        filtrado: Panel filtrado.
        meses: Catalogo de meses.

    Returns:
        Doce filas, de enero a diciembre, con el promedio por mes.
    """
    unido = filtrado.merge(
        meses[["date_block_num", "mes", "anio"]],
        on="date_block_num",
        how="left",
    )
    if unido.empty:
        return pd.DataFrame(columns=["mes", "nombre", "unidades", "ingresos"])
    por_anio = unido.groupby(["mes", "anio"], as_index=False).agg(
        unidades=("unidades", "sum"), ingresos=("ingresos", "sum")
    )
    serie = (
        por_anio.groupby("mes", as_index=False)
        .agg(unidades=("unidades", "mean"), ingresos=("ingresos", "mean"))
        .sort_values("mes")
    )
    serie["nombre"] = [MESES_DEL_ANIO[int(m) - 1] for m in serie["mes"]]
    return serie


def tabla_de_detalle(
    filtrado: pd.DataFrame,
    tiendas: pd.DataFrame,
    categorias: pd.DataFrame,
    meses: pd.DataFrame,
    limite: int = 2000,
) -> pd.DataFrame:
    """Prepara la tabla desplegable con nombres legibles.

    Args:
        filtrado: Panel filtrado.
        tiendas: Catalogo de tiendas.
        categorias: Catalogo de categorias.
        meses: Catalogo de meses.
        limite: Cuantas filas devolver como maximo.

    Returns:
        Las filas de mayor venta, con columnas en espanol.
    """
    recorte = filtrado.sort_values("unidades", ascending=False).head(limite)
    tabla = (
        recorte.merge(
            meses[["date_block_num", "etiqueta"]],
            on="date_block_num",
            how="left",
        )
        .merge(tiendas[["shop_id", "nombre_es"]], on="shop_id", how="left")
        .merge(
            categorias[["item_category_id", "nombre_es"]],
            on="item_category_id",
            how="left",
            suffixes=("_tienda", "_cat"),
        )
    )
    tabla = tabla.rename(
        columns={
            "etiqueta": "Mes",
            "nombre_es_tienda": "Tienda",
            "nombre_es_cat": "Categoría",
            "item_id": "Producto (ID)",
            "unidades": "Unidades",
            "ingresos": "Ingresos",
        }
    )
    return tabla[
        ["Mes", "Tienda", "Categoría", "Producto (ID)", "Unidades", "Ingresos"]
    ]


def historial_del_par(
    panel: pd.DataFrame, shop_id: int, item_id: int, mes: int
) -> dict:
    """Lo que el pipeline deducira por su cuenta de un par tienda-producto.

    No se envia al API: el pipeline lo calcula por dentro. Se ensena para
    que el formulario explique en que se apoya la prediccion en vez de
    pedir datos que el modelo ignora.

    Args:
        panel: Panel completo.
        shop_id: Tienda elegida.
        item_id: Producto elegido.
        mes: Mes que se va a predecir.

    Returns:
        Los rezagos de los tres meses anteriores, la media de los tres, el
        total historico, el precio medio observado y la serie mensual
        completa hasta el mes que se predice, con ceros donde no hubo
        venta. Los ceros son dato: un mes sin ventas no es un hueco.
    """
    del_par = panel[
        (panel["shop_id"] == shop_id) & (panel["item_id"] == item_id)
    ]
    por_mes_ = dict(
        zip(del_par["date_block_num"], del_par["unidades"], strict=False)
    )
    rezagos = [float(por_mes_.get(mes - k, 0.0)) for k in (1, 2, 3)]
    unidades = float(del_par["unidades"].sum())
    ingresos = float(del_par["ingresos"].sum())
    return {
        "rezagos": rezagos,
        "media_3": sum(rezagos) / 3,
        "meses_con_venta": len(del_par),
        "unidades_historicas": unidades,
        "precio_medio": ingresos / unidades if unidades else None,
        "serie": [float(por_mes_.get(b, 0.0)) for b in range(mes)],
    }


def _plegar(
    serie: pd.DataFrame, columna: str, tope: int, etiqueta: str
) -> pd.DataFrame:
    """Deja las primeras filas y agrupa el resto bajo una sola etiqueta.

    Una grafica con sesenta barras no se lee. Plegar el resto es honesto
    mientras se diga cuantas se plegaron, y lo dice la propia etiqueta.

    Args:
        serie: Tabla ordenada de mayor a menor.
        columna: Columna con el nombre que se ensena.
        tope: Cuantas filas se conservan.
        etiqueta: Texto de la fila agrupada.

    Returns:
        La tabla plegada, con una columna `agregada` que distingue la fila
        agrupada de las demas. La grafica la necesita: sumadas, las filas
        plegadas suelen superar a la mayor de las individuales, y ordenarla
        junto a ellas la pondria arriba del todo como si fuese la tienda
        que mas vende, que es justo lo que no es.
    """
    if len(serie) <= tope:
        salida = serie.copy()
        salida["agregada"] = False
        return salida
    cabeza = serie.head(tope).copy()
    cabeza["agregada"] = False
    resto = serie.tail(len(serie) - tope)
    agrupada = pd.DataFrame(
        [
            {
                columna: f"{etiqueta} ({len(resto)})",
                "unidades": float(resto["unidades"].sum()),
                "agregada": True,
            }
        ]
    )
    return pd.concat([cabeza, agrupada], ignore_index=True)


def par_tipico(panel: pd.DataFrame) -> tuple[int, int]:
    """Elige una combinacion representativa para abrir el formulario.

    El inciso 2.e.iii pide que el formulario arranque con "una combinacion
    tipica". El primer elemento del catalogo no lo es: suele ser un
    producto descatalogado en una tienda que cerro, y la prediccion que
    devuelve es cero, que es la peor primera impresion posible.

    Tipico aqui significa: la tienda que mas vende, y dentro de ella el par
    cuya venta total queda **en la mediana** de los pares con historial
    suficiente. No el que mas vende -- ese es un caso extremo igual que el
    que menos -- sino el del medio.

    Args:
        panel: Panel completo.

    Returns:
        El `shop_id` y el `item_id` elegidos.

    Raises:
        ValueError: Si el panel esta vacio.
    """
    if panel.empty:
        raise ValueError("El panel está vacío: no hay par típico que elegir")

    tienda = int(panel.groupby("shop_id")["unidades"].sum().idxmax())
    de_la_tienda = panel[panel["shop_id"] == tienda]
    por_par = de_la_tienda.groupby("item_id").agg(
        unidades=("unidades", "sum"), meses=("date_block_num", "nunique")
    )
    con_historial = por_par[por_par["meses"] >= 6]
    if con_historial.empty:
        con_historial = por_par

    ordenados = con_historial.sort_values("unidades")
    medio = ordenados.index[len(ordenados) // 2]
    return tienda, int(medio)


def observado(
    panel: pd.DataFrame, shop_id: int, item_id: int, mes: int
) -> float | None:
    """Unidades que ese par vendio de verdad en ese mes, si se sabe.

    Solo existe para los meses del historico. El mes 34 no tiene
    observacion -- es justamente el que no se vio nunca-- y entonces
    devuelve `None`.

    Sirve para lo unico que hace util pedir un mes pasado: poner la
    prediccion al lado de lo que ocurrio y ver cuanto se acerca.

    Args:
        panel: Panel completo.
        shop_id: Tienda.
        item_id: Producto.
        mes: `date_block_num` consultado.

    Returns:
        Las unidades observadas, `0.0` si el par existe en el panel pero
        no vendio ese mes, o `None` si el mes esta fuera del historico.
    """
    if mes not in set(panel["date_block_num"]):
        return None
    fila = panel[
        (panel["shop_id"] == shop_id)
        & (panel["item_id"] == item_id)
        & (panel["date_block_num"] == mes)
    ]
    return float(fila["unidades"].sum())


def etiquetas_de_mes(meses: pd.DataFrame) -> dict[int, str]:
    """Nombre legible de cada mes, por `date_block_num`.

    Args:
        meses: Catalogo de meses.

    Returns:
        Un texto por bloque, por ejemplo `34` a `nov 2015`.
    """
    return {
        int(b): str(e)
        for b, e in zip(
            meses["date_block_num"], meses["etiqueta"], strict=False
        )
    }
