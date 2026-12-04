"""Pruebas del índice de lotes: ids globales y dedup de firmas entre lotes.

Cubre el punto 1 del escalamiento (300 → 1.500 escenarios): numeración
global continua de ``escenario_id``, exclusión de firmas ya emitidas y
detección de colisiones al registrar lotes. La fusión por similitud ≥ ``u``
(E2) sigue pendiente — aquí solo se registra lo emitido.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

from generador_sinteticos import (
    Escenario, Firma, cargar_indice_lotes, construir_escenarios,
    escenarios_desde_plan, guardar_indice_lotes, indice_lotes_vacio,
    planificar_lote, recuperar_transaccion_pendiente, registrar_lote,
    registrar_registros, reemplazar_firmas_lote, reemplazar_plan_lote,
    validar_indice_lotes)


def _firma(**kw):
    base = dict(
        categoria="R4", estado_hecho="intento",
        vector=("correo electrónico",),
        causa=("engaño o suplantación",), efectos=("desconocido",),
        roles=(("tercero", "engano"),), accion_solicitada=("revelar datos",))
    base.update(kw)
    return Firma(**base)


import random


def _lote(idx, lote_id, n=10, semilla=11, registros=0):
    """Planifica y registra un lote; ``registros`` confirma ids SIN."""
    plan = planificar_lote(semilla=semilla, n_escenarios=n,
                           lote_id=lote_id, indice=idx)
    registrar_lote(idx, plan, lote_id)
    if registros:
        registrar_registros(idx, lote_id, registros)
    return plan


def _firma_alt(**kw):
    """Firma R4 válida distinta de la base de ``_firma``."""
    return _firma(estado_hecho="consumado",
                  roles=(("tercero", "engano"), ("victima", "engano")),
                  **kw)


def test_numeracion_global_continua():
    idx = indice_lotes_vacio()
    l1 = _lote(idx, "L1", n=10)
    l2 = _lote(idx, "L2", n=10)
    assert [e.escenario_id for e in l1] == [f"ESC-{i:06d}" for i in range(1, 11)]
    assert [e.escenario_id for e in l2] == [f"ESC-{i:06d}" for i in range(11, 21)]
    assert idx["contadores"]["ultimo_escenario"] == 20
    assert all(e.lote_id == "L1" for e in l1)
    assert all(e.lote_id == "L2" for e in l2)


def test_dedup_firmas_entre_lotes_misma_semilla():
    """Misma semilla en ambos lotes: los sorteos iniciales repiten firmas
    ya emitidas y deben excluirse — el lote 2 no repite ninguna."""
    idx = indice_lotes_vacio()
    l1 = _lote(idx, "L1", n=15, semilla=7)
    l2 = _lote(idx, "L2", n=15, semilla=7)
    c1 = {e.firma.clave() for e in l1}
    c2 = {e.firma.clave() for e in l2}
    # firmas_objetivo redondea por clase (n=15 → 16) — lo que importa es
    # que L2 completa su reparto sin repetir ninguna firma de L1
    assert len(l2) == len(l1)
    assert c1.isdisjoint(c2)
    assert len(idx["firmas"]) == len(l1) + len(l2)


def test_planificador_sin_indice_retrocompatible():
    """Sin índice el comportamiento es el de siempre: ESC-000001+."""
    plan = planificar_lote(semilla=5, n_escenarios=10)
    assert plan[0].escenario_id == "ESC-000001"
    assert plan[0].lote_id == ""


def test_registrar_rechaza_lote_repetido():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    plan = planificar_lote(semilla=9, n_escenarios=5, lote_id="L1",
                           indice=idx)
    with pytest.raises(ValueError, match="ya registrado"):
        registrar_lote(idx, plan, "L1")


def test_registrar_rechaza_lote_vacio():
    with pytest.raises(ValueError, match="obligatorio"):
        registrar_lote(indice_lotes_vacio(), [], "")


def test_registrar_detecta_firma_duplicada():
    idx = indice_lotes_vacio()
    l1 = _lote(idx, "L1", n=5)
    # Forzar colisión: escenario nuevo con la firma del primero
    # el escenario respeta la numeración esperada para aislar el error
    # de firma (el chequeo de hueco corre antes en el mismo bucle)
    siguiente = f"ESC-{len(l1) + 1:06d}"
    falso = Escenario(escenario_id=siguiente,
                      grupo_particion=siguiente,
                      firma=l1[0].firma, n_variantes=1,
                      atributos={}, lote_id="L2")
    with pytest.raises(ValueError, match="firma ya emitida"):
        registrar_lote(idx, [falso], "L2")


def test_registrar_detecta_hueco_en_numeracion():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    falso = Escenario(escenario_id="ESC-000008",  # salta el 6 y 7
                      grupo_particion="ESC-000008",
                      firma=_firma(), n_variantes=1,
                      atributos={}, lote_id="L2")
    with pytest.raises(ValueError, match="hueco"):
        registrar_lote(idx, [falso], "L2")


def test_persistencia_indice_roundtrip(tmp_path):
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=8, registros=16)   # previsto real: 16
    ruta = tmp_path / "firmas_emitidas.json"
    guardar_indice_lotes(idx, ruta)
    cargado = cargar_indice_lotes(ruta)
    assert cargado == idx
    assert validar_indice_lotes(cargado) == []
    # el índice cargado sigue deduplicando y numerando en forma continua
    l2 = _lote(cargado, "L2", n=8)
    assert int(l2[0].escenario_id.split("-")[1]) == \
        cargado["lotes"]["L1"]["escenario_fin"] + 1
    # registros confirmados: el rango se asignó al confirmar, no al planificar
    registrar_registros(cargado, "L2", 5)
    assert cargado["lotes"]["L2"]["registro_inicio"] == 17
    assert cargado["lotes"]["L2"]["registro_fin"] == 21
    assert cargado["contadores"]["ultimo_registro"] == 21


def test_cargar_indice_inexistente_devuelve_vacio(tmp_path):
    idx = cargar_indice_lotes(tmp_path / "no_existe.json")
    assert idx == indice_lotes_vacio()


def test_cargar_rechaza_version_desconocida(tmp_path):
    ruta = tmp_path / "idx.json"
    ruta.write_text('{"version": 99, "firmas": {}, "lotes": {},'
                    '"contadores": {}}', encoding="utf-8")
    with pytest.raises(ValueError, match="versión"):
        cargar_indice_lotes(ruta)


def test_validar_indice_detecta_inconsistencias():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    idx["lotes"]["L1"]["n_escenarios"] = 99
    idx["firmas"]["clave-huerfana"] = {"lote": "L9", "escenario": "ESC-1"}
    errores = validar_indice_lotes(idx)
    assert any("n_escenarios" in e for e in errores)
    assert any("inexistente" in e for e in errores)


# --- Correcciones de la segunda revisión: atomicidad y robustez -------

import copy
import os


def test_fallo_sin_mutacion_parcial_y_reintento():
    """El 2º escenario repite firma → el índice queda IDÉNTICO y el
    reintento con el lote corregido funciona."""
    idx = indice_lotes_vacio()
    l1 = _lote(idx, "L1", n=5)
    antes = copy.deepcopy(idx)
    n0 = len(l1)
    falso = [
        Escenario(f"ESC-{n0+1:06d}", f"ESC-{n0+1:06d}", _firma_alt(),
                  1, {}, "L2"),
        Escenario(f"ESC-{n0+2:06d}", f"ESC-{n0+2:06d}", l1[0].firma,
                  1, {}, "L2")]
    with pytest.raises(ValueError, match="firma ya emitida"):
        registrar_lote(idx, falso, "L2")
    assert idx == antes  # nada quedó registrado del lote fallido
    # reintento con el escenario corregido funciona
    falso[1].firma = _firma(vector=("SMS",))
    registrar_lote(idx, falso, "L2")
    assert idx["lotes"]["L2"]["n_escenarios"] == 2
    assert validar_indice_lotes(idx) == []


def test_firma_duplicada_dentro_del_lote():
    idx = indice_lotes_vacio()
    esc = [Escenario("ESC-000001", "ESC-000001", _firma(), 1, {}, "L1"),
           Escenario("ESC-000002", "ESC-000002", _firma(), 1, {}, "L1")]
    with pytest.raises(ValueError, match="duplicada dentro del lote"):
        registrar_lote(idx, esc, "L1")
    assert idx["firmas"] == {} and idx["lotes"] == {}


def test_escenario_id_malformado():
    idx = indice_lotes_vacio()
    malo = Escenario("ESCMALO", "ESCMALO", _firma(), 1, {}, "L1")
    with pytest.raises(ValueError, match="malformado"):
        registrar_lote(idx, [malo], "L1")


def test_n_registros_previstos_negativo():
    idx = indice_lotes_vacio()
    esc = construir_escenarios(random.Random(0), [_firma()])
    with pytest.raises(ValueError, match="n_registros_previstos"):
        registrar_lote(idx, esc, "L1", n_registros_previstos=-3)


def test_registrar_registros_valida_entrada():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    with pytest.raises(ValueError, match="no registrado"):
        registrar_registros(idx, "L9", 3)
    for malo in (0, -2, "x"):
        with pytest.raises(ValueError, match="inválido"):
            registrar_registros(idx, "L1", malo)


def test_previsto_no_reserva_ids_sin():
    """El plan declara previstos (Σ variantes) pero el rango SIN queda
    vacío hasta confirmar — previsto ≠ registrado."""
    idx = indice_lotes_vacio()
    l1 = _lote(idx, "L1", n=5)
    info = idx["lotes"]["L1"]
    assert info["n_registros_previstos"] == sum(e.n_variantes for e in l1)
    assert info["n_registros"] == 0
    assert info["registro_inicio"] is None
    assert idx["contadores"]["ultimo_registro"] == 0
    registrar_registros(idx, "L1", 3)
    assert idx["lotes"]["L1"]["registro_inicio"] == 1
    registrar_registros(idx, "L1", 2)   # segunda tanda extiende el rango
    assert idx["lotes"]["L1"]["registro_fin"] == 5
    assert idx["contadores"]["ultimo_registro"] == 5


def test_guardar_atomico_falla_sin_perder_indice(tmp_path, monkeypatch):
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    ruta = tmp_path / "idx.json"
    guardar_indice_lotes(idx, ruta)
    original = ruta.read_bytes()
    idx["lotes"]["L1"]["n_escenarios"] = 99  # índice nuevo a persistir

    import generador_sinteticos as g
    monkeypatch.setattr(g.os, "replace",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("io")))
    with pytest.raises(OSError):
        guardar_indice_lotes(idx, ruta)
    assert ruta.read_bytes() == original      # índice anterior intacto
    assert not list(tmp_path.glob("*.tmp"))   # temporal limpiado


def test_guardar_rechaza_indice_no_serializable(tmp_path):
    ruta = tmp_path / "idx.json"
    with pytest.raises(TypeError):
        guardar_indice_lotes({"x": {1, 2}}, ruta)   # set no es JSON-able
    assert not ruta.exists()


def test_cargar_rechaza_estructuras_incompletas(tmp_path):
    casos = [
        '[]',                                             # raíz no objeto
        '{"version": 1}',                                 # claves ausentes
        '{"version": 1, "firmas": [], "lotes": {},'
        ' "contadores": {}}',                             # firmas no dict
        '{"version": 1, "firmas": {}, "lotes": {},'
        ' "contadores": {"ultimo_escenario": -1}}',       # contador negativo
        '{"version": 1, "firmas": {}, "lotes": {},'
        ' "contadores": {"ultimo_escenario": 0}}',        # contador ausente
        '{"version": 1, "firmas": {}, "lotes": {"L1": "x"},'
        ' "contadores": {"ultimo_escenario": 0,'
        ' "ultimo_registro": 0}}',                        # lote inválido
        '{"version": 1, "firmas": {"c": "s"}, "lotes": {},'
        ' "contadores": {"ultimo_escenario": 0,'
        ' "ultimo_registro": 0}}',                        # firma inválida
    ]
    for i, contenido in enumerate(casos):
        ruta = tmp_path / f"idx_{i}.json"
        ruta.write_text(contenido, encoding="utf-8")
        with pytest.raises(ValueError, match="índice|versión"):
            cargar_indice_lotes(ruta)


def test_validar_detecta_rangos_registro_inconsistentes():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    prev = idx["lotes"]["L1"]["n_registros_previstos"]
    registrar_registros(idx, "L1", prev)         # completa el previsto
    idx["lotes"]["L1"]["n_registros"] = prev - 1  # ≠ rango
    assert any("n_registros" in e for e in
               validar_indice_lotes(idx))


def test_determinismo_con_indice():
    """Misma (semilla, índice) → mismo plan, con dedup incluida."""
    def _corrida():
        idx = indice_lotes_vacio()
        _lote(idx, "L1", n=10, semilla=3)
        return planificar_lote(semilla=4, n_escenarios=10,
                               lote_id="L2", indice=idx)
    a, b = _corrida(), _corrida()
    assert [e.escenario_id for e in a] == [e.escenario_id for e in b]
    assert [e.firma.clave() for e in a] == [e.firma.clave() for e in b]


def test_rangos_registro_continuos():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    prev1 = idx["lotes"]["L1"]["n_registros_previstos"]
    registrar_registros(idx, "L1", prev1)      # completa lo previsto
    l2 = planificar_lote(semilla=11, n_escenarios=5, lote_id="L2",
                         indice=idx)
    registrar_lote(idx, l2, "L2")
    prev2 = idx["lotes"]["L2"]["n_registros_previstos"]
    registrar_registros(idx, "L2", prev2)
    assert idx["lotes"]["L2"]["registro_inicio"] == prev1 + 1
    assert idx["lotes"]["L2"]["registro_fin"] == prev1 + prev2
    assert validar_indice_lotes(idx) == []


# --- Cota confirmados ≤ previstos (hallazgo de integración) -----------

def test_confirmar_exactamente_lo_previsto():
    idx = indice_lotes_vacio()
    l1 = _lote(idx, "L1", n=5)                      # previsto = 8
    prev = idx["lotes"]["L1"]["n_registros_previstos"]
    registrar_registros(idx, "L1", prev)            # borde exacto: acepta
    info = idx["lotes"]["L1"]
    assert info["n_registros"] == prev
    assert info["registro_fin"] - info["registro_inicio"] + 1 == prev
    assert validar_indice_lotes(idx) == []


def test_tandas_parciales_que_completan_lo_previsto():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    prev = idx["lotes"]["L1"]["n_registros_previstos"]
    for n in (prev - 3, 3):                          # 5 + 3 = 8 = previsto
        registrar_registros(idx, "L1", n)
    assert idx["lotes"]["L1"]["n_registros"] == prev
    assert validar_indice_lotes(idx) == []


def test_exceder_previsto_en_una_tanda_rechaza_sin_mutar():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    antes = copy.deepcopy(idx)
    prev = idx["lotes"]["L1"]["n_registros_previstos"]
    with pytest.raises(ValueError, match="excede lo previsto"):
        registrar_registros(idx, "L1", prev + 1)
    assert idx == antes                              # índice intacto


def test_exceder_previsto_en_varias_tandas_rechaza_sin_mutar():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=5)
    prev = idx["lotes"]["L1"]["n_registros_previstos"]
    primera, excedente = prev - 2, 2
    registrar_registros(idx, "L1", primera)
    antes = copy.deepcopy(idx)
    with pytest.raises(ValueError, match="excede lo previsto"):
        registrar_registros(idx, "L1", excedente + 1)  # > previsto
    assert idx == antes
    registrar_registros(idx, "L1", excedente)          # exacto: acepta
    assert idx["lotes"]["L1"]["n_registros"] == prev


# ---------------------------------------------------------------------------
# Reemplazo transaccional de un lote registrado
# ---------------------------------------------------------------------------

def _esc_a_dict(e):
    f = e.firma
    return {
        "escenario_id": e.escenario_id,
        "grupo_particion": e.grupo_particion,
        "n_variantes": e.n_variantes,
        "firma": {
            "categoria": f.categoria, "estado_hecho": f.estado_hecho,
            "vector": list(f.vector), "causa": list(f.causa),
            "efectos": list(f.efectos),
            "roles": [list(r) for r in f.roles],
            "accion_solicitada": list(f.accion_solicitada)},
        "atributos": dict(e.atributos), "lote_id": e.lote_id}


def _plan_dict(plan, lote_id):
    return {"lote_id": lote_id,
            "escenarios": [_esc_a_dict(e) for e in plan]}


def _setup_archivos(tmp_path, semilla_viejo=11, semilla_nuevo=99, n=10):
    """Registra L1 con un plan viejo y prepara un plan nuevo compatible."""
    idx = indice_lotes_vacio()
    viejo = planificar_lote(semilla=semilla_viejo, n_escenarios=n,
                            lote_id="L1", indice=idx)
    registrar_lote(idx, viejo, "L1")
    nuevo = planificar_lote(semilla=semilla_nuevo, n_escenarios=n,
                            lote_id="L1")
    ruta_i = tmp_path / "indice_lotes.json"
    ruta_p = tmp_path / "plan_l1.json"
    ruta_n = tmp_path / "plan_l1_candidato.json"
    guardar_indice_lotes(idx, ruta_i)
    ruta_p.write_text(__import__("json").dumps(_plan_dict(viejo, "L1")),
                      encoding="utf-8")
    ruta_n.write_text(__import__("json").dumps(_plan_dict(nuevo, "L1")),
                      encoding="utf-8")
    return idx, viejo, nuevo, ruta_i, ruta_p, ruta_n


def test_reemplazo_exitoso_conserva_ids_y_contadores():
    idx = indice_lotes_vacio()
    viejo = _lote(idx, "L1", n=10)
    nuevo = planificar_lote(semilla=99, n_escenarios=10, lote_id="L1")
    contadores = copy.deepcopy(idx["contadores"])
    firmas_viejas = {e.firma.clave() for e in viejo}
    reemplazar_firmas_lote(idx, "L1", nuevo)
    assert idx["contadores"] == contadores
    info = idx["lotes"]["L1"]
    assert (info["escenario_inicio"], info["escenario_fin"]) == (1, 10)
    assert info["n_escenarios"] == 10 and info["n_registros"] == 0
    assert info["n_registros_previstos"] == sum(
        e.n_variantes for e in nuevo)
    assert not firmas_viejas & set(idx["firmas"])
    for e in nuevo:
        ref = idx["firmas"][e.firma.clave()]
        assert ref["lote"] == "L1" and ref["escenario"] == e.escenario_id
    assert validar_indice_lotes(idx) == []


def test_reemplazo_preserva_otros_lotes():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=10)
    l2 = _lote(idx, "L2", n=10, semilla=22)
    antes = copy.deepcopy(idx)
    nuevo = planificar_lote(semilla=99, n_escenarios=10, lote_id="L1")
    reemplazar_firmas_lote(idx, "L1", nuevo)
    assert idx["lotes"]["L2"] == antes["lotes"]["L2"]
    for e in l2:
        assert idx["firmas"][e.firma.clave()] == {
            "lote": "L2", "escenario": e.escenario_id}
    assert idx["contadores"]["ultimo_escenario"] == 20


def test_reemplazo_rechaza_colision_con_otro_lote():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=10)
    l2 = _lote(idx, "L2", n=10, semilla=22)
    nuevo = planificar_lote(semilla=99, n_escenarios=10, lote_id="L1")
    nuevo[3].firma = l2[5].firma          # colisión con L2
    antes = copy.deepcopy(idx)
    with pytest.raises(ValueError, match="ya emitida por el lote"):
        reemplazar_firmas_lote(idx, "L1", nuevo)
    assert idx == antes                    # índice intacto


def test_reemplazo_rechaza_firma_duplicada_en_candidato():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=10)
    nuevo = planificar_lote(semilla=99, n_escenarios=10, lote_id="L1")
    nuevo[7].firma = nuevo[2].firma        # duplicada dentro del candidato
    antes = copy.deepcopy(idx)
    with pytest.raises(ValueError, match="duplicada dentro del candidato"):
        reemplazar_firmas_lote(idx, "L1", nuevo)
    assert idx == antes


def test_reemplazo_rechaza_pertenencia_incorrecta():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=10)
    # una firma del rango queda apuntando a otro lote → índice inconsistente
    for k, r in idx["firmas"].items():
        if r["escenario"] == "ESC-000003":
            r["lote"] = "LX"
            break
    nuevo = planificar_lote(semilla=99, n_escenarios=10, lote_id="L1")
    antes = copy.deepcopy(idx)
    with pytest.raises(ValueError, match="no cubren el rango"):
        reemplazar_firmas_lote(idx, "L1", nuevo)
    assert idx == antes


def test_reemplazo_rechaza_ids_renombrados_y_conteo_distinto():
    idx = indice_lotes_vacio()
    _lote(idx, "L1", n=10)
    renombrado = planificar_lote(semilla=99, n_escenarios=10,
                                 lote_id="L1", indice=idx)  # ids 11..20
    antes = copy.deepcopy(idx)
    with pytest.raises(ValueError, match="se esperaba"):
        reemplazar_firmas_lote(idx, "L1", renombrado)
    corto = planificar_lote(semilla=99, n_escenarios=8, lote_id="L1")
    with pytest.raises(ValueError, match="candidato trae"):
        reemplazar_firmas_lote(idx, "L1", corto)
    assert idx == antes


def test_reemplazo_rechaza_lote_con_registros_confirmados():
    idx = indice_lotes_vacio()
    viejo = _lote(idx, "L1", n=10)
    registrar_registros(idx, "L1", 3)
    nuevo = planificar_lote(semilla=99, n_escenarios=10, lote_id="L1")
    antes = copy.deepcopy(idx)
    with pytest.raises(ValueError, match="registros confirmados"):
        reemplazar_firmas_lote(idx, "L1", nuevo)
    assert idx == antes
    _ = viejo


def test_reemplazo_plan_lote_exitoso(tmp_path):
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    res = reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)
    assert res["firmas_reemplazadas"] == 10
    idx2 = cargar_indice_lotes(ruta_i)
    assert validar_indice_lotes(idx2) == []
    assert idx2["contadores"]["ultimo_escenario"] == 10
    for e in nuevo:
        assert idx2["firmas"][e.firma.clave()]["lote"] == "L1"
    import json as _json
    plan_final = _json.loads(ruta_p.read_text(encoding="utf-8"))
    assert [e["escenario_id"] for e in plan_final["escenarios"]] == [
        e.escenario_id for e in nuevo]
    assert (ruta_p.with_name(ruta_p.name + ".bak")).exists()
    assert (ruta_i.with_name(ruta_i.name + ".bak")).exists()
    ruta_j = Path(str(ruta_i) + ".journal")
    journal = __import__("json").loads(ruta_j.read_text("utf-8"))
    assert journal["estado"] == "completo"
    assert journal["archivos"]["indice"]["hash_original"] != \
        journal["archivos"]["indice"]["hash_esperado"]
    assert not Path(str(ruta_i) + ".lock").exists()
    assert ruta_n.exists()                 # el candidato no se borra
    _ = viejo, idx


def test_reemplazo_plan_lote_plan_viejo_no_coincide(tmp_path):
    """El plan vigente no corresponde al índice → nada se modifica."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    import json as _json
    datos = _json.loads(ruta_p.read_text(encoding="utf-8"))
    datos["escenarios"][0]["firma"]["vector"] = ["radio"]  # altera firma
    ruta_p.write_text(_json.dumps(datos), encoding="utf-8")
    prev_i = ruta_i.read_bytes()
    prev_p = ruta_p.read_bytes()
    with pytest.raises(ValueError, match="no coincide con el índice"):
        reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)
    assert ruta_i.read_bytes() == prev_i
    assert ruta_p.read_bytes() == prev_p
    _ = idx, viejo, nuevo




def test_reemplazo_plan_lote_candidato_invalido_no_modifica(tmp_path):
    """Un candidato con firmas que violan las reglas se rechaza."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    import json as _json
    datos = _json.loads(ruta_n.read_text(encoding="utf-8"))
    # violacion segura: intento con efectos concretos
    datos["escenarios"][0]["firma"]["estado_hecho"] = "intento"
    datos["escenarios"][0]["firma"]["efectos"] = ["servicio inaccesible"]
    datos["escenarios"][0]["firma"]["categoria"] = "R4"
    ruta_n.write_text(_json.dumps(datos), encoding="utf-8")
    prev_i, prev_p = ruta_i.read_bytes(), ruta_p.read_bytes()
    with pytest.raises(ValueError):
        reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)
    assert ruta_i.read_bytes() == prev_i
    assert ruta_p.read_bytes() == prev_p
    _ = idx, viejo, nuevo


def test_reemplazo_plan_lote_fallo_intermedio_restaura(tmp_path, monkeypatch):
    """Fallo al escribir el plan -> indice y plan restaurados desde .bak."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    prev_i = ruta_i.read_bytes()
    prev_p = ruta_p.read_bytes()
    import generador_sinteticos as gs
    real = gs._escribir_atomico

    def _selectivo(datos, ruta):
        if Path(ruta) == ruta_p:
            raise OSError("disco lleno (simulado)")
        return real(datos, ruta)

    monkeypatch.setattr(gs, "_escribir_atomico", _selectivo)
    with pytest.raises(OSError, match="disco lleno"):
        reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)
    assert ruta_i.read_bytes() == prev_i   # indice restaurado
    assert ruta_p.read_bytes() == prev_p   # plan restaurado
    import json as _json
    ruta_j = Path(str(ruta_i) + ".journal")
    assert _json.loads(ruta_j.read_text("utf-8"))["estado"] == "abortado"
    assert not Path(str(ruta_i) + ".lock").exists()
    _ = idx, viejo, nuevo


def test_escenarios_desde_plan_reconstruye_valido():
    plan = planificar_lote(semilla=42, n_escenarios=15, lote_id="LX")
    d = _plan_dict(plan, "LX")
    recon = escenarios_desde_plan(d)
    assert [e.escenario_id for e in recon] == [
        e.escenario_id for e in plan]
    assert [e.firma.clave() for e in recon] == [
        e.firma.clave() for e in plan]


# ---------------------------------------------------------------------------
# Recuperacion ante interrupcion abrupta (journal + lock)
# ---------------------------------------------------------------------------

def _estado_interrumpido(ruta_i, ruta_p, estado="indice_escrito",
                         corruptos=("plan",), baks=("indice", "plan")):
    """Deja archivos como si el proceso hubiera muerto en ``estado``.

    Crea ``.bak`` (contenido original) solo de los pedidos, ``.journal``
    con los hashes originales, corrompe los archivos pedidos y deja el
    ``.lock``."""
    import hashlib as _hl
    import json as _json
    import shutil as _sh
    bak_i = Path(str(ruta_i) + ".bak")
    bak_p = Path(str(ruta_p) + ".bak")
    if "indice" in baks:
        _sh.copy2(ruta_i, bak_i)
    if "plan" in baks:
        _sh.copy2(ruta_p, bak_p)
    journal = {
        "estado": estado, "lote_id": "L1",
        "archivos": {
            "indice": {"ruta": str(ruta_i), "backup": str(bak_i),
                       "hash_original":
                           _hl.sha256(ruta_i.read_bytes()).hexdigest(),
                       "hash_esperado": "x" * 64},
            "plan": {"ruta": str(ruta_p), "backup": str(bak_p),
                     "hash_original":
                         _hl.sha256(ruta_p.read_bytes()).hexdigest(),
                     "hash_esperado": "x" * 64}}}
    Path(str(ruta_i) + ".journal").write_text(
        _json.dumps(journal), encoding="utf-8")
    prev = {}
    for c in corruptos:
        r = ruta_i if c == "indice" else ruta_p
        prev[c] = r.read_bytes()
        r.write_text("CORRUPTO", encoding="utf-8")
    Path(str(ruta_i) + ".lock").write_text("pid=0", encoding="utf-8")
    return journal, prev


def test_interrupcion_tras_indice_recupera_al_siguiente_arranque(tmp_path):
    """Corte tras escribir el indice: recuperacion restaura ambos."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    orig_i, orig_p = ruta_i.read_bytes(), ruta_p.read_bytes()
    _estado_interrumpido(ruta_i, ruta_p, estado="indice_escrito")
    res = recuperar_transaccion_pendiente(ruta_i, ruta_p)
    assert res == {"accion": "restaurado",
                   "estado_previo": "indice_escrito"}
    assert ruta_i.read_bytes() == orig_i
    assert ruta_p.read_bytes() == orig_p
    import json as _json
    j = _json.loads(
        Path(str(ruta_i) + ".journal").read_text("utf-8"))
    assert j["estado"] == "abortado"
    assert not Path(str(ruta_i) + ".lock").exists()
    _ = idx, viejo, nuevo


def test_interrupcion_en_curso_restaura_ambos(tmp_path):
    """Corte antes de la primera escritura (journal en_curso)."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    orig_i = ruta_i.read_bytes()
    _estado_interrumpido(ruta_i, ruta_p, estado="en_curso",
                         corruptos=("indice",))
    res = recuperar_transaccion_pendiente(ruta_i, ruta_p)
    assert res["estado_previo"] == "en_curso"
    assert ruta_i.read_bytes() == orig_i
    _ = idx, viejo, nuevo


def test_tras_recuperacion_el_reemplazo_prosigue(tmp_path):
    """Tras restaurar la transaccion pendiente, el reemplazo corre."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    _estado_interrumpido(ruta_i, ruta_p, estado="plan_escrito",
                         corruptos=("plan",))
    res = reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)   # recupera + corre
    assert res["firmas_reemplazadas"] == 10
    idx2 = cargar_indice_lotes(ruta_i)
    assert validar_indice_lotes(idx2) == []
    for e in nuevo:
        assert idx2["firmas"][e.firma.clave()]["lote"] == "L1"
    import json as _json
    j = _json.loads(
        Path(str(ruta_i) + ".journal").read_text("utf-8"))
    assert j["estado"] == "completo"
    _ = idx, viejo


def test_recuperacion_fallida_backup_ausente(tmp_path):
    """Sin .bak no hay restauracion: error claro y estado preservado."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    _estado_interrumpido(ruta_i, ruta_p)
    Path(str(ruta_p) + ".bak").unlink()
    corrupto_i, corrupto_p = ruta_i.read_bytes(), ruta_p.read_bytes()
    with pytest.raises(RuntimeError, match="falta el backup"):
        recuperar_transaccion_pendiente(ruta_i, ruta_p)
    # el indice ya se restauro (primero) o quedo igual; el plan intacto
    assert ruta_p.read_bytes() == corrupto_p
    import json as _json
    j = _json.loads(
        Path(str(ruta_i) + ".journal").read_text("utf-8"))
    assert j["estado"] == "indice_escrito"   # journal no se marca abortado
    assert Path(str(ruta_i) + ".lock").exists()   # lock conservado
    # un reemplazo nuevo tampoco puede correr
    with pytest.raises((RuntimeError, ValueError)):
        reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)
    _ = idx, viejo, nuevo, corrupto_i


def test_lock_bloquea_ejecucion_simultanea(tmp_path):
    """Un .lock sin journal rechaza un segundo reemplazo."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    Path(str(ruta_i) + ".lock").write_text("pid=1", encoding="utf-8")
    prev_i, prev_p = ruta_i.read_bytes(), ruta_p.read_bytes()
    with pytest.raises(RuntimeError, match="lock"):
        reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)
    assert ruta_i.read_bytes() == prev_i
    assert ruta_p.read_bytes() == prev_p
    _ = idx, viejo, nuevo


def test_journal_completo_limpia_lock_residual(tmp_path):
    """Corte entre journal completo y liberar lock: se limpia solo."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)
    # simula corte post-journal: lock residual
    Path(str(ruta_i) + ".lock").write_text("pid=0", encoding="utf-8")
    res = recuperar_transaccion_pendiente(ruta_i, ruta_p)
    assert res == {"accion": "limpieza_lock", "estado_previo": "completo"}
    assert not Path(str(ruta_i) + ".lock").exists()
    _ = idx, viejo, nuevo


def test_recuperacion_sin_journal_no_hace_nada(tmp_path):
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    assert recuperar_transaccion_pendiente(ruta_i, ruta_p) is None
    _ = idx, viejo, nuevo


def test_journal_registra_hashes_y_etapas(tmp_path):
    """El journal conserva hashes originales/esperados y marca etapas."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    import json as _json
    res = reemplazar_plan_lote(ruta_i, ruta_p, ruta_n)
    j = _json.loads(Path(res["journal"]).read_text("utf-8"))
    for clave, ruta in (("indice", ruta_i), ("plan", ruta_p)):
        meta = j["archivos"][clave]
        assert meta["hash_esperado"] == __import__("hashlib").sha256(
            ruta.read_bytes()).hexdigest()          # coincide con lo escrito
        assert Path(meta["backup"]).exists()
        assert meta["hash_original"] != meta["hash_esperado"]
    _ = idx, viejo, nuevo


def test_corte_tras_journal_antes_de_backups_no_los_exige(tmp_path):
    """Journal en_curso sin .bak y archivos intactos: aborto limpio."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    orig_i, orig_p = ruta_i.read_bytes(), ruta_p.read_bytes()
    _estado_interrumpido(ruta_i, ruta_p, estado="en_curso",
                         corruptos=(), baks=())
    res = recuperar_transaccion_pendiente(ruta_i, ruta_p)
    assert res == {"accion": "sin_escrituras",
                   "estado_previo": "en_curso"}
    assert ruta_i.read_bytes() == orig_i
    assert ruta_p.read_bytes() == orig_p
    import json as _json
    j = _json.loads(
        Path(str(ruta_i) + ".journal").read_text("utf-8"))
    assert j["estado"] == "abortado"
    assert not Path(str(ruta_i) + ".lock").exists()
    _ = idx, viejo, nuevo


def test_corte_durante_segundo_backup_sin_escrituras(tmp_path):
    """Corte con solo .bak del indice y archivos intactos: aborto limpio."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    orig_i, orig_p = ruta_i.read_bytes(), ruta_p.read_bytes()
    _estado_interrumpido(ruta_i, ruta_p, estado="en_curso",
                         corruptos=(), baks=("indice",))
    # el .bak del plan quedo a medio escribir (parcial/corrupto)
    Path(str(ruta_p) + ".bak").write_text("PARCIAL", encoding="utf-8")
    res = recuperar_transaccion_pendiente(ruta_i, ruta_p)
    assert res == {"accion": "sin_escrituras",
                   "estado_previo": "en_curso"}
    assert ruta_i.read_bytes() == orig_i
    assert ruta_p.read_bytes() == orig_p
    assert not Path(str(ruta_i) + ".lock").exists()
    _ = idx, viejo, nuevo


def test_originales_intactos_sin_backups_aborto_limpio(tmp_path):
    """Estado intermedio con archivos intactos tampoco exige backups."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    _estado_interrumpido(ruta_i, ruta_p, estado="indice_escrito",
                         corruptos=(), baks=())
    res = recuperar_transaccion_pendiente(ruta_i, ruta_p)
    assert res["accion"] == "sin_escrituras"
    _ = idx, viejo, nuevo


def test_archivo_modificado_backup_corrupto_detiene_sin_tocar(tmp_path):
    """Backup que no verifica: RuntimeError, nada se sobrescribe."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    _estado_interrumpido(ruta_i, ruta_p, estado="indice_escrito")
    Path(str(ruta_i) + ".bak").write_text("CORRUPTO", encoding="utf-8")
    antes_i, antes_p = ruta_i.read_bytes(), ruta_p.read_bytes()
    with pytest.raises(RuntimeError, match="no verifica"):
        recuperar_transaccion_pendiente(ruta_i, ruta_p)
    assert ruta_i.read_bytes() == antes_i
    assert ruta_p.read_bytes() == antes_p
    import json as _json
    j = _json.loads(
        Path(str(ruta_i) + ".journal").read_text("utf-8"))
    assert j["estado"] == "indice_escrito"   # journal conservado
    assert Path(str(ruta_i) + ".lock").exists()  # lock conservado
    _ = idx, viejo, nuevo


def test_archivo_modificado_backup_ausente_no_restaura_nada(tmp_path):
    """Con un archivo divergente y .bak faltante no se toca nada."""
    idx, viejo, nuevo, ruta_i, ruta_p, ruta_n = _setup_archivos(tmp_path)
    _estado_interrumpido(ruta_i, ruta_p, estado="plan_escrito",
                         corruptos=("indice", "plan"), baks=("indice",))
    antes_i, antes_p = ruta_i.read_bytes(), ruta_p.read_bytes()
    with pytest.raises(RuntimeError, match="falta el backup"):
        recuperar_transaccion_pendiente(ruta_i, ruta_p)
    assert ruta_i.read_bytes() == antes_i   # ni el indice (cuyo bak si
    assert ruta_p.read_bytes() == antes_p   # existe) se sobrescribe
    _ = idx, viejo, nuevo
