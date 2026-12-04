"""Pruebas de integración de la consola Streamlit (``app/streamlit_app.py``).

Usa ``streamlit.testing.v1.AppTest`` para ejecutar la app en modo headless.
Se salta si streamlit no está instalado (la app es opcional para el
núcleo del proyecto).

Verifica: arranque sin excepciones, bienvenida neutral, navegación,
ingreso por unidad y por lote → fichas con la clasificación del
baseline_v3 (``clasificado`` o derivada por baja confianza;
``pendiente_clasificador`` solo si falta el modelo), identificadores
de lote que agrupan sin perder reportes por errores individuales, los
tres estados del clasificador sin categoría inventada en la abstención,
denominación oficial R1–R6, prioridad con ``presentacion`` del backend,
marca de revisión humana y alcance de sesión, bandeja ordenada (§9.3.5)
con búsqueda, consulta de fichas y estados vacíos.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

APP = str(Path(__file__).resolve().parent.parent / "app"
          / "streamlit_app.py")

try:  # las aserciones de categoría dependen del modelo disponible
    import inferencia as _inf
    _MODELO_OK = _inf.artefactos_disponibles()
except Exception:
    _MODELO_OK = False


def _app():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    return at


def _ir_a(at, pagina):
    """Navega a una sección de la consola."""
    at.session_state["pagina"] = pagina
    at.run()


def _boton(at, label):
    return next(b for b in at.button if b.label == label)


def _procesar(at, texto, pagina_ingreso=True):
    """Ingresa ``texto`` en «Por unidad» y pulsa «Procesar reporte»."""
    if pagina_ingreso:
        _ir_a(at, "Ingreso de reportes")
    next(t for t in at.text_area
         if t.label == "Texto del reporte").set_value(texto)
    at.run()
    _boton(at, "Procesar reporte").click().run()


def test_app_arranca_sin_excepciones():
    at = _app()
    assert not at.exception
    assert at.session_state["pagina"] == "Inicio"


def test_bienvenida_neutral():
    """Bienvenida sin asumir rol del usuario."""
    at = _app()
    html = " ".join("\n".join(m.value for m in at.markdown).split())
    assert "Te damos la bienvenida a Cibertriaje" in html
    assert ("Sistema de clasificación y priorización de incidentes"
            in html)
    assert "Analista" not in html.split("bienvenida")[0]


def test_estado_vacio_sin_reportes():
    """Bandeja vacía y sin incidente seleccionado: estados claros."""
    at = _app()
    _ir_a(at, "Bandeja de atención")
    assert not at.exception
    html = "\n".join(m.value for m in at.markdown)
    assert "La bandeja está vacía" in html
    assert "Sin incidente seleccionado" in html


def test_ingreso_genera_ficha_clasificada():
    at = _app()
    _procesar(at, "Un correo pidió credenciales.")
    assert not at.exception
    fichas = at.session_state["fichas"]
    assert len(fichas) == 1
    f = fichas[0]
    if _MODELO_OK:
        assert f["categoria"] == "R4"  # reporte de phishing; modelo fijo
        assert f["clasificacion"]["estado"] == "clasificado"
        assert f["clasificacion"]["confianza"] >= \
            f["clasificacion"]["umbral_tau"]
    else:
        assert f["categoria"] is None
        assert f["clasificacion"]["estado"] == "pendiente_clasificador"
    assert f["estado_revision"] == "pendiente de revisión humana"
    assert f["requiere_revision_humana"] is True
    # tras procesar, la consola muestra la bandeja con el reporte
    assert at.session_state["pagina"] == "Bandeja de atención"
    html = "\n".join(m.value for m in at.markdown)
    assert f["id"] in html


def test_reporte_vacio_rechazado():
    at = _app()
    _ir_a(at, "Ingreso de reportes")
    _boton(at, "Procesar reporte").click().run()
    assert not at.session_state["fichas"]
    assert len(at.error) == 1
    assert "rechazado" in at.error[0].value.lower()


def test_campos_marcados_llegan_a_la_ficha():
    at = _app()
    _ir_a(at, "Ingreso de reportes")
    next(t for t in at.text_area
         if t.label == "Texto del reporte").set_value(
        "Servicio caído y en curso.")
    # en_curso es el 5º selectbox (índice 4); "sí" está en índice 1
    at.selectbox[4].set_value("sí")
    at.run()
    _boton(at, "Procesar reporte").click().run()
    f = at.session_state["fichas"][0]
    assert f["campos_entrada"]["en_curso"] == "sí"
    assert "en_curso" not in f["prioridad"]["campos_faltantes"]


def _text_input_por_label(at, label):
    return next(t for t in at.text_input if t.label == label)


def test_datos_del_reporte_llegan_a_la_ficha():
    at = _app()
    _ir_a(at, "Ingreso de reportes")
    next(t for t in at.text_area
         if t.label == "Texto del reporte").set_value(
        "Phishing reportado por correo.")
    _text_input_por_label(at, "Canal de recepción").set_value("correo")
    _text_input_por_label(at, "Sector").set_value("financiero")
    _text_input_por_label(at, "Sistema afectado").set_value("casilla")
    _text_input_por_label(at, "Impacto").set_value("credenciales expuestas")
    _text_input_por_label(at, "Usuarios afectados").set_value("1 persona")
    at.run()
    _boton(at, "Procesar reporte").click().run()
    f = at.session_state["fichas"][0]
    assert f["canal"] == "correo"
    assert f["sector"] == "financiero"
    assert f["sistema_afectado"] == "casilla"
    assert f["impacto"] == "credenciales expuestas"
    assert f["usuarios_afectados"] == "1 persona"


def test_ingreso_sin_campos_no_bloquea():
    """Ningún metadato es obligatorio: texto solo alcanza."""
    at = _app()
    _procesar(at, "Reporte sin ningún dato adicional.")
    assert not at.exception
    f = at.session_state["fichas"][0]
    assert all(v == "desconocido"
               for v in f["campos_entrada"].values())
    assert f["canal"] is None


def test_ingreso_por_lote_agrupa_y_respeta_errores():
    """El lote asigna identificador propio, CID por reporte y no
    pierde los válidos aunque una línea esté vacía/inválida."""
    at = _app()
    _ir_a(at, "Ingreso de reportes")
    lineas = ("Primer reporte del lote.\n"
              "Segundo reporte del lote.\n"
              "\n"  # línea vacía: se ignora
              "Tercer reporte del lote.")
    next(t for t in at.text_area
         if t.label == "Reportes del lote (uno por línea)"
         ).set_value(lineas)
    at.run()
    _boton(at, "Procesar lote").click().run()
    assert not at.exception
    fichas = at.session_state["fichas"]
    assert len(fichas) == 3
    lotes = {f["lote_id"] for f in fichas}
    assert len(lotes) == 1
    assert next(iter(lotes)).startswith("LT-")
    assert all(f["origen"] == "ingreso por lote" for f in fichas)
    res = at.session_state["resumen_lote"]
    assert res["agregados"] == 3 and not res["errores"]


def test_lote_vacio_rechazado():
    at = _app()
    _ir_a(at, "Ingreso de reportes")
    _boton(at, "Procesar lote").click().run()
    assert not at.session_state["fichas"]
    assert len(at.error) == 1
    assert "no contiene reportes" in at.error[0].value


def test_bandeja_ordenada_visible():
    """La bandeja muestra primero la ficha de mayor prioridad (§9.3.5)."""
    at = _app()
    # 1) reporte ambiguo: todo desconocido → Baja–Crítica
    _procesar(at, "Reporte sin detalles.")
    # 2) reporte crítico determinado
    _ir_a(at, "Ingreso de reportes")
    next(t for t in at.text_area
         if t.label == "Texto del reporte").set_value(
        "Servicio caído, datos expuestos, en curso.")
    for i, valor in enumerate(("sí", "sí", "sí", "organización", "sí")):
        at.selectbox[i].set_value(valor)
    at.run()
    _boton(at, "Procesar reporte").click().run()

    fichas = at.session_state["fichas"]
    assert len(fichas) == 2
    critica = fichas[1]
    assert critica["prioridad"]["min"] == "Crítica"

    tabla = next(m.value for m in at.markdown
                 if 'class="ct-cola"' in m.value)
    assert tabla.index(critica["id"]) < tabla.index(fichas[0]["id"])
    # columna Lote presente; los de unidad muestran «—»
    assert "<th>Lote</th>" in tabla


def test_bandeja_filtra_por_busqueda():
    at = _app()
    _procesar(at, "Un correo pidió credenciales.")
    _procesar(at, "El servidor no responde, caída total.")
    _ir_a(at, "Bandeja de atención")
    _text_input_por_label(
        at, "Buscar por CID, categoría o palabra clave").set_value(
        "credenciales")
    at.run()
    tabla = next(m.value for m in at.markdown
                 if 'class="ct-cola"' in m.value)
    fichas = at.session_state["fichas"]
    esperado = next(f for f in fichas if "credenciales" in f["texto"])
    assert esperado["id"] in tabla


def test_ingreso_sucesivo_acumula_en_la_bandeja():
    at = _app()
    for texto in ("Primer reporte recibido.",
                  "Segundo reporte recibido.",
                  "Tercer reporte recibido."):
        _procesar(at, texto)
    assert not at.exception
    assert len(at.session_state["fichas"]) == 3
    tabla = next(m.value for m in at.markdown
                 if 'class="ct-cola"' in m.value)
    for f in at.session_state["fichas"]:
        assert f["id"] in tabla


def test_ficha_muestra_denominacion_oficial_de_categoria():
    """El detalle presenta «R4 — Phishing», no el código a secas."""
    at = _app()
    _procesar(at, "Un correo pidió credenciales.")
    assert not at.exception
    if _MODELO_OK:
        f = at.session_state["fichas"][0]
        assert f["clasificacion"]["estado"] == "clasificado"
        html = "\n".join(m.value for m in at.markdown)
        assert "R4 — Phishing" in html


def test_abstencion_no_afirma_categoria():
    """Confianza insuficiente: ninguna parte de la UI afirma un R1–R6."""
    import re
    at = _app()
    _procesar(at, "Aviso Cuenta bloqueada")
    assert not at.exception
    f = at.session_state["fichas"][0]
    assert f["categoria"] is None
    if _MODELO_OK:
        assert f["clasificacion"]["estado"] == "derivada_baja_confianza"
    tabla = next(m.value for m in at.markdown
                 if 'class="ct-cola"' in m.value)
    assert not re.search(r"R[1-6] — ", tabla)
    assert "Sin categoría estimada" in tabla


def test_avisos_permanentes_visibles():
    """Revisión humana obligatoria y alcance de sesión, siempre visibles."""
    at = _app()
    html = "\n".join(m.value for m in at.markdown)
    assert "revisión humana" in html
    assert any("esta sesión" in c.value for c in at.caption)


def test_consultar_ficha_desde_la_bandeja():
    """El selector permite ver el detalle de cualquier reporte."""
    at = _app()
    _procesar(at, "Reporte uno sin detalles.")
    _procesar(at, "Un correo pidió credenciales.")
    fichas = at.session_state["fichas"]
    assert len(fichas) == 2
    # el reporte recién procesado queda seleccionado
    assert at.session_state["sel_ficha"] == fichas[1]["id"]
    # consultar la primera ficha de la bandeja
    sel = next(sb for sb in at.selectbox
               if sb.label == "Incidente a consultar")
    sel.set_value(fichas[0]["id"]).run()
    assert not at.exception
    html = "\n".join(m.value for m in at.markdown)
    assert fichas[0]["id"] in html


def test_detalle_muestra_resumen_sin_sobrecarga():
    """El panel muestra CID, lote, categoría, prioridad, estado y
    resumen; el análisis completo queda bajo demanda."""
    at = _app()
    _procesar(at, "Un correo pidió credenciales.")
    html = "\n".join(m.value for m in at.markdown)
    for campo in ("Categoría", "Prioridad inicial", "Estado de revisión",
                  "Confianza del modelo", "Lote", "Resumen del reporte"):
        assert campo in html
    assert any(e.label == "Ver análisis completo"
               for e in at.expander)


def test_sin_extraccion_inventada():
    """Sin campos declarados, la ficha no muestra datos 'detectados'."""
    at = _app()
    _procesar(at, "Reporte sin campos.")
    assert not at.exception
    assert any("Datos declarados: ninguno" in c.value
               for c in at.caption)


def test_ficha_presenta_prioridad_con_presentacion_oficial():
    """La ficha usa ``prioridad.presentacion`` (formato D-B aprobado)."""
    at = _app()
    _procesar(at, "Reporte ambiguo sin detalles.")
    f = at.session_state["fichas"][0]
    html = "\n".join(m.value for m in at.markdown)
    assert f["prioridad"]["presentacion"] in html


def test_kpis_reflejan_reportes_reales():
    """Los indicadores de Inicio se calculan de la sesión, no son fijos."""
    at = _app()
    _procesar(at, "Un correo pidió credenciales.")
    _ir_a(at, "Inicio")
    html = "\n".join(m.value for m in at.markdown)
    assert '<div class="n">1</div>' in html
    assert "Reportes procesados" in html
    assert "Pendientes de revisión humana" in html
