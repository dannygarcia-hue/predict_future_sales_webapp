# Cumplimiento del enunciado

Inciso por inciso, con el archivo donde se puede comprobar cada uno. Las
tres filas marcadas **con matiz** se apartan de la letra del enunciado; el
motivo está explicado abajo, no escondido en la tabla.

## 2. La aplicación web

| Inciso | Qué pide | Dónde está | Estado |
|---|---|---|---|
| 2.a | Repo independiente; Streamlit, Plotly, pandas y requests con versiones fijas | `requirements.txt` | ✅ |
| 2.a | `streamlit run app.py` en el 8501 | `app.py`, `.streamlit/config.toml` | ✅ |
| 2.a | URL del API configurable por `SALES_API_URL` | `core/config.py:14` | ✅ |
| 2.a | **El dashboard funciona sin el API** | `views/dashboard.py` no importa `services.api` | ✅ |
| 2.b | Capas `core/`, `services/`, `components/`, `views/` | estructura del repositorio | ✅ |
| 2.c | Menú lateral de dos tarjetas con ícono, nombre y frase | `components/menu.py` | ✅ |
| 2.d.i | No subir `sales_train.csv`; agregado ligero con caché | `data/` (8,5 MB), `core/estado.py` | ✅ |
| 2.d.ii | Tres filtros en fila horizontal | `components/filtros.py` | ✅ |
| 2.d.iii | Los cuatro KPIs que enumera el inciso, con variación porcentual | `components/kpis.py`, `services/datos.py:kpis`: unidades vendidas, ingresos, **ventas mensuales promedio** y tienda con más ventas, en ese orden; cada uno con su propia serie. El precio medio va de quinto, como añadido | ✅ |
| 2.d.iv.1 | Evolución mensual | `graficas.evolucion_mensual` | ✅ |
| 2.d.iv.2 | Ventas por tienda, barras ordenadas | `graficas.ventas_por_tienda` | ✅ |
| 2.d.iv.3 | Ventas por categoría y productos más vendidos | `graficas.categorias_y_productos` | ✅ |
| 2.d.iv.4 | Mapa de calor tienda (o categoría) × mes | `graficas.mapa_de_calor` | ✅ |
| 2.d.iv.5 | Estacionalidad; **dos paneles, nunca doble eje Y** | `graficas.estacionalidad`; prueba en `test_graficas.py` | ✅ |
| 2.d.v | Tabla desplegable con los datos filtrados | `views/dashboard.py:detalle` | ✅ |
| 2.d.vi | Nombres en español; ruso con su ID | `data/tiendas.csv`, `data/categorias.csv` | ✅ |
| 2.e.i | Formulario con todas las variables, en secciones plegables | `components/formulario.py`: tienda, producto y **mes a predecir** | **con matiz (1)**: están las tres variables; lo que no hay es plegado |
| 2.e.ii | Desplegable con búsqueda para los IDs | `formulario.una_combinacion` | ✅ |
| 2.e.ii | Slider para continuas, numérico para discretas | — | **no aplica (1)** |
| 2.e.iii | Valores iniciales de una combinación típica | `datos.par_tipico` | ✅ |
| 2.e.iii | «No disponible» → `null` | `api.a_json` | ✅ |
| 2.e.iv | Botón → `/predict_one_row` → modal con predicción, fecha y UUID | `formulario.modal_una`; además dibuja la predicción al final del historial del par | ✅ |
| 2.e (nota) | Si el modelo calcula los *lags* solo, documentarlo | README, sección «Por qué el formulario tiene dos controles» | ✅ |
| 2.f.i | Matriz: filas = variables, columnas = pares | `formulario.varias_combinaciones`: tienda, producto y mes, uno por par | **con matiz (2)**: están las tres variables; la orientación está girada |
| 2.f.ii | Las continuas, con campo numérico | — | **no aplica (1)** |
| 2.f.iii | Botones + y −, de 1 a 8 pares | `formulario._contador`; prueba en `test_app.py` | ✅ |
| 2.f.iv | Botón → `/predict_multiple_rows` → modal con tabla: par, predicción, fecha, UUID y error | `formulario.modal_varias` | ✅ |
| 2.g | Tres mensajes distintos en español | `services/api.py`, `views/prediccion.py:AYUDA` | ✅ |
| 2.h | Validaciones de coherencia en la app | README, sección final | ✅ |
| 2.i | Paleta sobria, temas claro y oscuro, gráficas ajustadas al tema | `.streamlit/config.toml` (API de tema de 1.68), `components/estilo.py`, `core/estado.py:tema` | ✅ |

## 3. Calidad

| Inciso | Qué pide | Cómo se cumple | Estado |
|---|---|---|---|
| 3.a | Código, comentarios, interfaz y commits en español | todo el repositorio | ✅ |
| 3.b | PEP 8 a 79 caracteres | `pyproject.toml`: `line-length = 79` | ✅ |
| 3.b | Tipos en parámetros y retornos | todas las funciones | ✅ |
| 3.b | Docstrings estilo Google | todas las funciones y módulos | ✅ |
| 3.c | Versiones fijas `paquete==x.y.z` | `requirements.txt` | ✅ |
| 3.c | Commits pequeños, título corto y viñetas | historial de git | ✅ |
| 3.d.i | Caché con `@st.cache_data` | `core/estado.py` | ✅ |
| 3.d.ii | No usar `None` en `st.selectbox` | ningún selectbox lleva `None` entre sus opciones | ✅ |
| 3.d.iii | Convertir `numpy.int64` antes de enviar | `api.a_json`; prueba parametrizada en `test_api.py` | ✅ |
| 3.d.iv | Fecha con `strptime`/`strftime` | `api.formatear_fecha` | ✅ |
| 3.d.v | `pyarrow` | `requirements.txt` | ✅ |

---

## Los tres matices

### (1) El formulario tiene tres controles, no ocho

El pipeline entrenado recibe `shop_id`, `item_id` y `date_block_num`. Los
rezagos, las medias móviles, el precio y las codificaciones los deriva él
por dentro; se comprobó ejecutándolo.

**Las tres variables del modelo están en el formulario**, incluida «mes a
predecir», que el inciso 2.e.i enumera. El mes no es decorativo: en el par
25/2808 la predicción pasa de 11,50 unidades en septiembre de 2014 a 1,95
en noviembre de 2015.

De ahí salen tres consecuencias sobre esta tabla:

- **No hay secciones plegables** (2.e.i). Plegar tres controles no ahorra
  nada y añade un clic. Lo que sí hay es un panel de solo lectura con los
  tres rezagos, su media, el historial del par y el precio medio
  observado: lo que el modelo va a deducir, enseñado antes de predecir.
- **No hay sliders ni campos numéricos para variables continuas**
  (2.e.ii, 2.f.ii), porque no hay variables continuas que el usuario
  pueda fijar.
- Un control de «precio medio» sería un control que se puede mover sin
  que la predicción cambie nunca. Eso es peor que no tenerlo: enseña una
  relación causal que no existe.

El propio enunciado contempla el caso en su nota sobre los *lags*: si el
modelo los calcula solo, se documenta la decisión.

### (2) La matriz tiene los pares en las filas

El enunciado pide filas = variables y columnas = pares. Aquí está al
revés, y el motivo es técnico: en `st.data_editor` **una columna tiene un
solo tipo**. Con la orientación del enunciado, cada columna («Par 1»,
«Par 2», …) tendría que contener a la vez un desplegable de tiendas y un
número de producto, que es justo lo que un tipo de columna no admite.

Con los pares en las filas, cada columna conserva su control propio: un
desplegable con las sesenta tiendas y un campo numérico validado contra
el catálogo. La alternativa habría sido una rejilla de celdas de texto
sin validación, que cumpliría la letra del inciso perdiendo lo que el
inciso busca.

### (3) Los nombres de producto siguen en ruso

Las 60 tiendas y las 84 categorías están traducidas a mano. Los 22 170
productos se muestran con su nombre original y el ID al lado. Traducir a
máquina veintidós mil títulos comerciales habría metido ruido imposible
de revisar, y el inciso 2.d.vi pide precisamente que lo que quede en ruso
se muestre con su identificador.

---

## Cómo verificarlo

```bash
make lint        # ruff check + ruff format --check
make probar      # 109 pruebas
make figuras     # 12 PNG en revision/ para mirar las gráficas
```

Comprobación contra el API real, con el API levantado en el 8000: salud,
una predicción, un lote de tres, un 422 y el caso sin API. Las cinco
pasaron.
