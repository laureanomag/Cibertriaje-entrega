"""Pruebas del servicio de triaje y la ficha técnica (``src/triaje.py``).

Contratos verificados:
- La ficha tiene los campos del anteproyecto: identificador, categoría,
  prioridad, campos de entrada, fecha y estado de revisión.
- La categoría es honesta: la estima ``inferencia`` con el baseline_v3
  operativo (``clasificado`` con confianza ≥ τ*, o
  ``derivada_baja_confianza`` sin categoría afirmada); sin stack de ML o
  sin artefactos, el estado es ``pendiente_clasificador`` — nunca una
  predicción simulada.
- Todo campo de prioridad no afirmado queda ``desconocido`` (§9.1);
  valores inválidos o campos extra se rechazan.
- Toda ficha requiere revisión humana, sin excepción.
- La cola ordena según §9.3.5.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import priorizacion as pr
import triaje

FECHA = "2026-11-28T18:00:00+00:00"
TEXTO = "Recibimos un correo que pedía las credenciales del usuario."


def _ficha(**kw):
    kw.setdefault("fecha", FECHA)
    return triaje.procesar_reporte(TEXTO, **kw)


# ---------------------------------------------------------------------------
# Estructura de la ficha (campos exigidos por el anteproyecto)
# ---------------------------------------------------------------------------

def test_ficha_tiene_los_campos_exigidos():
    f = _ficha()
    for clave in ("id", "fecha_ingreso", "categoria", "prioridad",
                  "campos_entrada", "estado_revision", "texto",
                  "clasificacion", "origen", "requiere_revision_humana",
                  "avisos"):
        assert clave in f, f"falta {clave} en la ficha"


def test_ficha_es_json_serializable():
    import json
    json.loads(triaje.ficha_a_json(_ficha()))


def test_id_determinista_y_externo():
    assert _ficha()["id"] == _ficha()["id"]
    assert _ficha()["id"].startswith("REP-")
    assert _ficha(reporte_id="INC-7")["id"] == "INC-7"


def test_ids_distintos_para_textos_distintos():
    a = triaje.procesar_reporte("texto A", fecha=FECHA)
    b = triaje.procesar_reporte("texto B", fecha=FECHA)
    assert a["id"] != b["id"]


def test_fecha_por_defecto_es_iso_utc():
    f = triaje.procesar_reporte(TEXTO)
    assert f["fecha_ingreso"].endswith("+00:00")


# ---------------------------------------------------------------------------
# Categoría honesta — inferencia real o estado explícito, nunca simulada
# ---------------------------------------------------------------------------

_HAY_CLASIFICADOR = (
    triaje._inferencia is not None
    and triaje._inferencia.artefactos_disponibles())
requiere_clasificador = pytest.mark.skipif(
    not _HAY_CLASIFICADOR,
    reason="stack de ML o artefactos de baseline_v3 no disponibles")

TEXTO_OOD = "Lorem ipsum dolor sit amet, consectetur adipiscing elit."


@requiere_clasificador
def test_categoria_estimada_por_el_clasificador():
    f = _ficha()
    assert f["categoria"] == "R4"  # TEXTO describe phishing; modelo fijo
    cl = f["clasificacion"]
    assert cl["estado"] == "clasificado"
    assert cl["confianza"] >= cl["umbral_tau"]
    assert cl["modelo"] == "svm_lineal"
    assert any("revisión humana" in a for a in f["avisos"])


@requiere_clasificador
def test_abstencion_no_afirma_categoria():
    f = triaje.procesar_reporte(TEXTO_OOD, fecha=FECHA)
    cl = f["clasificacion"]
    assert f["categoria"] is None
    assert cl["estado"] == "derivada_baja_confianza"
    assert cl["confianza"] < cl["umbral_tau"]
    assert any("categoría no asignada" in a for a in f["avisos"])


def test_sin_stack_ml_estado_pendiente(monkeypatch):
    monkeypatch.setattr(triaje, "_inferencia", None)
    f = _ficha()
    assert f["categoria"] is None
    assert f["clasificacion"]["estado"] == "pendiente_clasificador"
    assert "clasificador" in f["clasificacion"]["motivo"]
    assert f["clasificacion"]["confianza"] is None
    assert any("categoría no asignada" in a for a in f["avisos"])


def test_artefactos_faltantes_estado_pendiente(monkeypatch):
    class _SinArtefactos:
        @staticmethod
        def clasificar(texto):
            raise FileNotFoundError("artefacto del clasificador no "
                                    "encontrado: /inexistente")
    monkeypatch.setattr(triaje, "_inferencia", _SinArtefactos)
    f = _ficha()
    assert f["categoria"] is None
    assert f["clasificacion"]["estado"] == "pendiente_clasificador"
    assert "artefacto" in f["clasificacion"]["motivo"]


def test_requiere_revision_humana_siempre():
    assert _ficha()["requiere_revision_humana"] is True
    assert _ficha()["estado_revision"] == "pendiente de revisión humana"


# ---------------------------------------------------------------------------
# Campos de prioridad — solo lo afirmado (docs/02 §9.1)
# ---------------------------------------------------------------------------

def test_sin_campos_todo_desconocido():
    f = _ficha()
    assert f["campos_entrada"] == triaje.campos_vacios()
    assert set(f["prioridad"]["campos_faltantes"]) == set(pr.VALORES)
    assert f["prioridad"]["determinada"] is False
    # Todo desconocido → rango completo Baja–Crítica
    assert f["prioridad"]["min"] == "Baja"
    assert f["prioridad"]["max"] == "Crítica"


def test_campos_parciales_completan_desconocido():
    f = _ficha(campos={"en_curso": "sí"})
    assert f["campos_entrada"]["en_curso"] == "sí"
    assert f["campos_entrada"]["activo_critico"] == "desconocido"
    assert "en_curso" not in f["prioridad"]["campos_faltantes"]


def test_campos_completos_determinan_prioridad():
    campos = dict(activo_critico="sí", servicio_afectado="sí",
                  datos_o_dinero_comprometidos="sí", alcance="organización",
                  en_curso="sí")
    f = _ficha(campos=campos)
    assert f["prioridad"]["determinada"] is True
    assert f["prioridad"]["min"] == "Crítica"
    assert f["prioridad"]["presentacion"] == "Prioridad: Crítica."


def test_no_muta_el_dict_de_campos():
    campos = {"en_curso": "sí"}
    _ficha(campos=campos)
    assert campos == {"en_curso": "sí"}


@pytest.mark.parametrize("campo,valor", [
    ("activo_critico", "quizás"),
    ("alcance", "mucho"),
    ("en_curso", "yes"),
    ("servicio_afectado", ""),
])
def test_valor_invalido_rechazado(campo, valor):
    with pytest.raises(ValueError, match="no admitido"):
        _ficha(campos={campo: valor})


def test_campo_extra_rechazado():
    with pytest.raises(ValueError, match="no reconocidos"):
        _ficha(campos={"categoria": "phishing"})


def test_campos_no_dict_rechazado():
    with pytest.raises(TypeError):
        _ficha(campos="en curso")


def test_valor_no_str_rechazado():
    with pytest.raises(TypeError):
        _ficha(campos={"en_curso": True})


# ---------------------------------------------------------------------------
# Validación del reporte
# ---------------------------------------------------------------------------

def test_texto_vacio_rechazado():
    with pytest.raises(ValueError, match="no tiene texto"):
        triaje.procesar_reporte("   ")


def test_texto_no_str_rechazado():
    with pytest.raises(TypeError):
        triaje.procesar_reporte(123)


# ---------------------------------------------------------------------------
# Cola de atención (§9.3.5)
# ---------------------------------------------------------------------------

def test_ordenar_fichas_prioridad_primero():
    baja = _ficha(campos=dict(activo_critico="no", servicio_afectado="no",
                              datos_o_dinero_comprometidos="no",
                              alcance="individual", en_curso="no"),
                  reporte_id="baja")
    critica = _ficha(
        campos=dict(activo_critico="sí", servicio_afectado="sí",
                    datos_o_dinero_comprometidos="sí",
                    alcance="organización", en_curso="sí"),
        reporte_id="critica")
    cola = triaje.ordenar_fichas([baja, critica])
    assert [x["id"] for x in cola] == ["critica", "baja"]


def test_ordenar_fichas_desempate_por_fecha():
    vieja = _ficha(reporte_id="vieja",
                   fecha="2026-11-01T00:00:00+00:00")
    nueva = _ficha(reporte_id="nueva",
                   fecha="2026-11-28T00:00:00+00:00")
    cola = triaje.ordenar_fichas([nueva, vieja])
    # Mismo rango de prioridad → la más antigua primero
    assert [x["id"] for x in cola] == ["vieja", "nueva"]


def test_ordenar_fichas_no_muta_lista():
    fichas = [_ficha(reporte_id="b", fecha="2026-11-02T00:00:00+00:00"),
              _ficha(reporte_id="a", fecha="2026-11-01T00:00:00+00:00")]
    triaje.ordenar_fichas(fichas)
    assert [x["id"] for x in fichas] == ["b", "a"]


def test_desempate_por_p_min():
    """Mismo P_max → gana el mayor P_min (§9.3.5)."""
    # todo desconocido: P_min=Baja, P_max=Crítica
    ambigua = _ficha(reporte_id="ambigua")
    # S=sí, C=sí, resto desconocido → P_min=Alta, P_max=Crítica
    acotada = _ficha(campos={"servicio_afectado": "sí", "en_curso": "sí"},
                     reporte_id="acotada")
    assert ambigua["prioridad"]["max"] == acotada["prioridad"]["max"]
    cola = triaje.ordenar_fichas([ambigua, acotada])
    assert [x["id"] for x in cola] == ["acotada", "ambigua"]


def test_orden_compara_instantes_no_cadenas():
    """Mismo instante con husos distintos: el orden no depende del texto."""
    a = _ficha(reporte_id="a", fecha="2026-11-28T15:00:00-03:00")  # =18:00Z
    b = _ficha(reporte_id="b", fecha="2026-11-28T17:00:00+00:00")  # 17:00Z
    cola = triaje.ordenar_fichas([a, b])
    # b (17:00 UTC) es anterior a a (18:00 UTC) aunque '17:00+00' > '15:00-03'
    assert [x["id"] for x in cola] == ["b", "a"]


# ---------------------------------------------------------------------------
# Fechas: validación, huso obligatorio y normalización UTC
# ---------------------------------------------------------------------------

def test_fecha_normalizada_a_utc():
    f = _ficha(fecha="2026-11-28T15:00:00-03:00")
    assert f["fecha_ingreso"] == "2026-11-28T18:00:00+00:00"


def test_fecha_datetime_con_tz_aceptada():
    from datetime import datetime, timezone, timedelta
    tz = timezone(timedelta(hours=-3))
    f = _ficha(fecha=datetime(2026, 11, 28, 15, 0, tzinfo=tz))
    assert f["fecha_ingreso"] == "2026-11-28T18:00:00+00:00"


@pytest.mark.parametrize("fecha", [
    "2026-11-28T18:00:00",      # sin zona horaria
    "2026-11-28",               # fecha sin huso ni hora con tz
    "ayer",                      # texto inválido
    "2026-13-99T99:99:99+00:00",# fuera de rango
])
def test_fecha_invalida_o_sin_huso_rechazada(fecha):
    with pytest.raises(ValueError):
        _ficha(fecha=fecha)


def test_fecha_tipo_invalido_rechazado():
    with pytest.raises(TypeError):
        _ficha(fecha=20261128)


def test_fecha_naive_datetime_rechazada():
    from datetime import datetime
    with pytest.raises(ValueError, match="zona horaria"):
        _ficha(fecha=datetime(2026, 11, 28, 18, 0))


def test_ordenar_rechaza_fecha_ambigua():
    f = _ficha()
    f["fecha_ingreso"] = "2026-11-28T18:00:00"  # manipulada sin huso
    with pytest.raises(ValueError):
        triaje.ordenar_fichas([f])


# ---------------------------------------------------------------------------
# Campos descriptivos del reporte (anteproyecto p. 5)
# ---------------------------------------------------------------------------

def test_campos_reporte_presentes_y_nulos_por_defecto():
    f = _ficha()
    for clave in ("canal", "sector", "sistema_afectado",
                  "usuarios_afectados"):
        assert clave in f
        assert f[clave] is None


def test_campos_reporte_capturados():
    f = _ficha(canal="correo", sector="salud",
               sistema_afectado="servidor de correo",
               usuarios_afectados="2-20 personas")
    assert f["canal"] == "correo"
    assert f["sector"] == "salud"
    assert f["sistema_afectado"] == "servidor de correo"
    assert f["usuarios_afectados"] == "2-20 personas"


def test_campos_reporte_no_alimentan_priorizacion():
    """Los descriptivos no alteran campos_entrada ni la prioridad."""
    f = _ficha(canal="correo", sector="financiero",
               usuarios_afectados="organización")
    assert set(f["prioridad"]["campos_faltantes"]) == set(pr.VALORES)
    assert f["campos_entrada"]["alcance"] == "desconocido"


@pytest.mark.parametrize("campo", ["canal", "sector", "sistema_afectado",
                                   "usuarios_afectados"])
def test_campo_reporte_no_str_rechazado(campo):
    with pytest.raises(TypeError):
        _ficha(**{campo: 123})


def test_impacto_campo_descriptivo():
    """`impacto` se captura y muestra; no alimenta la priorización."""
    f = triaje.procesar_reporte("Texto.", impacto="pérdida de datos")
    assert f["impacto"] == "pérdida de datos"
    assert f["campos_entrada"]["alcance"] == "desconocido"
    f2 = triaje.procesar_reporte("Texto.")
    assert f2["impacto"] is None
