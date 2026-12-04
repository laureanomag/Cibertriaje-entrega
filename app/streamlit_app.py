"""Consola de triaje Cibertriaje — Streamlit.

Ejecutar localmente (desde la raíz del repositorio)::

    streamlit run app/streamlit_app.py

Con Docker (compose file propio — no levanta ``postgres`` ni exige
``PGPASSWORD``)::

    docker compose -f docker-compose.dashboard.yml up --build

Consola operativa estilo SOC: bienvenida neutral, ingreso por unidad
y por lote, bandeja de atención ordenada (``docs/02`` §9.3.5) y panel
de detalle con el análisis completo bajo demanda. La app es una vista
delgada: toda la lógica vive en ``src/triaje.py`` — la categoría la
estima el baseline_v3 operativo (SVM lineal calibrado + τ*) vía
``triaje.clasificar_texto`` → ``src/inferencia.py``; con ``p_max < τ*``
la ficha queda derivada **sin categoría afirmada**; sin el stack de ML
el estado es ``pendiente_clasificador`` con el motivo real.

Ningún texto de la ficha es generado por la interfaz: solo muestra lo
que devuelve el servicio (``procesar_reporte``, ``ordenar_fichas``,
``ficha_a_json``). Los contadores e indicadores se calculan desde las
fichas reales de la sesión — nada es ficticio ni estático. Las
herramientas de evaluación (Open-MalSec, ETL) no forman parte del
flujo operativo del operador.
"""

from __future__ import annotations

import html
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st  # noqa: E402

from priorizacion import VALORES_CON_DESCONOCIDO  # noqa: E402
from triaje import (ficha_a_json, ordenar_fichas,  # noqa: E402
                    procesar_reporte)

try:  # el stack de ML es opcional: el encabezado refleja su estado
    import inferencia as _inferencia  # noqa: E402
    _CLASIFICADOR_OK = _inferencia.artefactos_disponibles()
except Exception:  # sin stack o artefactos ilegibles → estado pendiente
    _inferencia = None
    _CLASIFICADOR_OK = False

#: Denominaciones oficiales de la taxonomía (``docs/02`` §6).
NOMBRES_CATEGORIA = {
    "R1": "Malware",
    "R2": "Accesos no autorizados",
    "R3": "Fraude",
    "R4": "Phishing",
    "R5": "Indisponibilidad del servicio",
    "R6": "Evento indeterminado",
}

#: Rótulos legibles de las modalidades/canales/dimensiones de phishing
#: (``src/relaciones.py`` — dimensiones tipadas, no categorías;
#: taxonomía y definiciones en ``docs/09_taxonomia_phishing.md``).
ROTULO_MODALIDAD = {
    # modalidades / forma del vector
    "email_phishing": "Email phishing",
    "smishing": "Smishing (SMS)",
    "vishing": "Vishing (voz/llamada)",
    "llamada_automatizada": "Llamada automatizada / voz",
    "quishing": "Quishing (QR)",
    "mensajeria": "Phishing por mensajería",
    "redes_sociales": "Phishing en redes sociales",
    "phishing_en_persona": "Phishing en persona",
    # canal genérico (la clave se comparte con la modalidad; el rótulo
    # del canal usa _rotulo_canal, que lo diferencia)
    "correo": "Correo electrónico",
    "sms": "SMS",
    "llamada_voz": "Llamada / voz",
    "qr": "Código QR",
    "presencial": "Presencial",
    # estrategia de segmentación
    "phishing_masivo": "Phishing masivo",
    "spear_phishing": "Spear phishing",
    "whaling": "Whaling",
    # técnicas y variantes
    "enlace_fraudulento": "Enlace fraudulento",
    "adjunto_malicioso": "Adjunto malicioso",
    "malware_como_carga": "Phishing con malware",
    "clone_phishing": "Clone phishing",
    "pharming": "Pharming",
    "angler_phishing": "Angler phishing",
    "bec": "BEC (Business Email Compromise)",
    "consent_phishing": "Consent phishing",
    "aitm": "Adversary-in-the-Middle (AiTM)",
    # recurso / destino del engaño (dimensión separada del canal)
    "sitio_falso": "Sitio web falso",
    "app_falsa": "Aplicación falsa",
    "cuenta_perfil_falso": "Cuenta / perfil falso",
    "no_determinado": "No determinado",
    # suplantación
    "entidad_financiera": "Entidad financiera",
    "proveedor_servicio": "Proveedor / servicio",
    "soporte_interno": "Soporte interno",
    "superior_jerarquico": "Superior / área jerárquica",
    "institucion_publica": "Institución pública",
    "plataforma_marca": "Plataforma / marca",
    "contacto_conocido": "Contacto conocido",
    # objetivo
    "revelar_credenciales": "Revelar credenciales",
    "revelar_datos": "Revelar datos",
    "ejecutar_pago": "Ejecutar pago",
    "ejecutar_accion": "Ejecutar acción inducida",
    # acción solicitada
    "seguir_enlace": "Seguir un enlace",
    "verificar_datos": "Verificar / confirmar",
    "descargar_archivo": "Descargar o instalar",
    "responder_info": "Responder con datos",
    "escanear_qr": "Escanear QR",
    "realizar_pago": "Realizar pago",
    "otorgar_permisos": "Otorgar permisos",
    # información buscada
    "credenciales": "Credenciales",
    "codigo_verificacion": "Código de verificación / token",
    "datos_financieros": "Datos financieros",
    "datos_personales": "Datos personales",
    "acceso_sesion": "Acceso / sesión / permisos",
    "dinero_pago": "Dinero / pago",
    # resultado observado
    "entrego_informacion": "Víctima entregó información",
    "pago_realizado": "Pago realizado",
    "descarga_ejecucion": "Descarga / ejecución",
    "acceso_tercero": "Acceso de un tercero",
    "sin_interaccion": "Sin interacción (rechazado)",
}

#: Rótulos de indicios (señales débiles, no identificación).
ROTULO_INDICIO = {
    "llamada_mencionada": "Llamada mencionada",
    "adjunto_mencionado": "Adjunto mencionado",
    "url_sospechosa": "URL / enlace presente",
    "transferencia_mencionada": "Pago / transferencia mencionado",
}

#: Tipo de vínculo entre categorías → rótulo legible.
ROTULO_TIPO_RELACION = {
    "mecanismo": "Mecanismo",
    "consecuencia": "Consecuencia",
    "coocurrencia": "Co-ocurrencia",
    "efecto": "Efecto (no categoría aparte)",
    "confirmada": "Confirmada por el analista",
}

#: Origen de una relación → (rótulo, clase CSS).
ROTULO_ORIGEN = {
    "analisis_textual": ("Análisis textual", "ct-src-auto"),
    "revision_humana": ("Revisión humana", "ct-src-hum"),
}

ROTULO_INDICADOR = {
    "url": "URL detectada",
    "correo": "Correo detectado",
    "telefono": "Teléfono detectado",
    "mencion_qr": "Mención de QR",
    "mencion_canales": "Canales mencionados",
    "mencion_dinero": "Mención de dinero/pago",
    "mencion_credenciales": "Mención de credenciales",
    "mencion_malware": "Mención de software",
}

#: Estado interno de clasificación → (rótulo, clase CSS).
ROTULOS_ESTADO = {
    "clasificado": ("Clasificado", "ct-ok"),
    "derivada_baja_confianza": ("Sin categoría estimada", "ct-warn"),
    "pendiente_clasificador": ("Clasificador no disponible", "ct-mute"),
}

ETIQUETAS = {
    "activo_critico": "Activo crítico",
    "servicio_afectado": "Servicio afectado",
    "datos_o_dinero_comprometidos": "Datos/dinero comprometidos",
    "alcance": "Alcance",
    "en_curso": "En curso",
}

ETIQUETAS_DESCRIPTIVOS = {
    "canal": "Canal de recepción",
    "sector": "Sector",
    "sistema_afectado": "Sistema afectado",
    "impacto": "Impacto",
    "usuarios_afectados": "Usuarios afectados",
}

#: Clase CSS del rótulo de prioridad (Baja → Crítica).
CLASE_PRIORIDAD = {"Baja": "ct-p-baja", "Media": "ct-p-media",
                   "Alta": "ct-p-alta", "Crítica": "ct-p-critica"}

#: Secciones de la consola — solo las que tienen funcionalidad real.
PAGINAS = ("Inicio", "Ingreso de reportes", "Bandeja de atención")

st.set_page_config(page_title="Cibertriaje — Consola de triaje",
                   page_icon="🛡", layout="wide")

# ---------------------------------------------------------------------------
# Tema visual de la consola (SOC sobrio; sin dependencias externas)
# ---------------------------------------------------------------------------

st.markdown("""
<style>
:root { color-scheme: dark; }
html, body, .stApp, [data-testid="stAppViewContainer"],
[data-testid="stAppViewBlockContainer"], .main {
    background-color: #070c14; color: #d7dee6;
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
}
[data-testid="stHeader"] { background: #070c14; }
.block-container { max-width: 1440px; padding-top: 1.1rem; }
p, span, label, .stMarkdown { color: #d7dee6; }
h1, h2, h3, h4, h5 { color: #e8eef5; letter-spacing: .01em; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
[data-testid="stCaptionContainer"] span, small { color: #8b98a5; }
hr, [data-testid="stDivider"] { border-color: #16212f; }

/* barra lateral */
[data-testid="stSidebar"] {
    background: #0a111c; border-right: 1px solid #16212f;
}
[data-testid="stSidebar"] .stMarkdown p { color: #cfd8e2; }

/* paneles */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #0c1420; border: 1px solid #16212f; border-radius: 10px;
    padding: .4rem;
}
/* entradas */
.stTextArea textarea, .stTextInput input {
    background: #070c14; color: #e6ecf2; border: 1px solid #223145;
    border-radius: 8px;
}
.stTextArea textarea:focus, .stTextInput input:focus {
    border-color: #2f80ed; box-shadow: 0 0 0 1px #2f80ed;
}
[data-baseweb="select"] > div, [data-baseweb="select"] > div > div {
    background: #070c14; border-color: #223145;
}
[data-baseweb="select"] span, [data-baseweb="select"] div,
[data-baseweb="select"] input { color: #e6ecf2; }
[data-baseweb="popover"] li, [data-baseweb="menu"] li { color: #e6ecf2; }
/* botones */
.stButton button { background: #12203a; color: #dfe7ef;
    border: 1px solid #223145; border-radius: 8px; font-weight: 600; }
.stButton button:hover { border-color: #2f80ed; color: #fff; }
.stButton button[kind="primary"] {
    background: #1d5fb8; border-color: #1d5fb8; color: #fff;
}
.stButton button[kind="primary"]:hover { background: #2470d4; }
/* métricas */
[data-testid="stMetricValue"] { color: #e8eef5; }
[data-testid="stMetricLabel"] p { color: #8b98a5; font-size: .78rem; }
/* expander */
[data-testid="stExpander"], [data-testid="stExpander"] details {
    background: #0a111c; border: 1px solid #16212f;
}
[data-testid="stExpander"] summary p { color: #aab6c2; }
/* alertas nativas: sobrias sobre fondo oscuro */
[data-testid="stAlert"], [data-testid="stAlert"] > div,
[data-baseweb="notification"] {
    background-color: #0c1420 !important; border-radius: 8px;
}
[data-testid="stAlert"] p, [data-testid="stAlert"] div,
[data-testid="stAlert"] span { color: #dfe7ef !important; }
[data-testid="stAlert"] svg { fill: #9aa7b4; }
/* tabs */
[data-baseweb="tab-list"] { border-bottom: 1px solid #16212f; }
[data-baseweb="tab"] { color: #8b98a5; }
[aria-selected="true"][data-baseweb="tab"] { color: #6aa7e8; }
/* código del detalle técnico */
.stCode, pre { background: #070c14 !important; border-radius: 8px; }
/* cargador de archivos (lote) */
[data-testid="stFileUploaderDropzone"] {
    background: #070c14; border: 1px dashed #223145; border-radius: 8px;
}
[data-testid="stFileUploaderDropzone"] span,
[data-testid="stFileUploaderDropzone"] small,
[data-testid="stFileUploaderDropzone"] p { color: #8b98a5; }
[data-testid="stFileUploaderDropzone"] button {
    background: #12203a; color: #dfe7ef; border: 1px solid #223145;
    border-radius: 8px;
}
section[data-testid="stFileUploaderDropzoneInstructions"] > div > span,
[data-testid="stFileUploaderDropzoneInstructions"] svg { color: #8b98a5; }

/* ---------- identidad y elementos propios ---------- */
.ct-header {
    display: flex; justify-content: space-between; align-items: center;
    gap: 1rem; padding: .9rem 1.2rem; margin-bottom: 1.1rem;
    background: #0c1420; border: 1px solid #16212f;
    border-left: 4px solid #1d5fb8; border-radius: 10px;
    flex-wrap: wrap;
}
.ct-brand { font-size: 1.35rem; font-weight: 800; letter-spacing: .14em;
    color: #e8eef5; }
.ct-brand b { color: #35b3b0; font-weight: 800; }
.ct-tagline { font-size: .82rem; color: #8b98a5; margin-top: .15rem; }
.ct-header-right { display: flex; gap: .5rem; align-items: center;
    flex-wrap: wrap; }
.ct-chip {
    display: inline-block; padding: .22rem .65rem; border-radius: 999px;
    font-size: .76rem; font-weight: 600; letter-spacing: .02em;
    border: 1px solid transparent; white-space: nowrap;
}
.ct-ok   { background: #12321f; color: #4fce7d; border-color: #1e4d30; }
.ct-warn { background: #33270e; color: #e6b34e; border-color: #574317; }
.ct-mute { background: #16212f; color: #9aa7b4; border-color: #223145; }
.ct-info { background: #0f2240; color: #79b6e8; border-color: #1f3d5c; }
.ct-legal { background: #0c1420; color: #8b98a5;
    border-color: #16212f; font-weight: 500; }

/* bienvenida */
.ct-hero {
    padding: 1.8rem 1.6rem; margin-bottom: 1.1rem;
    background: linear-gradient(135deg, #0d1a2e 0%, #0a111c 55%,
                #0c1420 100%);
    border: 1px solid #1b2f47; border-radius: 12px;
}
.ct-hero h2 { color: #e8eef5; font-size: 1.5rem; font-weight: 700;
    margin: 0 0 .35rem; }
.ct-hero .sub { color: #8fa3bd; font-size: .95rem; margin: 0; }

/* tarjetas KPI */
.ct-kpis { display: grid; grid-template-columns: repeat(4, 1fr);
    gap: .9rem; margin: .4rem 0 1rem; }
.ct-kpi {
    background: #0c1420; border: 1px solid #16212f; border-radius: 10px;
    padding: .95rem 1.05rem; border-top: 3px solid #2f80ed;
}
.ct-kpi .n { font-size: 1.9rem; font-weight: 800; color: #e8eef5;
    line-height: 1.1; }
.ct-kpi .l { font-size: .72rem; color: #8b98a5; font-weight: 600;
    text-transform: uppercase; letter-spacing: .07em;
    margin-top: .25rem; }
.ct-kpi.amber { border-top-color: #e6b34e; }
.ct-kpi.red { border-top-color: #f0564f; }
.ct-kpi.teal { border-top-color: #35b3b0; }

.ct-panel-title { font-size: .95rem; font-weight: 700; color: #e8eef5;
    letter-spacing: .05em; text-transform: uppercase; margin: .1rem 0 .2rem; }
.ct-section { font-size: .78rem; font-weight: 700; color: #6aa7e8;
    letter-spacing: .06em; text-transform: uppercase;
    margin: .75rem 0 .1rem; }
.ct-note { font-size: .78rem; color: #8b98a5; margin-bottom: .35rem; }

.ct-ficha-top { display: flex; align-items: center; gap: .7rem;
    margin: .1rem 0 .4rem; flex-wrap: wrap; }
.ct-id { font-family: "Consolas", "Courier New", monospace;
    font-size: 1.05rem; font-weight: 700; color: #e8eef5;
    letter-spacing: .04em; }
.ct-meta { font-size: .78rem; color: #8b98a5; }

.ct-banner { padding: .55rem .8rem; border-radius: 8px; font-size: .88rem;
    border: 1px solid; margin: .55rem 0; }
.ct-b-ok   { background: #0f2417; border-color: #1e4d30; color: #7bd49b; }
.ct-b-warn { background: #2b2110; border-color: #574317; color: #ecc57e; }
.ct-b-mute { background: #0c1420; border-color: #223145; color: #9aa7b4; }
.ct-b-prio { background: #0f2240; border-color: #1f3d5c; color: #a8cdf0; }
.ct-b-rev  { background: #241e30; border-color: #3d3352; color: #c3b3e8; }

.ct-empty { padding: 1.6rem 1rem; text-align: center; color: #6b7885;
    font-size: .86rem; border: 1px dashed #223145; border-radius: 8px;
    margin: .4rem 0; }
.ct-empty b { color: #9aa7b4; }

/* bandeja de atención */
table.ct-cola { width: 100%; border-collapse: collapse; font-size: .83rem; }
.ct-cola th { text-align: left; color: #8b98a5; font-weight: 600;
    font-size: .72rem; text-transform: uppercase; letter-spacing: .06em;
    padding: .4rem .6rem; border-bottom: 1px solid #223145; }
.ct-cola td { padding: .5rem .6rem; border-bottom: 1px solid #111a26;
    color: #cfd8e2; vertical-align: middle; }
.ct-cola tr:hover td { background: #0e1a2b; }
.ct-cola td:last-child, .ct-cola th:last-child { white-space: nowrap; }
.ct-cola tr.ct-sel td { background: #12203a; }
.ct-cola .ct-mono { font-family: Consolas, monospace; color: #e8eef5; }
.ct-dot { display: inline-block; width: .5rem; height: .5rem;
    border-radius: 50%; margin-right: .4rem; }
.ct-dot-ok { background: #4fce7d; } .ct-dot-warn { background: #e6b34e; }
.ct-dot-mute { background: #6b7885; }

/* chip de prioridad (estilo bandeja) */
.ct-pri { display: inline-block; padding: .14rem .55rem;
    border-radius: 999px; font-size: .74rem; font-weight: 700; }
.ct-p-baja { color: #9aa7b4; }
.ct-p-media { color: #79b6e8; }
.ct-p-alta { color: #e6b34e; }
.ct-p-critica { color: #f0867f; font-weight: 700; }
span.ct-pri.ct-p-baja { background: #16212f; }
span.ct-pri.ct-p-media { background: #0f2240; }
span.ct-pri.ct-p-alta { background: #33270e; }
span.ct-pri.ct-p-critica { background: #3a1a18; }

.ct-cat { color: #dfe7ef; } .ct-nocat { color: #6b7885;
    font-style: italic; }

/* panel de detalle */
.ct-det-cid { font-family: Consolas, monospace; font-size: 1.25rem;
    font-weight: 800; color: #e8eef5; letter-spacing: .03em; }
.ct-det-row { display: flex; justify-content: space-between; gap: .8rem;
    padding: .3rem 0; border-bottom: 1px solid #111a26;
    font-size: .84rem; }
.ct-det-row .k { color: #8b98a5; font-size: .76rem;
    text-transform: uppercase; letter-spacing: .05em; }
.ct-det-row .v { color: #dfe7ef; text-align: right; }
.ct-resumen { font-size: .84rem; color: #aab6c2; line-height: 1.45;
    background: #0a111c; border: 1px solid #16212f; border-radius: 8px;
    padding: .55rem .7rem; margin: .5rem 0; }

/* ficha — categorías relacionadas, modalidad, indicadores, evidencia */
.ct-rel { display: flex; align-items: flex-start; gap: .55rem;
    padding: .5rem .7rem; border: 1px solid #16212f; border-radius: 8px;
    margin: .4rem 0; background: #0a111c; }
.ct-rel-cat { font-weight: 700; color: #79b6e8; font-size: .85rem;
    white-space: nowrap; margin-top: .05rem; }
.ct-rel-body { font-size: .82rem; color: #cfd8e2; line-height: 1.35; }
.ct-rel-tipo { font-size: .7rem; font-weight: 600; color: #8b98a5;
    text-transform: uppercase; letter-spacing: .05em; }
.ct-src { display: inline-block; font-size: .68rem; font-weight: 600;
    padding: .1rem .45rem; border-radius: 999px; margin-left: .4rem;
    vertical-align: middle; }
.ct-src-auto { background: #0f2240; color: #79b6e8;
    border: 1px solid #1f3d5c; }
.ct-src-hum { background: #241e30; color: #c3b3e8;
    border: 1px solid #3d3352; }
.ct-mod-grid { display: grid; grid-template-columns: repeat(2, 1fr);
    gap: .3rem .9rem; font-size: .82rem; }
.ct-mod-row { display: flex; justify-content: space-between; gap: .6rem;
    padding: .28rem .5rem; border-bottom: 1px solid #111a26; }
.ct-mod-label { color: #8b98a5; font-size: .74rem; }
.ct-mod-val { color: #dfe7ef; text-align: right; }
.ct-mod-nd { color: #5b6774; font-style: italic; }
.ct-ind { display: flex; flex-wrap: wrap; gap: .35rem; margin: .3rem 0; }
.ct-ind-item { font-size: .74rem; background: #0f2240; color: #a8cdf0;
    padding: .18rem .55rem; border-radius: 6px;
    border: 1px solid #1f3d5c; }
.ct-ind-label { font-size: .7rem; color: #8b98a5;
    text-transform: uppercase; letter-spacing: .05em;
    margin-right: .45rem; }
.ct-indicio { font-size: .74rem; background: #16212f; color: #7d8a98;
    padding: .18rem .55rem; border-radius: 6px;
    border: 1px dashed #2e3d52; }
.ct-evid { font-size: .78rem; color: #9aa7b4; margin: .15rem 0; }
.ct-evid b { color: #c9d4e0; font-weight: 600; }
.ct-obs textarea { background: #070c14 !important; font-size: .83rem; }

/* pie del panel lateral */
.ct-side-foot { position: fixed; bottom: 1rem; font-size: .74rem;
    color: #6b7885; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Encabezado: identidad + estado del clasificador + aviso permanente
# ---------------------------------------------------------------------------

_chip_clasificador = (
    '<span class="ct-chip ct-ok">Clasificador operativo</span>'
    if _CLASIFICADOR_OK else
    '<span class="ct-chip ct-warn">Clasificador no disponible</span>')

st.markdown(f"""
<div class="ct-header">
  <div>
    <div class="ct-brand">CIBER<b>TRIAJE</b></div>
    <div class="ct-tagline">Sistema de clasificación y priorización
    de incidentes de ciberseguridad</div>
  </div>
  <div class="ct-header-right">
    <span class="ct-chip ct-legal">La clasificación y la prioridad son
    orientativas · Toda ficha requiere revisión humana</span>
    {_chip_clasificador}
  </div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Utilidades de presentación (sin texto inventado: solo lo que devuelve
# el servicio o la especificación aprobada)
# ---------------------------------------------------------------------------


def _esc(valor) -> str:
    """Escapa texto del reporte/servicio para insertarlo en HTML."""
    return html.escape(str(valor))


def _rotulo_categoria(ficha: dict) -> str:
    """Categoría con denominación oficial o ausencia honesta."""
    cat = ficha["categoria"]
    if cat is None:
        return "Sin categoría estimada"
    return f"{cat} — {NOMBRES_CATEGORIA.get(cat, cat)}"


def _rotulo_prioridad(ficha: dict) -> str:
    """Prioridad inicial: valor determinado o rango min–max."""
    p = ficha["prioridad"]
    return p["min"] if p["determinada"] else f"{p['min']} – {p['max']}"


def _fecha_legible(iso: str) -> str:
    """Fecha ISO 8601 → ``dd/mm/aaaa hh:mm UTC`` para el analista."""
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M UTC")
    except ValueError:
        return _esc(iso)


def _chip_estado(estado: str) -> str:
    """Chip HTML del estado de clasificación."""
    rotulo, clase = ROTULOS_ESTADO.get(estado, (estado, "ct-mute"))
    return f'<span class="ct-chip {clase}">{_esc(rotulo)}</span>'


def _chip_prioridad(nivel: str) -> str:
    clase = CLASE_PRIORIDAD.get(nivel, "ct-p-baja")
    return f'<span class="ct-pri {clase}">{_esc(nivel)}</span>'


def _chip_origen(origen: str) -> str:
    """Badge que distingue el origen de un dato derivado: análisis
    textual automático vs. confirmación de la revisión humana."""
    rotulo, clase = ROTULO_ORIGEN.get(origen, (origen, "ct-src-auto"))
    return f'<span class="ct-src {clase}">{_esc(rotulo)}</span>'


def _rotulo_mod(v: str) -> str:
    return _esc(ROTULO_MODALIDAD.get(v, v))


#: El canal comparte claves con la modalidad pero con rótulo neutro
#: («Mensajería», no «Phishing por mensajería»).
ROTULO_CANAL = {
    "correo": "Correo electrónico",
    "sms": "SMS",
    "llamada_voz": "Llamada / voz",
    "mensajeria": "Mensajería",
    "redes_sociales": "Redes sociales",
    "qr": "Código QR",
    "presencial": "Presencial",
}


def _rotulo_canal(v: str) -> str:
    return _esc(ROTULO_CANAL.get(v, v))


def _resumen_texto(texto: str, largo: int = 180) -> str:
    """Primeras palabras del reporte (vista previa, no interpretación)."""
    t = " ".join(str(texto).split())
    return _esc(t if len(t) <= largo else t[:largo].rstrip() + "…")


def _seccion_relacionadas(ficha: dict) -> None:
    """Categorías relacionadas con su vínculo y origen honesto."""
    rels = ficha.get("categorias_relacionadas") or []
    st.markdown('<div class="ct-section">Categorías relacionadas</div>',
                unsafe_allow_html=True)
    if not rels:
        st.caption("Ninguna identificada — el texto no evidencia "
                   "vínculos con otras categorías.")
        return
    for r in rels:
        origen = _chip_origen(r.get("origen", "analisis_textual"))
        tipo = _esc(ROTULO_TIPO_RELACION.get(
            r.get("tipo", ""), r.get("tipo", "")))
        nombre = _esc(NOMBRES_CATEGORIA.get(
            r["categoria"], r["categoria"]))
        st.markdown(
            f'<div class="ct-rel">'
            f'<span class="ct-rel-cat">{_esc(r["categoria"])} — '
            f'{nombre}</span>'
            f'<div class="ct-rel-body">'
            f'<div class="ct-rel-tipo">{tipo}{origen}</div>'
            f'{_esc(r.get("relacion", ""))}'
            f'</div></div>',
            unsafe_allow_html=True)
        for ev in r.get("evidencia", [])[:2]:
            st.markdown(f'<div class="ct-evid">↳ evidencia: '
                        f'<b>«{_esc(ev)}»</b></div>',
                        unsafe_allow_html=True)


def _seccion_modelo(ficha: dict) -> None:
    """Distribución del modelo: alternativas con probabilidad — salida
    honesta del clasificador, no relación semántica."""
    alts = (ficha["clasificacion"].get("alternativas") or [])[:3]
    if not alts:
        return
    texto = " · ".join(
        f"{a['categoria']} {a['probabilidad']:.2f}" for a in alts)
    st.caption(f"Distribución del modelo (probabilidades calibradas): "
               f"{texto}")


def _seccion_phishing(ficha: dict) -> None:
    """Engaño/phishing tipado por dimensiones independientes.

    Dimensiones multivaluadas (listas); lista vacía = «no
    determinado», renderizado en segundo plano. Los ``indicios`` —
    señales débiles que no alcanzan para identificar — se muestran
    diferenciados y nunca promovidos a modalidad/técnica.
    """
    ph = ficha.get("phishing")
    if not ph:
        return
    st.markdown('<div class="ct-section">Modalidad de phishing '
                '(análisis textual)</div>', unsafe_allow_html=True)
    if ph.get("estado") == "orientativo":
        st.caption("Posible caso para revisión: se detectó una "
                   "modalidad o recurso, pero la evidencia es "
                   "insuficiente para confirmar phishing.")

    mods = ph.get("modalidades") or []
    if mods:
        chips = " ".join(
            f'<span class="ct-ind-item">{_rotulo_mod(m)}</span>'
            for m in mods)
        st.markdown(f'<div class="ct-ind">{chips}</div>',
                    unsafe_allow_html=True)

    def _val_lista(vals, rotulo=_rotulo_mod):
        if not vals:
            return ('<span class="ct-mod-nd">no determinado</span>')
        return ('<span class="ct-mod-val">'
                + ", ".join(rotulo(v) for v in vals) + '</span>')

    filas = []
    for label, campo, rotulo in (
            ("Canal", "canal", _rotulo_canal),
            ("Recurso / destino", "recurso", _rotulo_mod),
            ("Estrategia", "estrategia_segmentacion", _rotulo_mod),
            ("Técnicas", "tecnicas", _rotulo_mod),
            ("Suplantación", "suplantacion", _rotulo_mod),
            ("Objetivo", "objetivo", _rotulo_mod),
            ("Acción solicitada", "accion_solicitada", _rotulo_mod),
            ("Información buscada", "informacion_buscada", _rotulo_mod),
            ("Resultado observado", "resultado_observado", _rotulo_mod)):
        filas.append(
            f'<div class="ct-mod-row"><span class="ct-mod-label">'
            f'{label}</span>{_val_lista(ph.get(campo) or [], rotulo)}</div>')
    st.markdown(f'<div class="ct-mod-grid">{"".join(filas)}</div>',
                unsafe_allow_html=True)

    # Indicios: señales débiles, visualmente diferenciados (borde
    # punteado) — no son identificación firme.
    indicios = ph.get("indicios") or []
    if indicios:
        chips = " ".join(
            f'<span class="ct-indicio" title="{_esc(i["detalle"])}">'
            f'{_esc(ROTULO_INDICIO.get(i["tipo"], i["tipo"]))}</span>'
            for i in indicios)
        st.markdown(
            f'<div class="ct-ind"><span class="ct-ind-label">'
            f'Indicios (sin evidencia suficiente)</span>{chips}</div>',
            unsafe_allow_html=True)


def _seccion_indicadores(ficha: dict) -> None:
    inds = ficha.get("indicadores") or []
    if not inds:
        return
    st.markdown('<div class="ct-section">Indicadores del reporte</div>',
                unsafe_allow_html=True)
    for ind in inds:
        vals = "".join(f'<span class="ct-ind-item">{_esc(v)}</span>'
                       for v in ind["valores"])
        st.markdown(
            f'<div class="ct-ind"><span class="ct-ind-label">'
            f'{_esc(ROTULO_INDICADOR.get(ind["tipo"], ind["tipo"]))}'
            f'</span>{vals}</div>',
            unsafe_allow_html=True)


def _agregar_relacion_humana(ficha: dict, categoria: str,
                             relacion: str) -> None:
    """Agrega una categoría relacionada confirmada en revisión humana.

    Distinta del análisis textual: lleva ``origen: revision_humana`` —
    la ficha nunca la mezcla con los vínculos automáticos."""
    rels = ficha.setdefault("categorias_relacionadas", [])
    if any(r["categoria"] == categoria and r.get("origen") ==
           "revision_humana" for r in rels):
        return
    rels.append({
        "categoria": categoria,
        "tipo": "confirmada",
        "relacion": relacion.strip() or
                    "vínculo confirmado por el analista",
        "origen": "revision_humana",
        "evidencia": [],
    })


def _analisis_completo(ficha: dict) -> None:
    """Análisis íntegro del reporte: resultado del modelo, señales,
    relaciones tipadas, dimensiones multiaxiales, evidencias, datos
    declarados y aportación del analista."""
    cl = ficha["clasificacion"]
    estado = cl["estado"]

    # Estado de clasificación (los tres estados reales del servicio)
    if estado == "clasificado":
        st.markdown(
            f'<div class="ct-banner ct-b-ok">Categoría principal: '
            f'<b>{_esc(_rotulo_categoria(ficha))}</b> — estimación del '
            f'modelo, sujeta a revisión humana</div>',
            unsafe_allow_html=True)
    elif estado == "derivada_baja_confianza":
        st.markdown(
            '<div class="ct-banner ct-b-warn"><b>Sin categoría '
            'estimada</b> — la confianza del modelo no alcanzó el '
            'nivel requerido; el reporte se deriva a revisión humana '
            'sin afirmar una categoría.</div>',
            unsafe_allow_html=True)
    else:
        st.markdown(
            f'<div class="ct-banner ct-b-mute"><b>Clasificador no '
            f'disponible</b> — {_esc(cl["motivo"])}</div>',
            unsafe_allow_html=True)

    _seccion_modelo(ficha)
    _seccion_relacionadas(ficha)
    _seccion_phishing(ficha)
    _seccion_indicadores(ficha)

    # Motivo de la clasificación + evidencia textual de las señales
    if cl.get("motivo"):
        st.markdown(
            f'<div class="ct-note">Motivo de la clasificación: '
            f'{_esc(cl["motivo"])}</div>',
            unsafe_allow_html=True)
    seniales = ficha.get("seniales") or {}
    if seniales:
        st.caption("Señales detectadas en el texto —")
        for nombre, frags in list(seniales.items())[:5]:
            st.markdown(
                f'<div class="ct-evid"><b>{_esc(nombre)}</b>: '
                + ", ".join(f"«{_esc(f)}»" for f in frags[:4])
                + '</div>', unsafe_allow_html=True)

    # Prioridad: presentación oficial del backend (D-B), sin reponerla
    st.markdown(
        f'<div class="ct-banner ct-b-prio"><b>Prioridad inicial</b> '
        f'— {_esc(ficha["prioridad"]["presentacion"])}</div>',
        unsafe_allow_html=True)

    st.markdown(
        '<div class="ct-banner ct-b-rev"><b>Pendiente de revisión '
        'humana</b> — la ficha es una orientación para el analista; '
        'la decisión es humana.</div>',
        unsafe_allow_html=True)

    # Campos relevantes de la entrada: solo lo declarado (nunca inferido)
    declarados = [f"{ETIQUETAS[c]}: {v}"
                  for c, v in ficha["campos_entrada"].items()
                  if v != "desconocido"]
    declarados += [f"{ETIQUETAS_DESCRIPTIVOS[c]}: {ficha[c]}"
                   for c in ETIQUETAS_DESCRIPTIVOS if ficha[c]]
    if declarados:
        st.caption("Datos declarados — " + " · ".join(declarados))
    else:
        st.caption("Datos declarados: ninguno — todos los campos "
                   "quedaron «desconocido».")

    # Observaciones del analista + relación confirmada por revisión
    st.markdown('<div class="ct-section">Aportación del analista</div>',
                unsafe_allow_html=True)

    def _guardar_obs(fid=ficha["id"]):
        val = st.session_state.get(f"obs_{fid}", "")
        for f_ in st.session_state.fichas:
            if f_["id"] == fid:
                f_["observaciones_analista"] = val or None

    st.text_area(
        "Observaciones del analista",
        value=ficha.get("observaciones_analista") or "",
        key=f"obs_{ficha['id']}", on_change=_guardar_obs,
        placeholder="Notas de la revisión humana (opcional)…",
        height=68, label_visibility="collapsed")

    col_rel, col_txt = st.columns([1, 2])
    opciones_rel = ["—"] + [f"{c} — {NOMBRES_CATEGORIA[c]}"
                            for c in NOMBRES_CATEGORIA]
    sel = col_rel.selectbox(
        "Agregar categoría relacionada (revisión humana)",
        opciones_rel, key=f"relcat_{ficha['id']}",
        label_visibility="collapsed")
    desc = col_txt.text_input(
        "Motivo del vínculo", key=f"relmot_{ficha['id']}",
        placeholder="Motivo del vínculo (opcional)…",
        label_visibility="collapsed")
    if sel != "—" and st.button("Confirmar relación",
                                key=f"relbtn_{ficha['id']}"):
        _agregar_relacion_humana(
            ficha, sel.split(" — ")[0], desc)
        st.rerun()

    for aviso in ficha["avisos"]:
        st.caption(f"⚠ {aviso}")

    with st.expander("Detalle técnico"):
        st.code(ficha_a_json(ficha), language="json")


def _panel_detalle(ficha: dict) -> None:
    """Panel de detalle del incidente: resumen limpio siempre visible;
    el análisis completo queda bajo «Ver análisis completo»."""
    cl = ficha["clasificacion"]

    pri = _rotulo_prioridad(ficha)
    pri_html = _chip_prioridad(pri) if ficha["prioridad"]["determinada"] \
        else f'<span class="ct-pri ct-p-baja">{_esc(pri)}</span>'
    st.markdown(
        f'<div class="ct-det-cid">{_esc(ficha["id"])}</div>'
        f'<div class="ct-ficha-top">{pri_html}'
        f'{_chip_estado(cl["estado"])}</div>',
        unsafe_allow_html=True)

    def _fila(k, v):
        return (f'<div class="ct-det-row"><span class="k">{_esc(k)}'
                f'</span><span class="v">{v}</span></div>')

    cat_html = _esc(_rotulo_categoria(ficha))
    conf = cl.get("confianza")
    conf_txt = f"{conf:.2f}" if conf is not None else "—"
    st.markdown(
        _fila("Categoría", cat_html)
        + _fila("Prioridad inicial", _esc(ficha["prioridad"]["presentacion"]))
        + _fila("Estado de revisión", _esc(ficha["estado_revision"]))
        + _fila("Confianza del modelo", _esc(conf_txt))
        + _fila("Lote", _esc(ficha.get("lote_id") or "—"))
        + _fila("Ingreso", _esc(_fecha_legible(ficha["fecha_ingreso"])))
        + _fila("Origen", _esc(ficha["origen"])),
        unsafe_allow_html=True)

    st.markdown('<div class="ct-section">Resumen del reporte</div>',
                unsafe_allow_html=True)
    st.markdown(f'<div class="ct-resumen">'
                f'{_resumen_texto(ficha["texto"])}</div>',
                unsafe_allow_html=True)

    with st.expander("Ver análisis completo", expanded=False):
        _analisis_completo(ficha)


def _tabla_bandeja(cola: list[dict], seleccionado: str | None) -> str:
    """Tabla HTML de la bandeja de atención (orden §9.3.5 aplicado)."""
    filas = []
    for x in cola:
        sel = ' class="ct-sel"' if x["id"] == seleccionado else ""
        if x["categoria"] is None:
            cat_html = '<span class="ct-nocat">Sin categoría ' \
                       'estimada</span>'
        else:
            cat_html = f'<span class="ct-cat">' \
                       f'{_esc(_rotulo_categoria(x))}</span>'
        rotulo, _ = ROTULOS_ESTADO.get(
            x["clasificacion"]["estado"],
            (x["clasificacion"]["estado"], "ct-mute"))
        dot = {"Clasificado": "ct-dot-ok",
               "Sin categoría estimada": "ct-dot-warn"}.get(
                   rotulo, "ct-dot-mute")
        pri = _rotulo_prioridad(x)
        pri_html = _chip_prioridad(pri) if x["prioridad"]["determinada"] \
            else _esc(pri)
        filas.append(
            f'<tr{sel}><td class="ct-mono">{_esc(x["id"])}</td>'
            f'<td class="ct-mono">{_esc(x.get("lote_id") or "—")}</td>'
            f'<td>{cat_html}</td><td>{pri_html}</td>'
            f'<td><span class="ct-dot {dot}"></span>{_esc(rotulo)}</td>'
            f'<td class="ct-meta">{_esc(x["estado_revision"])}</td>'
            f'<td class="ct-meta">'
            f'{_fecha_legible(x["fecha_ingreso"])}</td></tr>')
    return (
        '<table class="ct-cola"><thead><tr>'
        '<th>CID</th><th>Lote</th>'
        '<th>Categoría estimada</th><th>Prioridad</th>'
        '<th>Clasificación</th><th>Revisión</th><th>Fecha</th>'
        '</tr></thead><tbody>' + "".join(filas) + '</tbody></table>')


def _filtrar(cola: list[dict], consulta: str) -> list[dict]:
    """Filtra la bandeja por CID, lote, categoría o texto del reporte."""
    q = consulta.strip().lower()
    if not q:
        return cola
    return [x for x in cola
            if q in x["id"].lower()
            or q in (x.get("lote_id") or "").lower()
            or q in (x["categoria"] or "").lower()
            or q in _rotulo_categoria(x).lower()
            or q in x["texto"].lower()]


# ---------------------------------------------------------------------------
# Estado de sesión y lógica de ingreso
# ---------------------------------------------------------------------------

if "fichas" not in st.session_state:
    st.session_state.fichas = []
if "seq_lote" not in st.session_state:
    st.session_state.seq_lote = 0


def _agregar_ficha(ficha: dict) -> bool:
    """Agrega la ficha a la bandeja si su ``id`` no está ya registrado.

    Devuelve ``True`` si se agregó, ``False`` si era duplicada — el
    identificador es la clave de unicidad (un mismo reporte triado
    dos veces no debe aparecer dos veces)."""
    if any(f["id"] == ficha["id"] for f in st.session_state.fichas):
        return False
    st.session_state.fichas.append(ficha)
    return True


def _nuevo_lote_id() -> str:
    """Identificador de lote: ``LT-<año>-<secuencia de sesión>``."""
    st.session_state.seq_lote += 1
    return f"LT-{datetime.now().year}-{st.session_state.seq_lote:02d}"


def _procesar_uno(texto: str, origen: str, campos: dict | None = None,
                  lote_id: str | None = None, **descriptivos) -> dict:
    """Procesa un reporte y registra su pertenencia al lote (si hay)."""
    ficha = procesar_reporte(texto, campos=campos or None,
                             origen=origen, **descriptivos)
    if lote_id:
        ficha["lote_id"] = lote_id
    return ficha


def _campos_declarados() -> dict:
    """Campos de §9.1 declarados en el formulario (≠ «desconocido»)."""
    return {c: st.session_state[f"campo_{c}"]
            for c in ETIQUETAS
            if st.session_state.get(f"campo_{c}") != "desconocido"}


def _descriptivos_ingreso() -> dict:
    """Campos descriptivos opcionales del formulario de unidad."""
    return {c: (st.session_state.get(f"desc_{c}") or None)
            for c in ETIQUETAS_DESCRIPTIVOS}


def _on_procesar_unidad() -> None:
    """Callback del botón «Procesar reporte» (ingreso por unidad).

    Corre antes del renderizado: puede redirigir a la bandeja."""
    st.session_state.pop("error_ingreso", None)
    st.session_state.pop("aviso_ingreso", None)
    try:
        ficha = _procesar_uno(
            st.session_state.get("txt_unidad", ""),
            origen=st.session_state.get("origen_unidad")
                   or "ingreso manual",
            campos=_campos_declarados(),
            **_descriptivos_ingreso())
        if _agregar_ficha(ficha):
            st.session_state.sel_ficha = ficha["id"]
            st.session_state.pagina = "Bandeja de atención"
        else:
            st.session_state.error_ingreso = (
                f"La ficha {ficha['id']} ya está en la bandeja.")
    except (TypeError, ValueError) as exc:
        st.session_state.error_ingreso = f"Reporte rechazado: {exc}"


def _on_procesar_lote() -> None:
    """Callback del botón «Procesar lote» (ingreso masivo).

    Cada línea se procesa de forma independiente: un reporte
    inválido no provoca la pérdida de los demás."""
    st.session_state.pop("error_lote", None)
    st.session_state.pop("resumen_lote", None)
    lineas = [ln.strip()
              for ln in st.session_state.get("txt_lote", "").splitlines()
              if ln.strip()]
    archivo = st.session_state.get("archivo_lote")
    if archivo is not None:
        lineas += [ln.strip() for ln in
                   archivo.getvalue().decode("utf-8", "replace")
                   .splitlines() if ln.strip()]
    if not lineas:
        st.session_state.error_lote = (
            "El lote no contiene reportes: pegue un reporte por "
            "línea o suba un archivo .txt.")
        return
    lote_id = _nuevo_lote_id()
    agregados, duplicados, errores = [], [], []
    for i, linea in enumerate(lineas, 1):
        try:
            ficha = _procesar_uno(linea, origen="ingreso por lote",
                                  lote_id=lote_id)
            if _agregar_ficha(ficha):
                agregados.append(ficha["id"])
            else:
                duplicados.append(ficha["id"])
        except (TypeError, ValueError) as exc:
            errores.append((i, str(exc)))
    if agregados:
        st.session_state.sel_ficha = agregados[-1]
    st.session_state.resumen_lote = {
        "lote_id": lote_id, "agregados": len(agregados),
        "duplicados": len(duplicados), "errores": errores,
        "ultimo": agregados[-1] if agregados else None}


def _ir_a(pagina: str) -> None:
    """Callback de navegación programática (botones de acceso)."""
    st.session_state.pagina = pagina


# ---------------------------------------------------------------------------
# Secciones de la consola
# ---------------------------------------------------------------------------


def _pagina_inicio() -> None:
    """Bienvenida neutral + indicadores calculados de la sesión."""
    st.markdown("""
    <div class="ct-hero">
      <h2>Te damos la bienvenida a Cibertriaje</h2>
      <p class="sub">Sistema de clasificación y priorización de
      incidentes de ciberseguridad</p>
    </div>
    """, unsafe_allow_html=True)

    fichas = st.session_state.fichas
    n_pend = sum(1 for f in fichas
                 if f["estado_revision"].startswith("pendiente"))
    n_crit = sum(1 for f in fichas
                 if f["prioridad"]["determinada"]
                 and f["prioridad"]["min"] == "Crítica")
    n_sincat = sum(1 for f in fichas if f["categoria"] is None)

    st.markdown(
        '<div class="ct-kpis">'
        f'<div class="ct-kpi"><div class="n">{len(fichas)}</div>'
        '<div class="l">Reportes procesados</div></div>'
        f'<div class="ct-kpi amber"><div class="n">{n_pend}</div>'
        '<div class="l">Pendientes de revisión humana</div></div>'
        f'<div class="ct-kpi red"><div class="n">{n_crit}</div>'
        '<div class="l">Prioridad crítica</div></div>'
        f'<div class="ct-kpi teal"><div class="n">{n_sincat}</div>'
        '<div class="l">Sin categoría estimada</div></div>'
        '</div>', unsafe_allow_html=True)
    st.caption("Los indicadores se calculan sobre los reportes "
               "procesados en esta sesión.")

    col_ing, col_ban = st.columns(2)
    col_ing.button("Ingresar reportes", type="primary",
                   use_container_width=True,
                   on_click=_ir_a, args=("Ingreso de reportes",))
    col_ban.button("Abrir bandeja de atención",
                   use_container_width=True,
                   on_click=_ir_a, args=("Bandeja de atención",))

    if fichas:
        st.markdown('<div class="ct-section">Últimos reportes '
                    'procesados</div>', unsafe_allow_html=True)
        st.markdown(_tabla_bandeja(
            ordenar_fichas(fichas)[:5],
            st.session_state.get("sel_ficha")), unsafe_allow_html=True)


def _campos_opcionales(prefijo: str = "") -> None:
    """Campos declarables (§9.1 + descriptivos) — opcionales: lo no
    declarado queda «desconocido», sin bloquear el procesamiento."""
    with st.expander("Datos declarados del reporte (opcional)",
                     expanded=False):
        st.caption("Declare solo lo que el reporte afirma (docs/02 "
                   "§9.1); lo no declarado queda «desconocido» y no "
                   "se infiere.")
        fila1 = st.columns(3)
        fila2 = st.columns(2)
        for col, campo in zip(fila1 + fila2, ETIQUETAS):
            opciones = list(VALORES_CON_DESCONOCIDO[campo])
            col.selectbox(ETIQUETAS[campo], options=opciones,
                          index=len(opciones) - 1, key=f"campo_{campo}")
        st.caption("Datos complementarios: se registran en la ficha; "
                   "no modifican la prioridad.")
        fila_d1 = st.columns(3)
        fila_d2 = st.columns(2)
        for col, (campo, etiqueta) in zip(
                fila_d1 + fila_d2, ETIQUETAS_DESCRIPTIVOS.items()):
            col.text_input(etiqueta, key=f"desc_{campo}")
        st.text_input("Origen del reporte", value="ingreso manual",
                      key="origen_unidad")


def _pagina_ingreso() -> None:
    """Recepción: por unidad (reporte individual) y por lote."""
    tab_unidad, tab_lote = st.tabs(["Por unidad", "Por lote"])

    with tab_unidad:
        st.markdown('<div class="ct-panel-title">Ingreso por '
                    'unidad</div>', unsafe_allow_html=True)
        st.caption("Pegue o transcriba el texto del reporte recibido. "
                   "No es necesario completar otros datos para "
                   "procesarlo.")
        st.text_area(
            "Texto del reporte", key="txt_unidad",
            placeholder="Pegue aquí el reporte recibido…",
            height=140, label_visibility="collapsed")
        _campos_opcionales()
        st.button("Procesar reporte", type="primary",
                  on_click=_on_procesar_unidad)
        if st.session_state.get("error_ingreso"):
            st.error(st.session_state.error_ingreso)

    with tab_lote:
        st.markdown('<div class="ct-panel-title">Ingreso por '
                    'lote</div>', unsafe_allow_html=True)
        st.caption("Varios reportes en una única operación: **un "
                   "reporte por línea**, pegados o en un archivo "
                   ".txt. Cada uno se procesa de forma independiente "
                   "y recibe su propio identificador; el lote los "
                   "agrupa.")
        st.text_area(
            "Reportes del lote (uno por línea)", key="txt_lote",
            placeholder="Reporte uno…\nReporte dos…\nReporte tres…",
            height=140, label_visibility="collapsed")
        st.file_uploader("Archivo .txt (opcional, un reporte por "
                         "línea)", type=["txt"], key="archivo_lote",
                         label_visibility="collapsed")
        st.button("Procesar lote", type="primary",
                  on_click=_on_procesar_lote)
        if st.session_state.get("error_lote"):
            st.error(st.session_state.error_lote)
        res = st.session_state.get("resumen_lote")
        if res:
            st.success(
                f"Lote {res['lote_id']}: {res['agregados']} reporte(s) "
                f"procesados"
                + (f", {res['duplicados']} ya estaban en la bandeja"
                   if res['duplicados'] else "")
                + (f", {len(res['errores'])} línea(s) rechazada(s)"
                   if res['errores'] else "")
                + ".")
            for nro, msg in res["errores"]:
                st.warning(f"Línea {nro}: {msg}")
            if res["ultimo"]:
                st.button("Ver en la bandeja de atención",
                          key="ir_lote",
                          on_click=_ir_a,
                          args=("Bandeja de atención",))


def _pagina_bandeja() -> None:
    """Bandeja de atención: tabla ordenada (§9.3.5) + panel detalle."""
    fichas = st.session_state.fichas
    col_lista, col_det = st.columns([7, 5], gap="large")

    with col_lista:
        with st.container(border=True):
            st.markdown('<div class="ct-panel-title">Bandeja de '
                        'atención</div>', unsafe_allow_html=True)
            st.caption(
                "Ordenada por prioridad: la de mayor prioridad "
                "posible primero, después la más antigua (docs/02 "
                "§9.3.5). Las fichas se conservan únicamente durante "
                "esta sesión.")
            st.text_input(
                "Buscar por CID, categoría o palabra clave",
                key="buscar",
                placeholder="Buscar por CID, categoría o palabra "
                            "clave…",
                label_visibility="collapsed")
            if not fichas:
                st.markdown(
                    '<div class="ct-empty"><b>La bandeja está '
                    'vacía.</b><br>Los reportes procesados aparecerán '
                    'aquí ordenados por prioridad.</div>',
                    unsafe_allow_html=True)
            else:
                cola = ordenar_fichas(fichas)
                visible = _filtrar(
                    cola, st.session_state.get("buscar", ""))
                ids = [x["id"] for x in cola]
                if st.session_state.get("sel_ficha") not in ids:
                    st.session_state.sel_ficha = ids[-1]
                if visible:
                    st.markdown(
                        _tabla_bandeja(
                            visible, st.session_state.sel_ficha),
                        unsafe_allow_html=True)
                    if len(visible) < len(cola):
                        st.caption(f"{len(visible)} de {len(cola)} "
                                   "reportes coinciden con la "
                                   "búsqueda.")
                else:
                    st.caption("Ningún reporte coincide con la "
                               "búsqueda.")
                st.selectbox("Incidente a consultar",
                             options=ids, key="sel_ficha")

    with col_det:
        with st.container(border=True):
            st.markdown('<div class="ct-panel-title">Detalle del '
                        'incidente</div>', unsafe_allow_html=True)
            if fichas:
                por_id = {x["id"]: x for x in fichas}
                _panel_detalle(
                    por_id[st.session_state.sel_ficha])
            else:
                st.markdown(
                    '<div class="ct-empty"><b>Sin incidente '
                    'seleccionado</b><br>Procese un reporte para '
                    'generar su ficha técnica.</div>',
                    unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Barra lateral: navegación + estado del sistema
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("### CIBERTRIAJE")
    st.radio("Sección", list(PAGINAS), key="pagina",
             label_visibility="collapsed")
    st.divider()
    st.caption(f"{len(st.session_state.fichas)} reporte(s) en esta "
               "sesión")
    if _CLASIFICADOR_OK:
        st.caption("Sistema operativo · baseline_v3")
    else:
        st.caption("Clasificador no disponible")

_pagina = st.session_state.get("pagina", "Inicio")
if _pagina == "Ingreso de reportes":
    _pagina_ingreso()
elif _pagina == "Bandeja de atención":
    _pagina_bandeja()
else:
    _pagina_inicio()
