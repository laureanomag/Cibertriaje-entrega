"""Pruebas de las validaciones del lote sintético (docs/04 §6)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from validaciones_lote import validar_lote


def _reg(i=1, esc=1, texto="Texto del reporte número uno.",
         grupo=None, **kw):
    base = dict(
        id=f"SIN-{i:06d}", texto=texto, fecha_hora="2026-11-28T10:00:00Z",
        canal_recepcion="correo", sector="salud",
        sistema_afectado="correo corporativo", impacto="sin impacto",
        usuarios_afectados="1 persona",
        escenario_id=f"ESC-{esc:06d}", grupo_particion=grupo or f"ESC-{esc:06d}",
        variante=1, categoria_intencionada="R4",
        estado_hecho_intencionado="intento",
        vector_intencionado=("correo electrónico",),
        roles=(("tercero", "engano"),), accion_solicitada=("revelar datos",),
        perfil_redactor="persona afectada", semilla=42,
        config_generacion="v1")
    base.update(kw)
    return base


def test_lote_valido_minimo():
    informe = validar_lote([
        _reg(1, 1, texto="Texto del reporte uno."),
        _reg(2, 2, texto="Texto del reporte dos.",
             estado_hecho_intencionado="consumado"),
    ])
    assert informe["valido"]
    assert informe["total"] == 2 and informe["escenarios"] == 2
    assert informe["errores"] == []


def test_campo_obligatorio_vacio():
    informe = validar_lote([_reg(1, 1, texto="")])
    assert not informe["valido"]
    assert any("texto" in e for e in informe["errores"])


def test_firma_duplicada_entre_escenarios():
    # Misma firma (mismos hechos) con escenario_id distinto → B4 violado.
    informe = validar_lote([
        _reg(1, 1, texto="Texto uno."),
        _reg(2, 2, texto="Texto dos distinto."),
    ])
    assert not informe["valido"]
    assert any("firma duplicada" in e for e in informe["errores"])


def test_firma_distinta_ok():
    informe = validar_lote([
        _reg(1, 1, texto="Texto uno."),
        _reg(2, 2, texto="Texto dos.", estado_hecho_intencionado="consumado"),
    ])
    assert informe["valido"]


def test_variante_no_cambia_hechos():
    regs = [_reg(1, 1, variante=1), _reg(2, 1, variante=2)]
    # mismo escenario → misma firma exigida: el segundo cambia un hecho
    regs[1]["estado_hecho_intencionado"] = "consumado"
    informe = validar_lote(regs)
    assert not informe["valido"]
    assert any("P-D" in e for e in informe["errores"])


def test_variantes_ok_mismo_escenario():
    regs = [_reg(1, 1, variante=1, texto="Texto uno."),
            _reg(2, 1, variante=2, texto="Texto dos distinto.")]
    informe = validar_lote(regs)
    assert informe["valido"]


def test_texto_duplicado_cross_escenario():
    informe = validar_lote([
        _reg(1, 1, texto="Mismo texto"),
        _reg(2, 2, texto="mismo   texto",  # dedup tras normalizar
             estado_hecho_intencionado="consumado"),
    ])
    assert not informe["valido"]
    assert any("duplicado exacto" in e for e in informe["errores"])


def test_entidad_real_sin_marcador():
    informe = validar_lote([
        _reg(1, 1, texto="Escriba a soporte@banco-real.com ya")])
    assert not informe["valido"]
    assert any(".invalid" in e for e in informe["errores"])


def test_entidad_invalid_ok():
    informe = validar_lote([
        _reg(1, 1, texto="Escriba a soporte@banco.invalid o visite "
                         "https://pagos.invalid/verificar")])
    assert informe["valido"]


def test_ids_no_opacos_y_duplicados():
    informe = validar_lote([
        _reg(1, 1, id="R4-001"),
        _reg(2, 2, id="R4-001", estado_hecho_intencionado="consumado"),
    ])
    assert not informe["valido"]
    assert any("no opaco" in e for e in informe["errores"])
    assert any("duplicado" in e for e in informe["errores"])


def test_grupo_particion_inconsistente():
    informe = validar_lote([
        _reg(1, 1, variante=1, texto="Texto A."),
        _reg(2, 1, variante=2, texto="Texto B.", grupo="OTRO-1"),
    ])
    assert not informe["valido"]
    assert any("grupo_particion" in e for e in informe["errores"])


def test_variante_validada():
    informe = validar_lote([_reg(1, 1, variante=5)])
    assert any("variante" in e for e in informe["errores"])


def test_antidelacion_advierte_no_bloquea():
    """Un valor de atributo exclusivo de una categoría → advertencia."""
    informe = validar_lote([_reg(1, 1, canal_recepcion="paloma mensajera")])
    assert informe["valido"]
    assert any("delación" in a for a in informe["advertencias"])


# -- clave de firma alineada a la tupla documental (docs/04 §1.1) --------

def test_firma_causa_distinta():
    """Diferencia solo en causa → firmas distintas (B4)."""
    informe = validar_lote([
        _reg(1, 1, texto="Texto uno.", causa=("engaño o suplantación",)),
        _reg(2, 2, texto="Texto dos.", causa=("desconocido",)),
    ])
    assert informe["valido"]
    assert not any("firma duplicada" in e for e in informe["errores"])


def test_firma_efectos_distintos():
    """Diferencia solo en efectos → firmas distintas (B4)."""
    informe = validar_lote([
        _reg(1, 1, texto="Texto uno.", efectos=("ninguno",)),
        _reg(2, 2, texto="Texto dos.", efectos=("desconocido",)),
    ])
    assert informe["valido"]
    assert not any("firma duplicada" in e for e in informe["errores"])


def test_firma_campos_restantes_distintos():
    """Diferencia en categoría, estado, vector o roles → firma distinta."""
    diffs = [
        dict(categoria_intencionada="R5"),
        dict(estado_hecho_intencionado="consumado"),
        dict(vector_intencionado=("SMS",)),
        dict(roles=(("proceso_interno", "ninguno"),)),
    ]
    for kw in diffs:
        informe = validar_lote([
            _reg(1, 1, texto="Texto uno."),
            _reg(2, 2, texto="Texto dos.", **kw),
        ])
        assert informe["valido"], kw
        assert not any("firma duplicada" in e for e in informe["errores"])


def test_firma_accion_distinta():
    """Diferencia solo en accion_solicitada → firmas distintas (B4)."""
    informe = validar_lote([
        _reg(1, 1, texto="Texto uno.", accion_solicitada=("revelar datos",)),
        _reg(2, 2, texto="Texto dos.", accion_solicitada=("accion inducida",)),
    ])
    assert informe["valido"]
    assert not any("firma duplicada" in e for e in informe["errores"])


def test_firma_accion_vacia_vs_especificada():
    """accion_solicitada vacía vs especificada → firmas distintas (B4)."""
    informe = validar_lote([
        _reg(1, 1, texto="Texto uno.", accion_solicitada=()),
        _reg(2, 2, texto="Texto dos.",
             accion_solicitada=("pagar o entregar bienes",)),
    ])
    assert informe["valido"]
    assert not any("firma duplicada" in e for e in informe["errores"])


def test_firma_completa_igual_duplicada():
    """Todos los campos de la tupla iguales → firma duplicada (B4)."""
    comunes = dict(causa=("engaño o suplantación",),
                   efectos=("datos expuestos", "servicio afectado"),
                   accion_solicitada=("revelar datos",))
    informe = validar_lote([
        _reg(1, 1, texto="Texto uno.", **comunes),
        _reg(2, 2, texto="Texto dos.", **comunes),
    ])
    assert not informe["valido"]
    assert any("firma duplicada" in e for e in informe["errores"])


def test_firma_vector_orden_normalizado():
    """El orden de los valores multivaluados no cambia la firma."""
    informe = validar_lote([
        _reg(1, 1, texto="Texto uno.",
             vector_intencionado=("correo electrónico", "SMS"),
             causa=("otra causa identificada", "engaño o suplantación"),
             efectos=("servicio afectado", "datos expuestos"),
             accion_solicitada=("revelar datos",)),
        _reg(2, 2, texto="Texto dos.",
             vector_intencionado=("SMS", "correo electrónico"),
             causa=("engaño o suplantación", "otra causa identificada"),
             efectos=("datos expuestos", "servicio afectado"),
             accion_solicitada=("revelar datos",)),
    ])
    assert not informe["valido"]
    assert any("firma duplicada" in e for e in informe["errores"])
