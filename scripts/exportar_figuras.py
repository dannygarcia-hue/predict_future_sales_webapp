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

    for tema in ("claro", "oscuro"):
        color = config.paleta(tema)
        figuras = {
            "1_evolucion": graficas.evolucion_mensual(
                series["evolucion"], color
            ),
            "2_tiendas": graficas.ventas_por_tienda(series["tiendas"], color),
            "3_categorias_productos": graficas.categorias_y_productos(
                series["categorias"], series["productos"], color
            ),
            "4_mapa_de_calor": graficas.mapa_de_calor(series["calor"], color),
            "5_estacionalidad": graficas.estacionalidad(
                series["estacional"], color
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
