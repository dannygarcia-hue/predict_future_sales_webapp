# Capturas — entregable 3

Evidencia de que el API y la aplicación web funcionan juntos, que es lo
que pide el entregable 3 del enunciado: *capturas de pantalla del
Dashboard y de la Predicción (una y varias combinaciones) con su modal de
resultados*.

No están hechas a mano. Las toma [`scripts/capturar.py`](../scripts/capturar.py)
conduciendo un Chromium de verdad contra la aplicación en marcha, así que
son reproducibles y todas salen al mismo ancho:

```bash
make servir      # en predict_future_sales_api, puerto 8000
make servir      # en este repositorio, puerto 8501
make capturas
```

Todas a 1600 px de ancho y doble densidad. Cada una existe en **tema claro
y oscuro**, salvo las cuatro últimas, que son del API y no tienen tema.

| Archivo | Qué enseña | Inciso |
|---|---|---|
| `1_dashboard` | La página de analítica entera, de la cabecera a la tabla | 2.d |
| `2_dashboard_cabecera` | Cabecera, los tres filtros y los cinco indicadores | 2.d.ii, 2.d.iii |
| `3_dashboard_filtrado` | Con una tienda filtrada: cada indicador enseña su variación | 2.d.iii |
| `4_formulario_una` | El formulario y el panel de «En qué se apoya el modelo» | 2.e.i |
| `5_modal_una_prevision` | **Modal de una combinación**, mes 34: la previsión | 2.e.iv |
| `6_modal_una_comprobacion` | Modal en sep 2014: predicción, lo observado y la diferencia | 2.e.iv |
| `7_matriz_varias` | La matriz de cinco pares con los botones + y − | 2.f.i, 2.f.iii |
| `8_modal_varias` | **Modal del lote**: tabla con par, predicción, fecha, UUID y estado | 2.f.iv |
| `9_swagger` | La documentación interactiva del API con sus tres endpoints | 1.c, 1.d |
| `10_error_sin_api` | El API apagado: el mensaje en español y qué hacer | 2.g |
| `11_api_200` | `/predict_one_row` ejecutado desde Swagger: un **200** con su UUID y su marca de tiempo | 1.d, 1.f |
| `12_api_422` | El mismo endpoint sin `item_id`: un **422** con el campo que falta dentro de `detail` | 1.f |

La de `10_error_sin_api` se toma aparte, porque necesita el API
**parado**:

```bash
make capturas ARGS=error      # con el API caído a propósito
```

## Por qué las tres de «una combinación» usan un par concreto

Las capturas 4, 5 y 6 eligen **Moscú – CCO Atrium (25) · Diablo III [PC, Jewel]
(2808)** en vez de quedarse con el par por omisión del formulario. El motivo está en la
6: es la que compara la predicción con lo que ocurrió de verdad, y el par por omisión
predice 0,45 para sep 2014 contra **0,00 observados**. Una captura que enseñe «0,45 contra
0,00» no demuestra que el modelo acierte ni que falle. El par elegido predice **11,50
contra 11,00 observados**.

El script lo busca por «Atrium» y por «(2808)», con paréntesis: `2808` casaría antes con
el producto 12808.

## Por qué la matriz enseña cinco veces el mismo par

El inciso 2.f.iii dice que el botón **+** «agrega un par típico al final»,
así que eso es exactamente lo que hace: las cinco filas arrancan con el
par típico y el usuario cambia los IDs que quiera. La captura recoge el
estado inicial, sin tocar nada.
