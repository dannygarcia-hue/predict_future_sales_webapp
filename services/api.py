"""Cliente del API de prediccion.

Esta capa traduce los tres modos de fallo del inciso 2.g a excepciones
distintas, para que la vista pueda decir que paso en lugar de ensenar un
volcado tecnico: que el API no esta levantado no es lo mismo que que haya
rechazado los datos.

No importa Streamlit a proposito: asi se puede ejercitar sin servidor, y
las pruebas no dependen de que el API este corriendo.
"""

from dataclasses import dataclass
from datetime import datetime

import requests

FORMATO_API = "%Y-%m-%d %H:%M:%S"
FORMATO_PANTALLA = "%d/%m/%Y - %H:%M:%S"


class ErrorDeApi(Exception):
    """Raiz de los fallos al hablar con el API."""


class ApiNoDisponible(ErrorDeApi):
    """El API no respondio: no esta levantado o la direccion es otra."""


class ApiTardoDemasiado(ErrorDeApi):
    """El API acepto la conexion pero no contesto a tiempo."""


class DatosRechazados(ErrorDeApi):
    """El API devolvio 422: el cuerpo no cumple su contrato."""


class RespuestaInesperada(ErrorDeApi):
    """El API contesto algo que no encaja con lo que declara."""


@dataclass(frozen=True)
class Prediccion:
    """Una prediccion ya lista para ensenar.

    Attributes:
        uuid: Identificador de la solicitud.
        unidades: Unidades estimadas, o `None` si esa fila fallo.
        fecha: Fecha y hora en formato `dd/mm/aaaa - HH:mm:ss`.
        error: Motivo del fallo de la fila, o `None`.
    """

    uuid: str
    unidades: float | None
    fecha: str
    error: str | None = None


def a_json(valor) -> int | float | None:
    """Convierte un valor de pandas o numpy a un tipo serializable.

    `numpy.int64` no es serializable por el modulo `json`, y el error que
    produce aparece lejos de donde se origino.

    Args:
        valor: Valor a convertir.

    Returns:
        Un `int`, un `float` o `None`.
    """
    if valor is None or valor == "NA":
        return None
    if isinstance(valor, bool):
        return int(valor)
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return int(numero) if numero.is_integer() else numero


def formatear_fecha(texto: str) -> str:
    """Pasa la marca de tiempo del API al formato que pide el enunciado.

    Args:
        texto: Fecha tal como la devuelve el API.

    Returns:
        La fecha como `dd/mm/aaaa - HH:mm:ss`, o el texto original si no se
        puede interpretar.
    """
    try:
        return datetime.strptime(texto, FORMATO_API).strftime(FORMATO_PANTALLA)
    except (TypeError, ValueError):
        return str(texto)


def esta_vivo(url: str, espera: float = 3.0) -> bool:
    """Comprueba si el API responde y tiene el modelo cargado.

    Args:
        url: Direccion base del API.
        espera: Segundos antes de darlo por caido.

    Returns:
        `True` si responde 200 y declara el modelo cargado.
    """
    try:
        respuesta = requests.get(f"{url}/health", timeout=espera)
    except requests.RequestException:
        return False
    if respuesta.status_code != 200:
        return False
    try:
        return bool(respuesta.json().get("modelo_cargado"))
    except ValueError:
        return False


def predecir_una(url: str, par: dict, espera: float) -> Prediccion:
    """Pide la prediccion de un solo par tienda-producto.

    Args:
        url: Direccion base del API.
        par: Cuerpo con `shop_id`, `item_id` y `date_block_num`.
        espera: Segundos de espera maxima.

    Returns:
        La prediccion.

    Raises:
        ApiNoDisponible: Si no se pudo conectar.
        ApiTardoDemasiado: Si se agoto la espera.
        DatosRechazados: Si el API respondio 422.
        RespuestaInesperada: Si respondio otra cosa, o un cuerpo incompleto.
    """
    cuerpo = _pedir(f"{url}/predict_one_row", par, espera)
    try:
        return Prediccion(
            uuid=str(cuerpo["uuid"]),
            unidades=float(cuerpo["item_cnt_month"]),
            fecha=formatear_fecha(cuerpo["timestamp"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise RespuestaInesperada(
            f"El API respondió 200 pero falta algo en el cuerpo: {error}"
        ) from error


def predecir_varias(
    url: str, pares: list[dict], espera: float
) -> list[Prediccion]:
    """Pide la prediccion de un lote de pares.

    Args:
        url: Direccion base del API.
        pares: Un cuerpo por par.
        espera: Segundos de espera maxima.

    Returns:
        Una prediccion por par, en el mismo orden que se enviaron.

    Raises:
        ApiNoDisponible: Si no se pudo conectar.
        ApiTardoDemasiado: Si se agoto la espera.
        DatosRechazados: Si el API respondio 422.
        RespuestaInesperada: Si el numero de resultados no coincide.
    """
    cuerpo = _pedir(f"{url}/predict_multiple_rows", pares, espera)
    if not isinstance(cuerpo, list) or len(cuerpo) != len(pares):
        raise RespuestaInesperada(
            "El API devolvió un número de resultados distinto del enviado"
        )
    resultados = []
    for fila in cuerpo:
        valor = fila.get("item_cnt_month")
        resultados.append(
            Prediccion(
                uuid=str(fila.get("uuid", "")),
                # Un precio nulo nunca se convierte en cero: el API lo deja
                # vacio justamente para que nadie lo sume por accidente.
                unidades=None if valor is None else float(valor),
                fecha=formatear_fecha(fila.get("timestamp", "")),
                error=fila.get("error"),
            )
        )
    return resultados


def _pedir(destino: str, cuerpo, espera: float):
    """Envia una peticion y traduce cada modo de fallo.

    Args:
        destino: URL completa del endpoint.
        cuerpo: Objeto que se envia como JSON.
        espera: Segundos de espera maxima.

    Returns:
        El cuerpo de la respuesta, ya deserializado.

    Raises:
        ApiNoDisponible: Si no se pudo conectar.
        ApiTardoDemasiado: Si se agoto la espera.
        DatosRechazados: Si el API respondio 422.
        RespuestaInesperada: Para cualquier otro codigo o cuerpo ilegible.
    """
    try:
        respuesta = requests.post(destino, json=cuerpo, timeout=espera)
    except requests.Timeout as error:
        raise ApiTardoDemasiado(
            f"El API no contestó en {espera:.0f} segundos"
        ) from error
    except requests.ConnectionError as error:
        raise ApiNoDisponible("No se pudo conectar con el API") from error
    except requests.RequestException as error:
        raise RespuestaInesperada(str(error)) from error

    if respuesta.status_code == 422:
        raise DatosRechazados(_motivo(respuesta))
    if respuesta.status_code != 200:
        raise RespuestaInesperada(
            f"El API respondió {respuesta.status_code}: {_motivo(respuesta)}"
        )
    try:
        return respuesta.json()
    except ValueError as error:
        raise RespuestaInesperada(
            "El API respondió algo que no es JSON"
        ) from error


def _motivo(respuesta: requests.Response) -> str:
    """Extrae del 422 una frase que identifique el par y la columna.

    Args:
        respuesta: Respuesta del API.

    Returns:
        El motivo en texto legible.
    """
    try:
        detalle = respuesta.json().get("detail")
    except ValueError:
        return respuesta.text[:200]
    if isinstance(detalle, str):
        return detalle
    if isinstance(detalle, list):
        partes = []
        for item in detalle:
            sitio = [str(p) for p in item.get("loc", []) if p != "body"]
            lugar = _nombrar(sitio)
            partes.append(f"{lugar}: {item.get('msg', 'dato inválido')}")
        return "; ".join(partes)
    return str(detalle)


def _nombrar(sitio: list[str]) -> str:
    """Convierte la ruta del error de Pydantic en algo legible.

    En un lote, `['2', 'item_id']` se lee mejor como `Par 3, item_id`.

    Args:
        sitio: Ruta del error, sin el prefijo `body`.

    Returns:
        El lugar del error en lenguaje de la aplicacion.
    """
    if not sitio:
        return "el cuerpo"
    if sitio[0].isdigit():
        par = f"Par {int(sitio[0]) + 1}"
        return f"{par}, {'.'.join(sitio[1:])}" if len(sitio) > 1 else par
    return ".".join(sitio)
