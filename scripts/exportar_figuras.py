"""Exporta las cinco graficas a PNG, en los dos temas, para mirarlas.

Un validador de paleta comprueba contrastes; no comprueba si una etiqueta
se solapa con la de al lado, si un titulo se corta o si una barra sale del
area. Eso solo se ve mirando la figura, y para mirarla hay que renderizarla
fuera del navegador.

Las figuras se construyen con los datos reales y sin filtros, que es el
caso con mas filas y por tanto el peor para el solapamiento de etiquetas.

Uso:
    python -m scripts.exportar_figuras
"""

from pathlib import Path

from components import graficas
from core import config
from services import datos

SALIDA = Path(__file__).resolve().parents[1] / "revision"


def main() -> None:
    """Construye las cinco graficas en los dos temas y las guarda."""
    SALIDA.mkdir(exist_ok=True)
    d = datos.cargar(config.CARPETA_DATOS)
    tope = config.TOPE_DE_BARRAS

    series = {
        "evolucion": datos.por_mes(d.panel, d.meses),
        "tiendas": datos.por_tienda(d.panel, d.tiendas, tope),
        "categorias": datos.por_categoria(d.panel, d.categorias, tope),
        "productos": datos.top_productos(d.panel, d.productos, tope),
        "calor": datos.mapa_de_calor(d.panel, d.categorias, d.meses, tope),
        "estacional": datos.estacionalidad(d.panel, d.meses),
    }

    # La sexta figura no esta en el dashboard: es la del modal de
    # prediccion. Se exporta igual, porque la regla es mirar **todas** las
    # graficas, y una que solo aparece dentro de un modal es justo la que
    # menos ojos recibe.
    tienda, producto = datos.par_tipico(d.panel)
    par = datos.historial_del_par(
        d.panel, tienda, producto, config.MES_A_PREDECIR
    )
    etiquetas = (
        d.meses.sort_values("date_block_num")["etiqueta"]
        .head(config.MES_A_PREDECIR)
        .tolist()
    )

    for tema in ("claro", "oscuro"):
        color = config.paleta(tema)
        figuras = {
            "1_evolucion": graficas.evolucion_mensual(
                series["evolucion"], color, "Evolución mensual de las ventas"
            ),
            "2_tiendas": graficas.ventas_por_tienda(
                series["tiendas"], color, "Ventas por tienda"
            ),
            "3_categorias_productos": graficas.categorias_y_productos(
                series["categorias"],
                series["productos"],
                color,
                "Ventas por categoría y producto",
            ),
            "4_mapa_de_calor": graficas.mapa_de_calor(
                series["calor"], color, "Estacionalidad por categoría"
            ),
            "5_estacionalidad": graficas.estacionalidad(
                series["estacional"], color, "Promedio por mes del año"
            ),
            "6_prediccion_en_contexto": graficas.prediccion_en_contexto(
                par["serie"],
                etiquetas,
                par["media_3"],
                "nov 2015",
                color,
            ),
        }
        for nombre, figura in figuras.items():
            destino = SALIDA / f"{nombre}_{tema}.png"
            figura.write_image(
                destino, width=1280, height=figura.layout.height, scale=1
            )
            print(f"  {destino.name}")


if __name__ == "__main__":
    main()
