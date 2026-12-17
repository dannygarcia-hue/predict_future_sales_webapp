"""Toma las capturas del entregable 3 conduciendo un navegador real.

El enunciado pide evidencia de que las dos piezas funcionan juntas:
capturas del dashboard y de la prediccion, de una y de varias
combinaciones, con su modal de resultados.

Hacerlas a mano tiene dos problemas: salen a un tamano distinto cada vez y
hay que repetirlas enteras cuando algo cambia. Este script las toma con
Playwright contra la aplicacion de verdad, asi que son reproducibles y
siempre al mismo ancho.

Pide la webapp en el 8501 y el API en el 8000:

    make servir            # en predict_future_sales_api
    make servir            # en predict_future_sales_webapp
    python -m scripts.capturar

Las imagenes van a `capturas/`.
"""

import sys
from pathlib import Path

from playwright.sync_api import Locator, Page, sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "capturas"
URL = "http://localhost:8501"
URL_API = "http://127.0.0.1:8000"

ANCHO = 1600
ALTO = 1000
# El dashboard es largo: con una ventana alta entra entero en una sola
# imagen, que es lo que pide el entregable, en vez de tres trozos.
ALTO_LARGO = 3400

ESPERA = 120_000

# El par de la demostracion, elegido porque su comprobacion contra lo
# observado sale bien: en sep 2014 el modelo predice 11.50 y de verdad se
# vendieron 11. El par por omision del formulario no sirve para eso:
# predice 0.45 contra 0.00 observados, y una captura que ensene "0,45
# contra 0,00" no demuestra que el modelo acierte ni que falle.
#
# Se busca por un trozo de texto que solo case con la opcion buscada. El
# buscador de Streamlit filtra por la etiqueta entera, asi que "25" cae
# en cualquier ID que lo contenga y "2808" casa antes con el 12808.
TIENDA_DEMO = "Atrium"  # Moscu - CCO Atrium (25)
PRODUCTO_DEMO = "(2808)"  # Diablo III [PC, Jewel] (2808)


def esperar(pagina: Page, pausa: int = 1500) -> None:
    """Espera a que Streamlit termine de dibujar.

    Streamlit vuelve a ejecutar el script entero ante cualquier
    interaccion, asi que una captura tomada demasiado pronto sale con
    esqueletos grises en vez de graficas. Se espera a tres cosas: que no
    quede ningun esqueleto, que el indicador de "ejecutando" haya
    desaparecido y que la red este tranquila.

    Args:
        pagina: Pagina del navegador.
        pausa: Milisegundos extra al final, para las animaciones.
    """
    pagina.wait_for_function(
        "() => !document.querySelector('[data-testid=\"stSkeleton\"]')"
        " && !document.querySelector('[data-testid=\"stStatusWidget\"]')",
        timeout=ESPERA,
    )
    pagina.wait_for_load_state("networkidle", timeout=ESPERA)
    pagina.wait_for_timeout(pausa)


def abrir(pagina: Page) -> None:
    """Carga la aplicacion y espera al primer dibujado.

    Args:
        pagina: Pagina del navegador.
    """
    pagina.goto(URL, wait_until="domcontentloaded", timeout=ESPERA)
    pagina.wait_for_selector("h1", timeout=ESPERA)
    esperar(pagina, 3000)


def guardar(pagina: Page, nombre: str, tema: str) -> None:
    """Guarda una captura con el nombre del tema.

    Args:
        pagina: Pagina del navegador.
        nombre: Nombre del archivo, sin tema ni extension.
        tema: `claro` u `oscuro`.
    """
    SALIDA.mkdir(exist_ok=True)
    destino = SALIDA / f"{nombre}_{tema}.png"
    pagina.screenshot(path=destino)
    print(f"  {destino.name}")


def elegir(pagina: Page, clave: str, texto: str) -> None:
    """Elige una opcion en un desplegable de Streamlit.

    Se escribe el texto en vez de buscar la opcion en la lista: el
    desplegable filtra segun se teclea, asi que con escribir y pulsar
    Enter se acierta sin depender del orden ni del desplazamiento.

    Args:
        pagina: Pagina del navegador.
        clave: La `key` del widget en Streamlit.
        texto: Texto de la opcion.
    """
    caja = pagina.locator(f".st-key-{clave} input:visible").first
    caja.click()
    caja.fill(texto)
    pagina.wait_for_timeout(600)
    caja.press("Enter")
    esperar(pagina)


def pulsar(pagina: Page, clave: str, pausa: int = 1500) -> None:
    """Pulsa un boton de Streamlit por su clave.

    Se exige que el boton este **visible**: Streamlit mantiene montadas
    en el DOM las dos pestanas a la vez, asi que la misma clave puede
    resolver a dos botones y solo uno es el que se ve.

    Args:
        pagina: Pagina del navegador.
        clave: La `key` del widget.
        pausa: Milisegundos extra tras la pulsacion.
    """
    pagina.locator(f".st-key-{clave} button:visible").first.click()
    esperar(pagina, pausa)


def esperar_modal(pagina: Page) -> None:
    """Espera a que el modal este dibujado del todo.

    Args:
        pagina: Pagina del navegador.
    """
    pagina.wait_for_selector("[role='dialog']", timeout=ESPERA)
    esperar(pagina, 2500)


def cerrar_modal(pagina: Page) -> None:
    """Cierra el modal abierto.

    Args:
        pagina: Pagina del navegador.
    """
    pagina.keyboard.press("Escape")
    esperar(pagina)


def dashboard(pagina: Page, tema: str) -> None:
    """Capturas del dashboard: entero, y con filtros puestos.

    Args:
        pagina: Pagina del navegador.
        tema: Tema activo.
    """
    abrir(pagina)
    pagina.set_viewport_size({"width": ANCHO, "height": ALTO_LARGO})
    esperar(pagina, 2500)
    guardar(pagina, "1_dashboard", tema)

    pagina.set_viewport_size({"width": ANCHO, "height": ALTO})
    esperar(pagina)
    guardar(pagina, "2_dashboard_cabecera", tema)

    # Con filtros puestos los indicadores ensenan su variacion, que sin
    # filtrar es cero por definicion y no se ve.
    multi = pagina.locator("[data-testid='stMultiSelect'] input").first
    multi.click()
    multi.fill("Moscú - CC Semionovski")
    pagina.wait_for_timeout(800)
    multi.press("Enter")
    esperar(pagina, 2000)
    # La lista desplegable se queda abierta y tapa dos indicadores.
    multi.press("Escape")
    pagina.locator("h1").click()
    esperar(pagina, 2000)
    guardar(pagina, "3_dashboard_filtrado", tema)


def prediccion_una(pagina: Page, tema: str) -> None:
    """Capturas de la prediccion de una combinacion.

    Dos modales: el de noviembre de 2015, que es la prevision, y el de
    septiembre de 2014, que ademas ensena lo que paso de verdad.

    Args:
        pagina: Pagina del navegador.
        tema: Tema activo.
    """
    abrir(pagina)
    pulsar(pagina, "ir_a_prediccion", 2500)
    elegir(pagina, "una_tienda", TIENDA_DEMO)
    elegir(pagina, "una_producto", PRODUCTO_DEMO)
    guardar(pagina, "4_formulario_una", tema)

    pulsar(pagina, "una_enviar", 2500)
    esperar_modal(pagina)
    guardar(pagina, "5_modal_una_prevision", tema)
    cerrar_modal(pagina)

    elegir(pagina, "una_mes", "sep 2014")
    pulsar(pagina, "una_enviar", 2500)
    esperar_modal(pagina)
    guardar(pagina, "6_modal_una_comprobacion", tema)
    cerrar_modal(pagina)


def prediccion_varias(pagina: Page, tema: str) -> None:
    """Capturas del lote: la matriz de cinco pares y su modal.

    Args:
        pagina: Pagina del navegador.
        tema: Tema activo.
    """
    abrir(pagina)
    pulsar(pagina, "ir_a_prediccion", 2500)
    pagina.get_by_role("tab", name="Varias combinaciones").click()
    esperar(pagina, 2000)
    pulsar(pagina, "varias_mas")
    pulsar(pagina, "varias_mas")
    guardar(pagina, "7_matriz_varias", tema)

    pulsar(pagina, "varias_enviar", 3000)
    esperar_modal(pagina)
    guardar(pagina, "8_modal_varias", tema)
    cerrar_modal(pagina)


def swagger(pagina: Page, tema: str) -> None:
    """Captura la documentacion interactiva del API (inciso 1.c).

    Args:
        pagina: Pagina del navegador.
        tema: Tema activo, solo para el nombre del archivo.
    """
    pagina.goto(f"{URL_API}/docs", wait_until="networkidle", timeout=ESPERA)
    pagina.wait_for_selector(".opblock", timeout=ESPERA)
    pagina.wait_for_timeout(1500)
    guardar(pagina, "9_swagger", tema)


CUERPO_VALIDO = '{"shop_id": 5, "item_id": 5037, "date_block_num": 34}'
# Sin `item_id`: es obligatorio, asi que pydantic responde 422 con el
# campo que falta dentro de `detail`, que es lo que pide el inciso 1.f.
CUERPO_INVALIDO = '{"shop_id": 5}'


def _probar_endpoint(
    bloque: Locator, cuerpo: str, nombre: str, tema: str
) -> None:
    """Ejecuta `/predict_one_row` desde Swagger y captura la respuesta.

    La captura es del bloque del endpoint, no de la ventana: asi la
    peticion y su respuesta salen juntas en una sola imagen, que es lo
    que hay que poder leer de un vistazo.

    Args:
        bloque: Bloque del endpoint en Swagger, ya desplegado.
        cuerpo: JSON que se escribe en el cuadro del cuerpo.
        nombre: Nombre del archivo, sin el tema.
        tema: Tema activo.
    """
    bloque.locator(".body-param__text").first.fill(cuerpo)
    bloque.locator("button.execute").first.click()
    # La llamada carga el modelo la primera vez; de ahi la espera larga.
    bloque.locator(".live-responses-table").first.wait_for(timeout=ESPERA)
    bloque.page.wait_for_timeout(1500)
    SALIDA.mkdir(exist_ok=True)
    destino = SALIDA / f"{nombre}_{tema}.png"
    bloque.screenshot(path=destino)
    print(f"  {destino.name}")


def respuestas_api(pagina: Page, tema: str) -> None:
    """Captura una respuesta 200 y un 422 de `/predict_one_row`.

    Son los dos casos que el enunciado pide documentar del API: el
    contrato cumplido y el contrato roto, con su `detail`. Se toman desde
    Swagger y no con `curl` porque una captura de pantalla de la consola
    no ensena a que endpoint pertenecen.

    Args:
        pagina: Pagina del navegador.
        tema: Tema activo.
    """
    pagina.goto(f"{URL_API}/docs", wait_until="networkidle", timeout=ESPERA)
    bloque = pagina.locator(".opblock", has_text="/predict_one_row").first
    bloque.locator(".opblock-summary").click()
    bloque.locator("button.try-out__btn").click()
    pagina.wait_for_timeout(800)
    _probar_endpoint(bloque, CUERPO_VALIDO, "11_api_200", tema)
    _probar_endpoint(bloque, CUERPO_INVALIDO, "12_api_422", tema)


def error_sin_api(pagina: Page, tema: str) -> None:
    """Captura el mensaje de error con el API apagado (inciso 2.g).

    Hay que **parar el API** antes de llamar a esta funcion. Es la unica
    captura que necesita que algo este roto a proposito.

    Args:
        pagina: Pagina del navegador.
        tema: Tema activo.
    """
    abrir(pagina)
    pulsar(pagina, "ir_a_prediccion", 2500)
    pulsar(pagina, "una_enviar", 4000)
    # El consejo de que hacer va debajo del error y es la mitad util del
    # inciso 2.g; sin desplazar, la captura lo deja fuera.
    pagina.mouse.wheel(0, 900)
    pagina.wait_for_timeout(1200)
    guardar(pagina, "10_error_sin_api", tema)


def principal(temas: list[str]) -> None:
    """Toma todas las capturas en los temas pedidos.

    Args:
        temas: `claro`, `oscuro`, los dos, o `error` para la captura del
            API caido, que exige haberlo parado antes.
    """
    solo_error = temas == ["error"]
    if solo_error:
        temas = ["claro"]
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        for tema in temas:
            print(f"\nTema {tema}:")
            contexto = navegador.new_context(
                viewport={"width": ANCHO, "height": ALTO},
                color_scheme="light" if tema == "claro" else "dark",
                device_scale_factor=2,
            )
            pagina = contexto.new_page()
            if solo_error:
                error_sin_api(pagina, tema)
            else:
                dashboard(pagina, tema)
                prediccion_una(pagina, tema)
                prediccion_varias(pagina, tema)
                if tema == "claro":
                    swagger(pagina, tema)
                    respuestas_api(pagina, tema)
            contexto.close()
        navegador.close()


if __name__ == "__main__":
    principal(sys.argv[1:] or ["claro", "oscuro"])
