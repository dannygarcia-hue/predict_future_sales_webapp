"""La capa de estilo: tipografia, tarjetas y rotulos.

Casi todo el aspecto de la aplicacion sale de `.streamlit/config.toml`, que
en Streamlit 1.68 expone radios, bordes, pesos tipograficos y la paleta de
graficos como opciones oficiales. Eso es lo que conviene usar: sobrevive a
las actualizaciones, se aplica a los dos temas solo y no depende de los
nombres internos del DOM, que cambian entre versiones.

Aqui queda unicamente lo que esa API no puede expresar: la cabecera de
pagina, el encabezado de una tarjeta, los rotulos de seccion y la cifra
grande del resultado. Son clases propias con prefijo `pfs-`, dibujadas con
HTML nuestro, no selectores contra las clases de Streamlit.

Las tres reglas que si tocan el DOM de Streamlit usan `data-testid`, que es
la unica parte de su marcado que el equipo trata como contrato publico.
"""

import streamlit as st

from core import config

_FUENTE = (
    "@import url('https://fonts.googleapis.com/css2"
    "?family=Inter:wght@400;500;600;700&display=swap');"
)


def _rgba(hexadecimal: str, alfa: float) -> str:
    """Convierte un color de la paleta en el mismo color translucido.

    Args:
        hexadecimal: Color en `#rrggbb`.
        alfa: Opacidad, entre 0 y 1.

    Returns:
        El color en notacion `rgba()`.
    """
    r, g, b = (int(hexadecimal[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alfa})"


def aplicar(tema: str) -> None:
    """Inyecta la hoja de estilo del tema activo.

    Se llama una vez por ejecucion, antes de dibujar nada. Streamlit
    reejecuta el script entero en cada interaccion, asi que el bloque se
    vuelve a emitir; es barato y evita tener que sincronizar estado.

    Args:
        tema: `claro` u `oscuro`.
    """
    c = config.paleta(tema)
    st.html(f"<style>{_FUENTE}{_fondo(c, tema)}{_hoja(c)}</style>")


def _fondo(c: dict, tema: str) -> str:
    """El plano de la pagina: una reticula tenue y dos resplandores.

    Por que esta aqui y no en la superficie de las graficas
    ---------------------------------------------------------
    La paleta midio sus contrastes contra dos superficies exactas,
    `#ffffff` y `#191919`. Una textura por debajo de una serie cambiaria
    ese fondo punto por punto y la medicion dejaria de valer. Por eso la
    textura vive **solo en el plano de la pagina**: las figuras de Plotly
    se dibujan con `paper_bgcolor` opaco, asi que se recortan limpias
    sobre ella. El adorno se queda en el marco; debajo del dato no entra.

    Las dos capas hacen cosas distintas:

    - La **reticula** de 34 px da la lectura tecnica, de plano de
      ingenieria. Va a un 3,5 % de opacidad: se percibe como textura, no
      se puede seguir linea a linea, que es justo lo que se busca.
    - Los **resplandores** son dos manchas radiales enormes en los dos
      colores de serie, a menos del 10 %. Rompen la planitud del negro
      solido y dan profundidad sin dibujar nada reconocible.

    Las dos van fijas al area visible: al desplazar la pagina el fondo se
    queda quieto y el contenido se mueve por delante, que es lo que hace
    que se lea como un plano y no como papel pintado.

    Args:
        c: Paleta del tema activo.
        tema: `claro` u `oscuro`.

    Returns:
        El CSS del fondo.
    """
    oscuro = tema == "oscuro"
    linea = "rgba(255,255,255,0.035)" if oscuro else "rgba(11,11,11,0.040)"
    calido = _rgba(c["serie_2"], 0.05 if oscuro else 0.035)
    frio = _rgba(c["serie_1"], 0.09 if oscuro else 0.055)
    return f"""
[data-testid="stApp"] {{
    background-color: {c["superficie"]};
    background-image:
        radial-gradient(58rem 38rem at 12% 2%, {frio}, transparent 70%),
        radial-gradient(48rem 34rem at 96% 96%, {calido}, transparent 70%),
        linear-gradient(to right, {linea} 1px, transparent 1px),
        linear-gradient(to bottom, {linea} 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 34px 34px, 34px 34px;
    background-repeat: no-repeat, no-repeat, repeat, repeat;
    background-attachment: fixed;
}}

/* El area principal se deja transparente para que el plano se vea; la
   barra lateral conserva su color opaco y sigue leyendose como un rail
   aparte. */
[data-testid="stMain"] {{
    background: transparent;
}}
"""


def _hoja(c: dict) -> str:
    """Construye la hoja de estilo a partir de la paleta.

    Args:
        c: Paleta del tema activo.

    Returns:
        El CSS, sin la etiqueta que lo envuelve.
    """
    return f"""
/* El ancho maximo evita que una linea de texto cruce un monitor entero:
   por encima de unos 1 400 px el ojo pierde el renglon al volver.
   El relleno superior **no se toca**: es el hueco que Streamlit reserva
   para su barra fija, y recortarlo mete el titulo de la pagina debajo de
   ella. */
[data-testid="stMainBlockContainer"] {{
    max-width: 1440px;
}}

/* Las cifras de una columna se alinean; una cifra suelta y grande, no.
   `tabular-nums` da a cada digito el ancho de un cero, que en un numero
   grande se ve suelto, y en una columna es justo lo que hace falta. */
[data-testid="stDataFrame"], [data-testid="stMetricDelta"] {{
    font-variant-numeric: tabular-nums;
}}

/* La etiqueta de un indicador se parte en dos lineas en vez de cortarse
   con puntos suspensivos. Con cinco tarjetas en la fila, "Ventas
   mensuales promedio" no cabe de una. */
[data-testid="stMetricLabel"] p {{
    white-space: normal;
    overflow: visible;
    text-overflow: unset;
}}

/* --------------------------------------------------- cabecera de pagina */
.pfs-hero {{
    margin: 0 0 1.6rem 0;
    position: relative;
    padding-left: 1rem;
}}
/* Una barra de acento a la izquierda del titulo: ancla la cabecera al
   borde del contenido y da el unico golpe de color saturado de la
   pagina, que por ser el unico se nota. */
.pfs-hero::before {{
    content: "";
    position: absolute;
    left: 0;
    top: 0.3rem;
    bottom: 0.3rem;
    width: 3px;
    border-radius: 999px;
    background: linear-gradient(
        to bottom, {c["serie_1"]}, {_rgba(c["serie_1"], 0.15)}
    );
}}
.pfs-hero h1 {{
    font-size: 1.9rem;
    font-weight: 700;
    letter-spacing: -0.022em;
    line-height: 1.15;
    margin: 0 0 0.35rem 0;
    color: {c["tinta"]};
}}
.pfs-hero p {{
    font-size: 0.95rem;
    line-height: 1.5;
    color: {c["tinta_suave"]};
    margin: 0;
    max-width: 68ch;
}}
.pfs-pildoras {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-top: 0.85rem;
}}
.pfs-pildora {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.78rem;
    font-weight: 500;
    letter-spacing: 0.01em;
    color: {c["tinta_suave"]};
    background: {c["plano"]};
    border: 1px solid {c["borde"]};
    border-radius: 999px;
    padding: 0.22rem 0.7rem;
    white-space: nowrap;
}}
.pfs-pildora b {{
    color: {c["tinta"]};
    font-weight: 600;
    font-variant-numeric: tabular-nums;
}}
.pfs-punto {{
    width: 7px;
    height: 7px;
    border-radius: 999px;
    display: inline-block;
}}

/* ----------------------------------------------------- rotulo de seccion */
.pfs-seccion {{
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin: 2.1rem 0 0.9rem 0;
}}
.pfs-seccion span {{
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: {c["tinta_suave"]};
    white-space: nowrap;
}}
.pfs-seccion i {{
    flex: 1;
    height: 1px;
    /* Se desvanece hacia la derecha en vez de cortar la pagina en dos:
       un filete de lado a lado separa; uno que se apaga acompana. */
    background: linear-gradient(
        to right, {c["rejilla"]}, transparent
    );
}}

/* ------------------------------------------------ encabezado de tarjeta */
.pfs-cab {{
    margin: -0.15rem 0 0.7rem 0;
}}
.pfs-cab h3 {{
    font-size: 1.02rem;
    font-weight: 600;
    letter-spacing: -0.012em;
    color: {c["tinta"]};
    margin: 0;
    line-height: 1.3;
}}
.pfs-cab p {{
    font-size: 0.82rem;
    line-height: 1.45;
    color: {c["tinta_suave"]};
    margin: 0.22rem 0 0 0;
    max-width: 78ch;
}}

/* ------------------------------------------------ cifra del resultado */
.pfs-cifra {{
    font-size: 3.4rem;
    font-weight: 650;
    letter-spacing: -0.03em;
    line-height: 1;
    color: {c["serie_1"]};
    margin: 0.2rem 0 0.1rem 0;
}}
.pfs-cifra small {{
    font-size: 0.95rem;
    font-weight: 500;
    color: {c["tinta_suave"]};
    letter-spacing: 0;
    margin-left: 0.5rem;
}}
.pfs-pie {{
    font-size: 0.78rem;
    color: {c["tinta_suave"]};
    line-height: 1.6;
}}
.pfs-pie code {{
    font-size: 0.74rem;
    background: {c["plano"]};
    border: 1px solid {c["borde"]};
    border-radius: 5px;
    padding: 0.08rem 0.35rem;
}}

/* ------------------------------------------------------- barra de peso */
.pfs-medidor {{
    height: 6px;
    width: 100%;
    border-radius: 999px;
    background: {c["rampa"][0]};
    overflow: hidden;
    margin-top: 0.55rem;
}}
.pfs-medidor i {{
    display: block;
    height: 100%;
    border-radius: 999px;
    background: {c["serie_1"]};
}}

/* ------------------------------------------------------- menu lateral */
.pfs-nav {{
    font-size: 0.78rem;
    line-height: 1.45;
    color: {c["tinta_suave"]};
    margin: 0 0 0.45rem 0;
}}
.pfs-nav b {{
    display: block;
    font-size: 0.92rem;
    font-weight: 600;
    color: {c["tinta"]};
    margin-bottom: 0.1rem;
}}
.pfs-marca {{
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: {c["tinta_suave"]};
    margin-bottom: 0.15rem;
}}
"""


def hero(
    titulo: str, subtitulo: str, pildoras: list[tuple] | None = None
) -> None:
    """Cabecera de una pagina.

    Args:
        titulo: Titulo de la pagina.
        subtitulo: Una o dos frases sobre que se esta viendo.
        pildoras: Pares `(etiqueta, valor)` con las cifras de contexto, o
            ternas `(etiqueta, valor, color)` para anteponer un punto de
            color.
    """
    marcas = ""
    for pildora in pildoras or []:
        etiqueta, valor = pildora[0], pildora[1]
        punto = (
            f'<i class="pfs-punto" style="background:{pildora[2]}"></i>'
            if len(pildora) > 2
            else ""
        )
        marcas += (
            f'<span class="pfs-pildora">{punto}{etiqueta} '
            f"<b>{valor}</b></span>"
        )
    bloque = f'<div class="pfs-pildoras">{marcas}</div>' if marcas else ""
    st.html(
        f'<div class="pfs-hero"><h1>{titulo}</h1>'
        f"<p>{subtitulo}</p>{bloque}</div>"
    )


def seccion(texto: str) -> None:
    """Rotulo de seccion con una linea que lo acompana.

    Sustituye a `st.divider`, que separa sin decir que viene despues.

    Args:
        texto: El rotulo, en mayusculas pequenas.
    """
    st.html(f'<div class="pfs-seccion"><span>{texto}</span><i></i></div>')


def encabezado(titulo: str, subtitulo: str | None = None) -> None:
    """Encabezado de una tarjeta.

    El titulo de la grafica va aqui y **no** dentro de la figura: asi todas
    las tarjetas comparten la misma tipografia, el mismo peso y la misma
    distancia al contenido, cosa que Plotly no puede garantizar porque
    dibuja su titulo con sus propias reglas.

    Args:
        titulo: Que se esta viendo.
        subtitulo: Como leerlo, en una frase.
    """
    linea = f"<p>{subtitulo}</p>" if subtitulo else ""
    st.html(f'<div class="pfs-cab"><h3>{titulo}</h3>{linea}</div>')
