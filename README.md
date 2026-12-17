# Predict Future Sales — aplicación web

Aplicación de Streamlit con dos páginas: un **dashboard** de las ventas
históricas de 1C Company y un **formulario de predicción** que consulta el
API de [`predict_future_sales_api`](../predict_future_sales_api).

Es la tercera pieza de un trabajo en tres partes:

| Proyecto | Repositorio | Qué hace |
|---|---|---|
| #1 y #2 | `predict_future_sales` | EDA y entrenamiento del modelo |
| #3 (API) | `predict_future_sales_api` | sirve el modelo por HTTP |
| #3 (webapp) | **este repositorio** | analítica y consumo del API |

Proyecto individual de Danny García — Maestría, 4T 2026, *Product
Management*, curso de Cloud.

---

## Puesta en marcha

```bash
conda create -n env_predict_future_sales_webapp python=3.11 -y
conda activate env_predict_future_sales_webapp
pip install -r requirements.txt
streamlit run app.py
```

Queda en <http://localhost:8501>.

Con `make` instalado hay atajos: `make servir`, `make probar`, `make lint`,
`make figuras`, `make capturas`.

### El API

La página de predicción necesita el API levantado. El dashboard **no**: es
deliberado, y se nota en el indicador de la barra lateral, que dice si
responde y a qué dirección se está llamando.

```bash
cd ../predict_future_sales_api
make servir          # queda en http://127.0.0.1:8000
```

La dirección se cambia sin tocar código, con la variable de entorno que
pide el enunciado:

```bash
SALES_API_URL=http://otra-maquina:8000 streamlit run app.py
```

En Windows, `copy .env.ejemplo .env` y ajustar ahí. `.env` no se versiona.

---

## Qué tiene cada página

### Dashboard

- **Tres filtros en una fila**: tiendas, categorías y rango de meses. Los
  multiselect vacíos significan «todas»; obligar a marcar sesenta tiendas
  para ver el total no tendría sentido.
- **Cinco indicadores** con su variación respecto al total histórico y
  **su propia minigráfica**: los cuatro que enumera el inciso 2.d.iii
  —unidades vendidas, ingresos, ventas mensuales promedio y tienda con más
  ventas— y, al final, el precio medio por unidad, que es un añadido
  nuestro: explica buena parte del movimiento de los ingresos cuando las
  unidades apenas se mueven. Las cinco series son distintas a propósito — dos tarjetas
  con la misma curva debajo se leen como un error de la aplicación, aunque
  las cifras de arriba sean correctas, y hay una prueba que lo vigila. El
  cuarto es categórico, así que en vez de una variación enseña el peso de
  esa tienda sobre lo filtrado: un porcentaje de variación sobre un nombre
  no significaría nada.
- **Cinco gráficas**: evolución mensual, ventas por tienda, categorías y
  productos, estacionalidad por categoría (mapa de calor) y estacionalidad
  por mes del año.
- **Tabla de detalle** plegada, con las filas de mayor venta.

### Predicción

Dos pestañas: una combinación y un lote de 1 a 8, con botones **+** y
**−**. En la matriz el mes va **por fila**, no uno solo para todo el lote:
en la matriz del enunciado cada columna es un par y cada fila una variable
del modelo, y el mes es una de ellas. Cada una termina en un modal con la predicción, la fecha en formato
`dd/mm/aaaa - HH:mm:ss` y el UUID de la solicitud.

El modal de una combinación no enseña la cifra sola: la dibuja **al final
de la serie histórica de ese par**. Un número suelto no se puede juzgar —
0,46 unidades es mucho o poco según lo que venía pasando— y puesto al final
de su curva se lee solo. El punto predicho va en un círculo vacío,
unido por una línea discontinua: dibujarlo igual que los observados diría que es un dato
medido, y no lo es.

---

## Por qué el formulario tiene tres controles y no ocho

Esta es la decisión que más se aparta de lo que se esperaría al leer el
enunciado, así que conviene explicarla antes que nada.

El pipeline entrenado en el Proyecto #2 recibe exactamente tres columnas:
`shop_id`, `item_id` y `date_block_num`. Todo lo demás —rezagos de uno,
dos y tres meses, medias móviles, precio medio, codificaciones de tienda y
de categoría— **lo deriva él por dentro**, a partir del histórico que lleva
incrustado en el propio artefacto. No es una suposición: se comprobó
ejecutándolo.

Las tres son controles del formulario, porque las tres cambian el
resultado. El mes no es decorativo: el pipeline lo usa para el calendario
y para saber de qué meses tomar los rezagos. En el par 25/2808 la
predicción pasa de **11,50** unidades pidiendo septiembre de 2014 a
**1,95** pidiendo noviembre de 2015.

Eso tiene una consecuencia directa sobre la interfaz. Un campo de «precio
medio» o de «ventas del mes anterior» sería un control que el usuario
puede mover sin que la predicción cambie nunca, porque el modelo no lo
lee. Un control que no hace nada es peor que no tener control: enseña una
relación causal que no existe.

Así que el formulario pide los tres datos que de verdad entran, y **lo que
el modelo va a deducir se enseña al lado como lectura**: los tres rezagos,
su media, cuántos meses tiene de historial el par y el precio medio
observado. Quien mira la pantalla ve en qué se apoya la predicción antes
de pedirla, sin que se le invite a manipular algo que no influye.

El enunciado lo contempla: su nota sobre los *lags* dice que si el modelo
los calcula solo, se documente la decisión. Esto es esa documentación.

Por el mismo motivo tampoco hay secciones plegables en el formulario
(inciso 2.e.i): plegar tres controles no ahorra nada y añade un clic.

### Previsión o comprobación

Noviembre de 2015 —el mes 34— es el único sin datos observados: es la
previsión de verdad. Cualquier mes anterior es una **comprobación**, y la
aplicación lo dice con esas palabras en vez de dejar que se confundan.

Pedir un mes pasado tiene sentido precisamente porque se sabe lo que
ocurrió: el modal enseña la predicción, **el valor observado** y la
diferencia entre los dos, y la gráfica dibuja los dos puntos en el mismo
sitio —el observado relleno, como todos los datos medidos; el predicho
en un círculo vacío—. Así la distancia entre las dos marcas *es* el error, sin tener que
leer ninguna leyenda.

---

## Estructura

Por capas, con los nombres que fija el inciso 2.b:

```
app.py                 punto de entrada: configura, dibuja el menú, despacha
core/
  config.py            rutas, URL del API, textos, paleta
  formato.py           cómo se escriben los números en pantalla
  estado.py            carga y caché (lo único de core que toca Streamlit)
services/
  datos.py             carga, filtrado y agregaciones — sin Streamlit
  api.py               cliente HTTP y traducción de errores — sin Streamlit
components/
  menu.py              las dos tarjetas de la barra lateral
  filtros.py           los tres filtros
  kpis.py              la fila de indicadores
  graficas.py          las cinco figuras de Plotly — sin Streamlit
  formulario.py        formularios y modales
views/
  dashboard.py         la página de analítica
  prediccion.py        la página de predicción
scripts/
  exportar_figuras.py  exporta las gráficas a PNG para revisarlas
tests/                 109 pruebas
data/                  los cinco archivos del agregado
```

**`services/` y `components/graficas.py` no importan Streamlit.** No es una
preferencia estética: es lo que permite probarlos sin levantar el servidor
y exportar las gráficas a imagen para mirarlas. Si entra un `st.` ahí, las
dos cosas dejan de funcionar, y hay una prueba que lo vigila.

---

## Los datos

En `data/` hay un agregado de 8,5 MB, no el dataset original de 1,5 millones
de transacciones diarias. El enunciado pide expresamente no subir
`sales_train.csv`.

| Archivo | Filas | Qué es |
|---|---|---|
| `panel_mensual.parquet` | 1 609 124 | unidades e ingresos por mes, tienda y producto |
| `tiendas.csv` | 60 | nombre traducido, ciudad, tipo de local |
| `categorias.csv` | 84 | nombre y grupo traducidos |
| `productos.csv` | 22 170 | nombre original y categoría |
| `meses.csv` | 35 | `date_block_num` → mes y año |

Se generan desde el repositorio del modelo:

```bash
cd ../predict_future_sales
python scripts/generar_datos_webapp.py
```

### Sobre el ruso

Las sesenta tiendas y las ochenta y cuatro categorías están traducidas al
español a mano. Los 22 170 productos **no**: se muestran con su nombre
original y su ID al lado. Traducir veintidós mil títulos comerciales a
máquina habría metido ruido imposible de revisar; el ID visible hace que
el producto siga siendo identificable sin inventar nada.

### Las tiendas duplicadas

El EDA del Proyecto #1 encontró cuatro pares de tiendas que son la misma
sucursal registrada dos veces (0↔57, 1↔58, 11↔10, 40↔39). No se fusionan
ni se descartan: el catálogo lleva las columnas `shop_id_canonico` y
`en_test` para que el hallazgo siga siendo visible en los datos en vez de
quedar escondido en una decisión de limpieza.

---

## Las gráficas

Las cinco siguen las mismas reglas, y ninguna es de estilo:

- **Ningún doble eje Y.** Dos medidas de escalas distintas van en dos
  paneles. Lo pide el inciso 2.d.iv.5 y además es el error de gráfica más
  común que existe: el cruce de las dos líneas parece significar algo y no
  significa nada.
- **Una serie por panel**, así que no hay leyenda: el título la nombra.
- **El color va en la marca; el texto lleva tinta de texto.** Un número
  pintado del color de la serie deja de ser legible al cambiar de tema.
- **La fila agrupada no es un par.** «Otras tiendas (45)» va abajo del
  todo y en gris. Ordenada junto a las demás subiría a la primera
  posición —la suma de cuarenta y cinco tiendas supera a la mayor de
  ellas— y se leería como si fuese la tienda líder.
- **El mapa de calor se normaliza por fila**, y enseña el porcentaje sobre
  el mejor mes de cada categoría. Sin normalizar no se lee: las ventas
  están tan concentradas que la categoría líder se lleva todo el rango de
  color y las otras catorce quedan en un tono plano. Comparar magnitudes
  entre categorías ya lo hace la gráfica de barras; esta responde *cuándo*
  vende cada una.
- **Etiqueta selectiva, nunca una cifra sobre cada marca.** Se rotula el
  extremo de cada línea y la punta de cada barra, que es donde está la
  lectura. Una cifra sobre cada uno de los treinta y cinco meses no se lee.
- **El título va en la tarjeta, no dentro de la figura.** Así todas
  comparten tipografía y distancia al contenido, cosa que Plotly no puede
  garantizar porque dibuja su título con sus propias reglas. Las funciones
  aceptan un título opcional, que solo se usa al exportar a PNG, donde la
  figura viaja sola y tiene que decir qué es.

Especificaciones fijas de marca, iguales en las cinco: línea de 2 px, punto
de extremo de 9 px con un anillo de 2 px del color de la superficie, barras
con esquinas de 4 px por el lado del dato y **topadas a 24 px de grosor**
(una barra que llena su carril entero se lee como un bloque de color, no
como una medida), y 2 px de separación entre celdas del mapa de calor.

La paleta se adoptó de la guía de visualización **sin retocar, junto con
sus superficies exactas** (`#ffffff` en claro, `#191919` en oscuro), que es
donde se midieron sus contrastes. Un tono «ajustado para que combine»
invalida la medición.

### Mirarlas

Un validador de color comprueba contrastes; no comprueba si una etiqueta
se solapa con la de al lado. Para eso:

```bash
make figuras     # deja 12 PNG en revision/, las 6 gráficas × 2 temas
```

Ese paso encontró tres defectos reales que ninguna prueba habría visto:
la barra «Otras» dominando la escala, los nombres de producto invadiendo
el panel contiguo y el mapa de calor plano.

### Mirar la aplicación entera

Las figuras en PNG salen del renderizador, no del navegador: se exportan
más anchas que el sitio donde acaban viviendo, así que un recorte dentro
del modal no aparece ahí. Para ver lo que ve el usuario:

```bash
make capturas                 # los dos temas
make capturas ARGS=claro      # solo uno
make capturas ARGS=error      # el dashboard con el API caído
```

Eso abre Chromium contra la aplicación levantada, recorre el dashboard y
las dos predicciones y deja los PNG en `capturas/`, que es a la vez la
evidencia del entregable 3. Requiere `make servir` en marcha (y el API,
salvo para `error`) y, una sola vez, `python -m playwright install
chromium`.

Mirar esas capturas encontró seis defectos más que el PNG no enseñaba:
el botón «Deploy» de Streamlit, dos etiquetas de indicador cortadas, una
coma comida en el pie de los indicadores, los separadores de miles en
inglés dentro de las gráficas, un `&middot;` crudo en la tabla del lote y
las filas de la matriz numeradas desde cero.

---

## Diseño, temas claro y oscuro

Casi todo el aspecto sale de `.streamlit/config.toml`. Streamlit 1.68 expone
como opciones oficiales el radio de las esquinas, los bordes, la escala
tipográfica, el tamaño de la cifra de un indicador y hasta la paleta de los
gráficos. **Eso es lo que conviene usar**: sobrevive a las actualizaciones,
se aplica a los dos temas solo y no depende de los nombres internos del DOM,
que cambian entre versiones.

En `components/estilo.py` queda únicamente lo que esa API no puede expresar
—cabecera de página, encabezado de tarjeta, rótulos de sección y la cifra
grande del resultado— con clases propias con prefijo `pfs-`, dibujadas con
HTML nuestro, no con selectores contra las clases de Streamlit.

La relación entre las dos superficies de la paleta se respeta: el área
principal es la **superficie de gráfica** (`#ffffff` / `#191919`), que es
contra la que se midieron los contrastes de las series, y la barra lateral
es el **plano de página** (`#f9f9f9` / `#0b0b0b`), un paso por detrás.

Los dos temas están en secciones `[theme.light]` y `[theme.dark]`
separadas. **No se fija `base`**: fijarlo deja sin efecto el selector de
tema y la aplicación se vería siempre igual.

### La textura del fondo

El plano de la página lleva una retícula de 34 px al 3,5 % y dos
resplandores radiales en los colores de serie, por debajo del 10 %. La
retícula da la lectura técnica; los resplandores rompen la planitud del
fondo sólido. Las dos capas van fijas al área visible, así que al
desplazar el fondo se queda quieto y el contenido pasa por delante.

**La textura no entra nunca por debajo de los datos.** La paleta midió sus
contrastes contra dos superficies exactas, `#ffffff` y `#191919`; una
textura bajo una serie cambiaría ese fondo punto por punto y la medición
dejaría de valer. Las figuras de Plotly se dibujan con fondo opaco y se
recortan limpias sobre el plano. El adorno se queda en el marco, y hay una
prueba en `test_app.py` que lo vigila.

El tema oscuro no es el claro invertido. Cada paso de color está elegido
contra el fondo sobre el que se va a dibujar.

Plotly no hereda el tema de Streamlit, así que `core.estado.tema()` lo
consulta y se lo pasa a cada figura, y las gráficas se dibujan con
`theme=None` para que Streamlit no sobrescriba la paleta con la suya.

---

## Cuando el API falla

Tres situaciones, tres mensajes distintos, ninguno con una traza:

| Qué pasó | Qué se ve |
|---|---|
| El API no está levantado | «No se pudo conectar con el API» + cómo levantarlo |
| Tarda demasiado | «El API no contestó en 30 segundos» |
| Rechaza los datos (422) | el motivo del propio API, con la columna y, en un lote, el número de par |

En un lote, un error de Pydantic en `['body', 2, 'item_id']` se enseña como
**`Par 3, item_id`**, que es como el usuario cuenta las filas de la matriz.

Una fila que falla llega como vacía, **nunca como cero**: un cero se
sumaría en el total del modal y sería indistinguible de una predicción
real de cero unidades.

---

## Caché

Dos cachés distintos, a propósito:

- `st.cache_resource` para las tablas. Devuelve el mismo objeto a todas las
  sesiones; con 1,6 millones de filas, `cache_data` haría una copia en cada
  acceso.
- `st.cache_data` para los agregados, con la selección de filtros como
  clave. Si se le pasaran los DataFrame como argumento habría que
  calcularles un hash de 1,6 millones de filas en cada interacción, que es
  más caro que la propia agregación.

El indicador de salud del API también se cachea, diez segundos: sin eso,
mover un filtro del dashboard dispararía una petición que no tiene nada
que ver con lo que se pidió.

---

## Pruebas

```bash
make probar      # 109 pruebas
```

Tres niveles:

- `test_datos.py` y `test_formato.py` — la lógica, con datos sintéticos de
  ocho filas. Rápidas, y con el resultado correcto conocido de antemano.
- `test_api.py` — la traducción de cada modo de fallo, sin levantar el API.
- `test_graficas.py` — que no vuelvan los defectos que se encontraron
  mirando las imágenes.
- `test_app.py` — la aplicación entera con `AppTest`, sin navegador, con
  los datos reales. Es lo único que detecta un fallo de integración entre
  una vista y un agregado.

Además se comprobó a mano, contra el API real: salud, predicción de una
fila, lote de tres, un 422 y el caso sin API.

---

## Calidad

`ruff` con `line-length = 79` (PEP 8 al pie de la letra; el valor por
omisión de ruff son 88 columnas, que no es PEP 8). Tipos en todos los
parámetros y retornos, docstrings estilo Google, y todo —código,
comentarios, interfaz y commits— en español.

```bash
make lint        # ruff check + ruff format --check
```

---

## Decisiones que conviene conocer

| Decisión | Por qué |
|---|---|
| El dashboard funciona sin el API | son dos cosas independientes; el enunciado lo pide y además hace la demostración más robusta |
| Agregado versionado en el repositorio | 8,5 MB; se clona y funciona, sin pasos previos |
| Productos sin traducir | 22 170 títulos comerciales; el ID visible los mantiene identificables |
| Tres controles en el formulario | el pipeline solo recibe tres columnas (ver arriba) |
| Los tres primeros meses no se ofrecen | sin tres meses previos los rezagos se construyen sobre ceros que son ausencia de dato, no dato |
| El valor inicial es la mediana, no el superventas | un caso extremo no es una combinación típica |
| El mapa de calor es de categoría × mes | menos filas que tienda × mes y la lectura de negocio es más directa |
| El diseño va en `config.toml`, no en CSS | la API de tema de Streamlit 1.68 cubre casi todo y no se rompe al actualizar |
| La predicción se dibuja sobre su historial | una cifra suelta no se puede juzgar |
| La textura va solo en el plano de la página | bajo una serie invalidaría los contrastes medidos |
| `kaleido` en `requirements.txt` | solo lo usa `make figuras`; la aplicación no lo importa |

### Validaciones de coherencia (inciso 2.h)

Con dos variables categóricas, la única incoherencia posible es un par que
nunca existió. Se trata en los dos sitios:

- En el formulario de una combinación no puede escribirse un valor
  inválido, porque los tres controles son desplegables. Si el par elegido
  no tiene historial, el panel de contexto lo dice antes de predecir.
- En la matriz, el ID de producto se escribe a mano, así que se valida
  contra el catálogo **antes** de enviar nada, y los IDs desconocidos se
  listan por número.
