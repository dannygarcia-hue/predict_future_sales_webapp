"""Pruebas del cliente del API.

No levantan el API: lo que se prueba aqui es la traduccion, no el modelo.
Que un fallo de conexion llegue a la pantalla como "no se pudo conectar" y
no como una traza de `requests` es justamente lo que se puede romper sin
que ninguna prueba del otro repositorio lo note.
"""

import pytest
import requests

from services import api


class RespuestaFalsa:
    """Imita lo poco que el cliente le pide a una respuesta de requests."""

    def __init__(self, codigo: int, cuerpo=None, texto: str = ""):
        """Guarda lo que se va a devolver.

        Args:
            codigo: Codigo HTTP.
            cuerpo: Objeto que devolvera `.json()`; `None` para que falle.
            texto: Cuerpo en texto plano.
        """
        self.status_code = codigo
        self._cuerpo = cuerpo
        self.text = texto

    def json(self):
        """Devuelve el cuerpo o falla como lo haria requests.

        Returns:
            El cuerpo deserializado.

        Raises:
            ValueError: Si no hay cuerpo que deserializar.
        """
        if self._cuerpo is None:
            raise ValueError("no es JSON")
        return self._cuerpo


def _responder(monkeypatch, respuesta):
    """Hace que cualquier POST devuelva la respuesta dada.

    Args:
        monkeypatch: Utilidad de pytest.
        respuesta: Lo que debe devolver `requests.post`.
    """
    monkeypatch.setattr(api.requests, "post", lambda *a, **k: respuesta)


def _fallar(monkeypatch, excepcion):
    """Hace que cualquier POST lance la excepcion dada.

    Args:
        monkeypatch: Utilidad de pytest.
        excepcion: La excepcion que se lanzara.
    """

    def lanzar(*a, **k):
        raise excepcion

    monkeypatch.setattr(api.requests, "post", lanzar)


# ------------------------------------------------------- conversiones


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (3, 3),
        (3.0, 3),
        (3.5, 3.5),
        (True, 1),
        ("NA", None),
        (None, None),
        ("texto", None),
    ],
)
def test_a_json_convierte_lo_que_debe(entrada, esperado):
    """Los tipos de numpy y los vacios salen serializables."""
    assert api.a_json(entrada) == esperado


def test_formato_de_fecha_es_el_del_enunciado():
    """El enunciado pide `dd/mm/aaaa - HH:mm:ss`."""
    assert api.formatear_fecha("2026-12-08 19:30:05") == (
        "08/12/2026 - 19:30:05"
    )


def test_fecha_ilegible_se_ensena_tal_cual():
    """Una marca de tiempo rara no tumba la pantalla de resultados."""
    assert api.formatear_fecha("vaya") == "vaya"


# --------------------------------------------------- modos de fallo


def test_sin_conexion_se_traduce(monkeypatch):
    """Un fallo de red se cuenta en castellano, no con una traza."""
    _fallar(monkeypatch, requests.ConnectionError("boom"))
    with pytest.raises(api.ApiNoDisponible, match="conectar"):
        api.predecir_una("http://x", {}, 1.0)


def test_espera_agotada_se_traduce(monkeypatch):
    """Un timeout dice cuantos segundos se esperaron."""
    _fallar(monkeypatch, requests.Timeout())
    with pytest.raises(api.ApiTardoDemasiado, match="30 segundos"):
        api.predecir_una("http://x", {}, 30.0)


def test_422_lleva_el_motivo_del_api(monkeypatch):
    """El 422 nativo de FastAPI se desarma en una frase util."""
    _responder(
        monkeypatch,
        RespuestaFalsa(
            422,
            {
                "detail": [
                    {"loc": ["body", "shop_id"], "msg": "campo requerido"}
                ]
            },
        ),
    )
    with pytest.raises(api.DatosRechazados, match="shop_id: campo requerido"):
        api.predecir_una("http://x", {}, 1.0)


def test_422_de_lote_numera_los_pares_desde_uno(monkeypatch):
    """`['2', 'item_id']` se lee como `Par 3`, que es lo que el usuario ve."""
    _responder(
        monkeypatch,
        RespuestaFalsa(
            422,
            {
                "detail": [
                    {"loc": ["body", 2, "item_id"], "msg": "debe ser entero"}
                ]
            },
        ),
    )
    with pytest.raises(api.DatosRechazados, match="Par 3, item_id"):
        api.predecir_varias("http://x", [{}, {}, {}], 1.0)


def test_500_se_informa_con_su_codigo(monkeypatch):
    """Un fallo del servidor no se confunde con un dato invalido."""
    _responder(monkeypatch, RespuestaFalsa(500, {"detail": "roto"}))
    with pytest.raises(api.RespuestaInesperada, match="500"):
        api.predecir_una("http://x", {}, 1.0)


def test_respuesta_que_no_es_json(monkeypatch):
    """Un cuerpo ilegible se identifica como tal."""
    _responder(monkeypatch, RespuestaFalsa(200, None, texto="<html>"))
    with pytest.raises(api.RespuestaInesperada, match="no es JSON"):
        api.predecir_una("http://x", {}, 1.0)


def test_cuerpo_incompleto_no_pasa_por_bueno(monkeypatch):
    """Un 200 sin la prediccion dentro sigue siendo un fallo."""
    _responder(monkeypatch, RespuestaFalsa(200, {"uuid": "a"}))
    with pytest.raises(api.RespuestaInesperada):
        api.predecir_una("http://x", {}, 1.0)


# ------------------------------------------------------- camino feliz


def test_prediccion_de_una_fila(monkeypatch):
    """La respuesta correcta llega con la fecha ya formateada."""
    _responder(
        monkeypatch,
        RespuestaFalsa(
            200,
            {
                "uuid": "abc",
                "item_cnt_month": 2.5,
                "timestamp": "2026-12-08 19:30:05",
            },
        ),
    )
    p = api.predecir_una("http://x", {}, 1.0)
    assert p.unidades == pytest.approx(2.5)
    assert p.fecha == "08/12/2026 - 19:30:05"
    assert p.error is None


def test_lote_conserva_el_orden_y_los_nulos(monkeypatch):
    """Una fila fallida llega como `None`, nunca como cero.

    Convertirla en cero la haria indistinguible de una prediccion real de
    cero unidades, y acabaria sumandose en el total del modal.
    """
    _responder(
        monkeypatch,
        RespuestaFalsa(
            200,
            [
                {"uuid": "u", "item_cnt_month": 1.0, "timestamp": "x"},
                {
                    "uuid": "u",
                    "item_cnt_month": None,
                    "timestamp": "x",
                    "error": "item_id desconocido",
                },
            ],
        ),
    )
    r = api.predecir_varias("http://x", [{}, {}], 1.0)
    assert [p.unidades for p in r] == [1.0, None]
    assert r[1].error == "item_id desconocido"


def test_lote_con_otro_numero_de_resultados_es_un_fallo(monkeypatch):
    """Si el API devuelve menos filas, emparejarlas seria inventar datos."""
    _responder(monkeypatch, RespuestaFalsa(200, [{"uuid": "u"}]))
    with pytest.raises(api.RespuestaInesperada, match="número de resultados"):
        api.predecir_varias("http://x", [{}, {}], 1.0)


# -------------------------------------------------------------- salud


def test_esta_vivo_exige_el_modelo_cargado(monkeypatch):
    """Un API en pie pero sin modelo no cuenta como disponible."""
    monkeypatch.setattr(
        api.requests,
        "get",
        lambda *a, **k: RespuestaFalsa(200, {"modelo_cargado": False}),
    )
    assert api.esta_vivo("http://x") is False


def test_esta_vivo_no_propaga_el_fallo_de_red(monkeypatch):
    """El indicador del menu nunca puede tumbar la pagina entera."""

    def lanzar(*a, **k):
        raise requests.ConnectionError()

    monkeypatch.setattr(api.requests, "get", lanzar)
    assert api.esta_vivo("http://x") is False
