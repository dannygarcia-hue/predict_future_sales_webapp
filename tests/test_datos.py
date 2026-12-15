"""Pruebas de la capa de datos.

Se concentran en lo que seria facil romper sin que se note en pantalla:
el plegado, la normalizacion del mapa de calor y los rezagos del
formulario. Un color mal puesto salta a la vista; un rezago mal calculado
no, y ese es el que acaba en la prediccion.
"""

import pandas as pd
import pytest

from services import datos


def test_filtrar_sin_criterios_devuelve_todo(panel):
    """Sin filtros no se pierde ninguna fila."""
    assert len(datos.filtrar(panel)) == len(panel)


def test_filtrar_por_tienda_y_rango(panel):
    """Los tres filtros se componen y el rango incluye los extremos."""
    r = datos.filtrar(panel, tiendas=[1], meses=(0, 11))
    assert set(r["shop_id"]) == {1}
    assert r["date_block_num"].between(0, 11).all()
    assert len(r) == 3


def test_filtrar_vacio_no_es_error(panel):
    """Una combinacion sin datos devuelve una tabla vacia, no una excepcion."""
    assert datos.filtrar(panel, tiendas=[99]).empty


def test_variacion_con_total_cero_es_nula():
    """Dividir entre cero no produce un infinito que acabe en pantalla."""
    assert datos.variacion(5.0, 0.0) is None


def test_variacion_signo():
    """Una caida se informa como negativa."""
    assert datos.variacion(50.0, 100.0) == pytest.approx(-50.0)


def test_kpis_son_los_cuatro_del_enunciado_mas_el_precio(panel, tiendas):
    """Los cuatro del inciso 2.d.iii van primero, en su orden.

    El quinto es un anadido nuestro y por eso va al final: quien compare
    la pantalla con el enunciado encuentra los cuatro seguidos.
    """
    k = datos.kpis(panel, panel, tiendas)
    assert [i["titulo"] for i in k] == [
        "Unidades vendidas",
        "Ingresos",
        "Ventas mensuales promedio",
        "Tienda con más ventas",
        "Precio medio por unidad",
    ]


def test_el_indicador_categorico_no_lleva_variacion(panel, tiendas):
    """El indicador categorico no inventa un porcentaje de variacion."""
    k = datos.kpis(panel, panel, tiendas)
    assert k[3]["formato"] == "texto"
    assert k[3]["delta"] is None


def test_el_promedio_mensual_es_la_media_de_su_propia_serie(panel, tiendas):
    """La minigrafica y la cifra cuentan lo mismo.

    Es la correspondencia que hace legible la tarjeta: la media de la
    curva de abajo **es** el numero de arriba.
    """
    promedio = next(
        i
        for i in datos.kpis(panel, panel, tiendas)
        if i["titulo"] == "Ventas mensuales promedio"
    )
    serie = promedio["serie"]
    assert promedio["valor"] == pytest.approx(sum(serie) / len(serie))


def test_el_total_es_el_final_de_su_propia_serie(panel, tiendas):
    """La serie del total acumula, asi que termina en el total."""
    total = datos.kpis(panel, panel, tiendas)[0]
    assert total["valor"] == pytest.approx(total["serie"][-1])


def test_kpis_sin_filtrar_no_tienen_variacion(panel, tiendas):
    """Comparado consigo mismo, el total no se desvia."""
    k = datos.kpis(panel, panel, tiendas)
    assert k[0]["delta"] == pytest.approx(0.0)


def test_kpis_con_panel_vacio_no_rompen(panel, tiendas):
    """Un filtro sin resultados no revienta el calculo de indicadores."""
    k = datos.kpis(panel.head(0), panel, tiendas)
    assert k[3]["valor"] == "sin datos"


def test_por_mes_ordena_en_el_tiempo(panel, meses):
    """La serie mensual sale ordenada, no por orden de aparicion."""
    serie = datos.por_mes(panel, meses)
    assert list(serie["date_block_num"]) == sorted(serie["date_block_num"])


def test_plegado_marca_la_fila_agrupada(panel, tiendas):
    """La fila agrupada queda marcada para que la grafica la distinga."""
    serie = datos.por_tienda(panel, tiendas, tope=1)
    assert serie["agregada"].sum() == 1
    assert "(1)" in serie.loc[serie["agregada"], "nombre_es"].iloc[0]


def test_sin_plegado_la_columna_existe_igual(panel, tiendas):
    """La columna `agregada` esta tambien cuando no se pliega nada.

    Si faltara, la grafica fallaria justo en el caso facil.
    """
    serie = datos.por_tienda(panel, tiendas, tope=10)
    assert "agregada" in serie.columns
    assert not serie["agregada"].any()


def test_plegado_conserva_el_total(panel, tiendas):
    """Plegar agrupa, no descarta."""
    serie = datos.por_tienda(panel, tiendas, tope=1)
    assert serie["unidades"].sum() == pytest.approx(panel["unidades"].sum())


def test_nombres_largos_de_producto_se_recortan(panel, productos):
    """Un nombre largo no puede invadir la grafica de al lado."""
    serie = datos.top_productos(panel, productos, tope=5)
    assert all(len(n) <= 45 for n in serie["nombre_es"])
    assert all("(" in n for n in serie["nombre_es"])


def test_mapa_de_calor_normaliza_cada_fila_a_cien(panel, categorias, meses):
    """Cada categoria llega a 100 en su mejor mes, y ninguna lo supera."""
    tabla = datos.mapa_de_calor(panel, categorias, meses, tope=10)
    assert tabla.max(axis=1).eq(100.0).all()
    assert tabla.values.min() >= 0.0


def test_mapa_de_calor_vacio_devuelve_tabla_vacia(panel, categorias, meses):
    """Sin filas no hay mapa, y eso no es un error."""
    assert datos.mapa_de_calor(panel.head(0), categorias, meses, tope=10).empty


def test_estacionalidad_promedia_entre_anios(panel, meses):
    """El promedio es por ano, no la suma de todos los eneros.

    En el panel de prueba enero aparece tres veces: bloque 0 (2013, 5+3 =
    8 unidades), bloque 12 (2014, 4) y bloque 24 (2015, 8). El promedio es
    20/3, no la suma 20. Es la diferencia entre "cuanto se vendio en todos
    los eneros juntos" y "cuanto vende un enero", que es lo que la grafica
    dice que ensena.
    """
    serie = datos.estacionalidad(panel, meses)
    enero = serie[serie["mes"] == 1]
    assert enero["unidades"].iloc[0] == pytest.approx(20 / 3)


def test_estacionalidad_vacia_tiene_las_columnas(panel, meses):
    """Una serie vacia conserva su forma, para no romper la grafica."""
    serie = datos.estacionalidad(panel.head(0), meses)
    assert list(serie.columns) == ["mes", "nombre", "unidades", "ingresos"]


def test_historial_toma_los_tres_meses_anteriores(panel):
    """Los rezagos son los meses 11, 10 y 9 cuando se predice el 12."""
    h = datos.historial_del_par(panel, shop_id=1, item_id=30, mes=12)
    assert h["rezagos"] == [2.0, 0.0, 0.0]
    assert h["media_3"] == pytest.approx(2 / 3)


def test_historial_de_un_par_sin_ventas(panel):
    """Un par que nunca vendio no produce una division entre cero."""
    h = datos.historial_del_par(panel, shop_id=2, item_id=999, mes=34)
    assert h["meses_con_venta"] == 0
    assert h["precio_medio"] is None


def test_etiqueta_de_producto_lleva_el_id(productos):
    """La etiqueta incluye el ID porque los nombres se repiten."""
    etiquetas = datos.etiqueta_de_producto(productos)
    assert etiquetas[10].endswith("(10)")


def test_cargar_dice_que_archivo_falta(tmp_path):
    """El error nombra los archivos que faltan, no solo que algo fallo."""
    with pytest.raises(FileNotFoundError, match=r"panel_mensual\.parquet"):
        datos.cargar(tmp_path)


def test_tabla_de_detalle_tiene_columnas_en_espanol(
    panel, tiendas, categorias, meses
):
    """La tabla que ve el usuario no ensena nombres de columna tecnicos."""
    tabla = datos.tabla_de_detalle(panel, tiendas, categorias, meses)
    assert list(tabla.columns) == [
        "Mes",
        "Tienda",
        "Categoría",
        "Producto (ID)",
        "Unidades",
        "Ingresos",
    ]
    assert isinstance(tabla, pd.DataFrame)


def test_par_tipico_elige_la_tienda_que_mas_vende(panel):
    """El formulario no arranca con una tienda marginal."""
    tienda, _ = datos.par_tipico(panel)
    mejor = int(panel.groupby("shop_id")["unidades"].sum().idxmax())
    assert tienda == mejor


def test_par_tipico_es_un_par_que_existe(panel):
    """El valor inicial corresponde a una combinacion con historial.

    Si arrancase con un par que nunca existio, la primera prediccion que
    ve el usuario seria cero, y pareceria que el modelo no funciona.
    """
    tienda, producto = datos.par_tipico(panel)
    existe = panel[
        (panel["shop_id"] == tienda) & (panel["item_id"] == producto)
    ]
    assert not existe.empty


def test_par_tipico_no_es_el_extremo(panel):
    """Se toma la mediana, no el maximo: un superventas no es tipico."""
    tienda, producto = datos.par_tipico(panel)
    de_la_tienda = panel[panel["shop_id"] == tienda]
    por_par = de_la_tienda.groupby("item_id")["unidades"].sum()
    if len(por_par) > 2:
        assert producto != int(por_par.idxmax())


def test_par_tipico_con_panel_vacio_falla_claro():
    """Sin datos no hay par tipico, y se dice en vez de devolver basura."""
    vacio = pd.DataFrame(
        columns=[
            "date_block_num",
            "shop_id",
            "item_id",
            "unidades",
            "ingresos",
            "item_category_id",
        ]
    )
    with pytest.raises(ValueError, match="vacío"):
        datos.par_tipico(vacio)


def test_cada_indicador_trae_su_propia_serie(panel, tiendas):
    """Cinco minigraficas distintas, no la misma curva repetida.

    Dos tarjetas con la misma curva debajo se leen como un error de la
    aplicacion, aunque las cifras de arriba sean correctas.
    """
    series = [tuple(k["serie"]) for k in datos.kpis(panel, panel, tiendas)]
    assert all(series)
    assert len(set(series)) == len(series)


def test_el_historial_devuelve_un_valor_por_mes(panel):
    """La serie del par cubre todos los meses previos, con ceros.

    Un mes sin ventas es un cero, no un hueco: si se omitiera, la curva
    uniria dos meses distantes con una recta y se leeria como si entre
    medias hubiese habido venta.
    """
    h = datos.historial_del_par(panel, shop_id=1, item_id=10, mes=12)
    assert len(h["serie"]) == 12
    assert h["serie"][0] == 5.0
    assert h["serie"][2] == 0.0


def test_el_indicador_de_tienda_lider_cabe_en_la_tarjeta(panel, tiendas):
    """El valor es la ciudad, no el nombre entero de la tienda.

    "Moscu - CC MEGA Tioply Stan II" no cabe a tamano de cifra y Streamlit
    lo cortaria con puntos suspensivos. El nombre completo va en la linea
    de debajo, donde si cabe.
    """
    lider = datos.kpis(panel, panel, tiendas)[3]
    assert lider["valor"] in set(tiendas["ciudad"])
    assert lider["nota"].startswith(
        tiendas.set_index("shop_id").loc[1, "nombre_es"]
    )


def test_las_cifras_grandes_se_piden_abreviadas(panel, tiendas):
    """Unidades e ingresos usan el formato compacto, no el entero."""
    indicadores = datos.kpis(panel, panel, tiendas)
    assert indicadores[0]["formato"] == "compacto"
    assert indicadores[1]["formato"] == "moneda_compacta"


def test_observado_devuelve_lo_que_de_verdad_paso(panel):
    """Un mes del historico tiene valor observado."""
    assert datos.observado(panel, 1, 10, 0) == pytest.approx(5.0)


def test_observado_de_un_par_sin_venta_ese_mes_es_cero(panel):
    """Cero es un dato: ese mes existe y ese par no vendio.

    En el panel de prueba el mes 11 existe -- hay otra venta en el -- y
    el par 1/10 no aparece. Eso es un cero, no la falta de informacion
    que devuelve un mes fuera del historico.
    """
    assert datos.observado(panel, 1, 10, 11) == pytest.approx(0.0)


def test_observado_fuera_del_historico_es_nulo(panel):
    """El mes que se predice no tiene observacion, y se dice con `None`.

    Devolver cero diria que no vendio nada, cuando lo cierto es que
    todavia no se sabe. La aplicacion ensena la comparacion solo cuando
    esto no es `None`.
    """
    assert datos.observado(panel, 1, 10, 34) is None


def test_los_rezagos_se_toman_del_mes_pedido(panel):
    """Pedir otro mes mueve la ventana de rezagos con el.

    Es lo que hace que el selector de mes sea un control de verdad y no
    una leyenda: cambia los tres meses en los que se apoya el modelo.
    """
    uno = datos.historial_del_par(panel, 1, 10, mes=2)
    otro = datos.historial_del_par(panel, 1, 10, mes=12)
    assert uno["rezagos"] != otro["rezagos"]
    assert len(uno["serie"]) == 2
    assert len(otro["serie"]) == 12


def test_etiquetas_de_mes_cubren_el_mes_que_se_predice(meses):
    """El catalogo llega hasta el 34, que es el mes de la prevision."""
    etiquetas = datos.etiquetas_de_mes(meses)
    assert etiquetas[0] == "ene 2013"
    assert etiquetas[34] == "nov 2015"
