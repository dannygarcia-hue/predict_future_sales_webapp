"""Rutas, URL del API, menu, textos y paleta.

Todo lo que no es logica vive aqui, para que cambiar un color, una etiqueta
o la direccion del API no obligue a tocar una vista.
"""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_DATOS = Path(os.getenv("CARPETA_DATOS", RAIZ / "data"))

# El inciso 2.a fija el nombre de la variable y el valor por defecto.
URL_API = os.getenv("SALES_API_URL", "http://127.0.0.1:8000")
ESPERA_SEGUNDOS = float(os.getenv("ESPERA_API", "30"))

# El enunciado permite de 1 a 8 pares en la matriz (inciso 2.f.iii).
MINIMO_DE_PARES = 1
MAXIMO_DE_PARES = 8

# Mes que se predice por omision: 34 = noviembre de 2015, el primero sin
# datos observados.
MES_A_PREDECIR = 34

# Primer mes que tiene sentido pedir. El pipeline se apoya en los rezagos
# de los tres meses anteriores; por debajo del 3 no existen y la
# prediccion se construye sobre ceros que no son datos, sino ausencia de
# datos. Elegir el mes 1 no daria un error: daria una cifra sin respaldo,
# que es peor.
MES_MINIMO = 3

# Cuantas barras se dibujan antes de plegar el resto en "Otras".
TOPE_DE_BARRAS = 15

TITULO = "Predict Future Sales"
SUBTITULO = "Analítica y previsión de ventas"

PAGINAS = (
    {
        "clave": "dashboard",
        "icono": ":material/bar_chart:",
        "nombre": "Dashboard",
        "frase": "Analítica de las ventas históricas",
    },
    {
        "clave": "prediccion",
        "icono": ":material/insights:",
        "nombre": "Predicción",
        "frase": "Estimación con el API, una o varias combinaciones",
    },
)

# ---------------------------------------------------------------- paleta
# Paleta de referencia de la guia de visualizacion, adoptada sin retocar
# junto con sus superficies exactas, que es lo que hace que sus medidas de
# contraste sigan siendo validas aqui. Se usan los dos primeros tonos, que
# estan dentro del subconjunto certificado para todos los pares: peor par
# con deficiencia de color 12.6 en claro y 12.8 en oscuro (OKLab x100,
# umbral 8), y 23.0 / 19.4 en vision normal (umbral 15).
#
# Un tono no se "ajusta para que combine": si se retoca, la medicion deja
# de aplicar.
PALETA = {
    "claro": {
        "superficie": "#ffffff",
        "plano": "#f9f9f9",
        "tinta": "#191919",
        "tinta_suave": "#666666",
        "rejilla": "#e7e7e7",
        "eje": "#c2c2c2",
        "borde": "rgba(11,11,11,0.10)",
        "serie_1": "#257de0",
        "serie_2": "#f47230",
        # Tono de reposo de las lineas de tendencia: el paso de la rampa
        # que mas se acerca a la superficie sin desaparecer en ella.
        "atenuado": "#9dc8f7",
        # Colores de estado. Son los de la guia y **no** se reutiliza
        # ninguno de serie: un color de estado nunca puede hacerse pasar
        # por una serie, ni al reves.
        "exito": "#006c10",
        "peligro": "#dc3c3d",
        "rampa": [
            "#cce3fd",
            "#9dc8f7",
            "#6aabf1",
            "#338ced",
            "#2370cd",
            "#1b64be",
            "#0f4a96",
            "#0e3d7e",
        ],
    },
    "oscuro": {
        "superficie": "#191919",
        "plano": "#0b0b0b",
        "tinta": "#efefef",
        "tinta_suave": "#9c9c9c",
        "rejilla": "#303030",
        "eje": "#474747",
        "borde": "rgba(255,255,255,0.10)",
        "serie_1": "#338ced",
        "serie_2": "#e76624",
        "atenuado": "#0f4a96",
        "exito": "#53c556",
        "peligro": "#dc3c3d",
        "rampa": [
            "#0e3d7e",
            "#0f4a96",
            "#1b64be",
            "#2370cd",
            "#338ced",
            "#6aabf1",
            "#9dc8f7",
            "#cce3fd",
        ],
    },
}


def paleta(tema: str) -> dict:
    """Devuelve la paleta del tema activo.

    Args:
        tema: `claro` u `oscuro`.

    Returns:
        El diccionario de colores correspondiente.
    """
    return PALETA.get(tema, PALETA["claro"])
