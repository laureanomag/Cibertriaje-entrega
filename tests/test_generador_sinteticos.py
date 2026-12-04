"""Pruebas de la representación canónica de ``Firma`` (unicidad B4).

Cubre la corrección de la colisión por concatenación en ``Firma.clave()``:
la clave anterior unía los campos con ``|``, igual que los multivalores
dentro de cada campo, así que un valor podía «desplazarse» de un campo a
otro sin cambiar la clave (colisión informada entre ``vector`` y ``causa``).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from generador_sinteticos import Firma


def _firma(**kw):
    base = dict(
        categoria="R4",
        estado_hecho="intento",
        vector=("correo electrónico",),
        causa=("engaño o suplantación",),
        efectos=("desconocido",),
        roles=(("tercero", "engano"),),
        accion_solicitada=("revelar datos",),
    )
    base.update(kw)
    return Firma(**base)


def test_sin_colision_entre_vector_y_causa():
    """La colisión informada: un valor desplazado de `vector` a `causa`
    producía la misma clave. Dos verificaciones:

    1. En R6 «desconocido» es válido tanto en vector como en causa, así
       que el desplazamiento es construible — y las claves difieren.
    2. En R4 el valor desplazado queda fuera del vocabulario de `causa`,
       así que la validación F1 impide construir la firma colisionante.
    """
    f1 = _firma(categoria="R6", vector=("desconocido", "SMS"),
                causa=("otra causa identificada",),
                roles=(("indeterminado", "indeterminado"),))
    f2 = _firma(categoria="R6", vector=("SMS",),
                causa=("desconocido",),
                roles=(("indeterminado", "indeterminado"),))
    assert f1.clave() != f2.clave()
    assert f1 != f2

    import pytest
    with pytest.raises(ValueError, match="causa no admitida"):
        _firma(vector=("SMS",),
               causa=("correo electrónico", "engaño o suplantación"))


def test_sin_colision_entre_campos_adyacentes():
    """Diferencias en límites de campo adyacentes producen claves distintas
    (la estructura separa los campos, no hay desplazamiento posible)."""
    rol_c = (("tercero", "engano"), ("victima", "engano"))
    f1 = _firma(estado_hecho="consumado", roles=rol_c,
                efectos=("pérdida económica", "datos expuestos"))
    f2 = _firma(estado_hecho="consumado", roles=rol_c,
                efectos=("pérdida económica",))
    assert f1.clave() != f2.clave()

    # «desconocido» compartido entre causa y efectos: campos separados
    f3 = _firma(categoria="R6", causa=("desconocido",),
                vector=("aplicación web",),
                roles=(("indeterminado", "indeterminado"),),
                efectos=("desconocido",))
    f4 = _firma(categoria="R6", causa=("otra causa identificada",),
                vector=("aplicación web",),
                roles=(("indeterminado", "indeterminado"),),
                efectos=("desconocido",))
    assert f3.clave() != f4.clave()


def test_igualdad_semantica_distinto_orden_multivalores():
    """Contrato: mismos valores en distinto orden = misma firma."""
    f1 = _firma(vector=("SMS", "correo electrónico"),
                estado_hecho="consumado",
                roles=(("tercero", "engano"), ("victima", "engano")))
    f2 = _firma(vector=("correo electrónico", "SMS"),
                estado_hecho="consumado",
                roles=(("victima", "engano"), ("tercero", "engano")))
    assert f1.clave() == f2.clave()
    assert f1 == f2
    assert hash(f1) == hash(f2)


def test_diferen_por_cada_campo():
    """Firmas que difieren solo en un campo tienen claves distintas."""
    base = _firma()
    assert base.clave() != _firma(
        categoria="R2", vector=("acceso remoto",),
        causa=("robo o filtración de credenciales",),
        roles=(("tercero", "directo"),),
        accion_solicitada=("accion inducida",)).clave()
    assert base.clave() != _firma(
        estado_hecho="consumado",
        roles=(("tercero", "engano"), ("victima", "engano"))).clave()
    assert base.clave() != _firma(vector=("SMS",)).clave()
    r1 = _firma(categoria="R1", causa=("engaño o suplantación",),
                accion_solicitada=("accion inducida",))
    assert r1.clave() != _firma(
        categoria="R1", causa=("otra causa identificada",),
        accion_solicitada=("accion inducida",)).clave()
    rol_c = (("tercero", "engano"), ("victima", "engano"))
    assert _firma(estado_hecho="consumado", roles=rol_c).clave() != _firma(
        estado_hecho="consumado", roles=rol_c,
        efectos=("pérdida económica",)).clave()
    assert base.clave() != _firma(
        estado_hecho="consumado", roles=rol_c).clave()


def test_determinismo_de_la_clave():
    """La clave es estable entre llamadas y entre instancias equivalentes."""
    f = _firma(vector=("sitio web", "SMS"))
    assert f.clave() == f.clave() == _firma(vector=("sitio web", "SMS")).clave()
    assert f.clave().startswith("{")  # estructurada, no concatenación


def test_consistencia_clave_igualdad_hash():
    """clave() == ⇒ == ⇒ hash() ==. Y firmas distintas no son ==."""
    iguales = [_firma(vector=("SMS", "correo electrónico")),
               _firma(vector=("correo electrónico", "SMS"))]
    distintos = [_firma(vector=("SMS",)),
                 _firma(vector=("correo electrónico",))]
    assert iguales[0].clave() == iguales[1].clave()
    assert iguales[0] == iguales[1]
    assert hash(iguales[0]) == hash(iguales[1])
    for d in distintos:
        assert d != iguales[0]
        assert d.clave() != iguales[0].clave()
    # el conjunto (hash+eq) respeta el contrato semántico
    assert len({*iguales, *distintos}) == 3


# ---------------------------------------------------------------------------
# F1/F2/F5/F6 — validación estricta, duplicados, Registro, Unicode
# ---------------------------------------------------------------------------

import unicodedata

import pytest

from generador_sinteticos import Registro


def test_f1_validacion_de_tipos():
    """Tipos incorrectos rechazados con TypeError."""
    with pytest.raises(TypeError):
        _firma(categoria=4)
    with pytest.raises(TypeError):
        _firma(vector="correo electrónico")  # str, no tuple
    with pytest.raises(TypeError):
        _firma(vector=("correo electrónico", 7))


def test_f1_validacion_de_vocabulario():
    """Valores fuera de las listas controladas rechazados."""
    with pytest.raises(ValueError, match="categoría"):
        _firma(categoria="R9")
    with pytest.raises(ValueError, match="estado_hecho"):
        _firma(estado_hecho="parcial")
    with pytest.raises(ValueError, match="vector no admitido"):
        _firma(vector=("paloma mensajera",))
    with pytest.raises(ValueError, match="causa no admitida"):
        _firma(causa=("suerte",))
    with pytest.raises(ValueError, match="efectos no admitidos"):
        _firma(efectos=("molestia",))


def test_f1_combinaciones_por_categoria():
    """vector y roles deben pertenecer al subconjunto de su categoría."""
    # 'correo electrónico' no está en el subconjunto de R2
    with pytest.raises(ValueError, match="vector no admitido para R2"):
        _firma(categoria="R2", vector=("correo electrónico",),
               roles=(("tercero", "directo"),))
    # rol de R2 no admitido en R4
    with pytest.raises(ValueError, match="no admitido para R4"):
        _firma(categoria="R4", roles=(("tercero", "directo"),))
    # válido: R2 con acceso remoto + tercero·directo
    _firma(categoria="R2", vector=("acceso remoto",),
           causa=("robo o filtración de credenciales",),
           roles=(("tercero", "directo"),),
           accion_solicitada=("accion inducida",))


def test_f5_duplicados_y_efectos_excluyentes():
    """Duplicados en multivalores y efectos excluyentes mezclados: rechazo."""
    with pytest.raises(ValueError, match="duplicados"):
        _firma(vector=("SMS", "SMS"))
    with pytest.raises(ValueError, match="duplicados"):
        _firma(roles=(("tercero", "engano"), ("tercero", "engano")))
    with pytest.raises(ValueError, match="excluyentes"):
        _firma(efectos=("ninguno", "pérdida económica"))
    with pytest.raises(ValueError, match="vacío"):
        _firma(vector=())


def test_f5_reglas_de_roles_indeterminados():
    """Regla G6: indeterminado solo con indeterminado y sin mezclas."""
    r6 = dict(categoria="R6", causa=("desconocido",),
              vector=("aplicación web",))
    with pytest.raises(ValueError, match="mecanismo indeterminado"):
        _firma(**r6, roles=(("indeterminado", "directo"),))
    with pytest.raises(ValueError, match="no se mezcla"):
        _firma(**r6,
               roles=(("indeterminado", "indeterminado"),
                      ("tercero", "directo")))
    # actor determinado con mecanismo indeterminado: solo en R6
    with pytest.raises(ValueError, match="solo es válido en R6"):
        _firma(categoria="R4", roles=(("tercero", "indeterminado"),))
    _firma(**r6, roles=(("indeterminado", "indeterminado"),))


def _registro(**kw):
    base = dict(
        id="SIN-000001", texto="x", fecha_hora="", canal_recepcion="correo",
        sector="salud", sistema_afectado="", impacto="",
        usuarios_afectados="1 persona", escenario_id="ESC-000001",
        grupo_particion="ESC-000001", variante=1,
        categoria_intencionada="R4", estado_hecho_intencionado="intento",
        vector_intencionado=("correo electrónico",),
        roles=(("tercero", "engano"),), perfil_redactor="persona afectada",
        semilla=0, config_generacion="cfg",
    )
    base.update(kw)
    return Registro(**base)


def test_f2_registro_vector_tupla():
    """vector_intencionado es tuple."""
    r = _registro(vector_intencionado=("correo electrónico", "SMS"))
    assert r.vector_intencionado == ("correo electrónico", "SMS")


def test_f6_normalizacion_unicode_explicita():
    """NFC y NFD denotan el mismo valor: la firma los normaliza a NFC
    (decisión documentada y explícita, no alteración silenciosa)."""
    nfc = _firma(causa=("engaño o suplantación",))
    nfd = _firma(causa=(unicodedata.normalize(
        "NFD", "engaño o suplantación"),))
    assert nfc == nfd
    assert nfc.clave() == nfd.clave()
    assert hash(nfc) == hash(nfd)


# ---------------------------------------------------------------------------
# FASE 2 — accion_solicitada (vocabulario docs/02 §5.4)
# ---------------------------------------------------------------------------

def test_accion_solicitada_igualdad_y_desigualdad():
    """La acción solicitada forma parte de la identidad de la firma."""
    base = _firma(accion_solicitada=("revelar datos",))
    # misma acción en otro orden → igualdad semántica por conjuntos
    a = _firma(accion_solicitada=("revelar datos", "accion inducida"))
    b = _firma(accion_solicitada=("accion inducida", "revelar datos"))
    assert a == b and a.clave() == b.clave() and hash(a) == hash(b)
    # cambia la acción → firma distinta (en clave, igualdad y hash);
    # «pagar o entregar bienes» no se usa: no admitida en R4 (R-CONS-2)
    for otra in (("accion inducida",), ()):
        f = _firma(accion_solicitada=otra)
        assert f != base
        assert f.clave() != base.clave()


def test_accion_solicitada_rechazos():
    """Tipo incorrecto, valor fuera de §5.4 y duplicados: rechazados.
    La tupla vacía es válida (sin pedido a la víctima)."""
    with pytest.raises(TypeError):
        _firma(accion_solicitada="revelar datos")  # str no es colección
    with pytest.raises(ValueError, match="accion_solicitada"):
        _firma(accion_solicitada=("instalar AnyDesk",))  # fuera de §5.4
    with pytest.raises(ValueError, match="duplicados"):
        _firma(accion_solicitada=("revelar datos", "revelar datos"))
    _firma(accion_solicitada=())  # válida: sin pedido


def test_roles_serialization_sin_separador_ambiguo():
    """Los roles se serializan como listas anidadas: un valor que contenga
    '+' u otro carácter no puede romper la frontera actor|mecanismo."""
    f = _firma(estado_hecho="consumado",
               roles=(("tercero", "engano"), ("victima", "engano")))
    canon = f._canon()
    assert canon["roles"] == [["tercero", "engano"], ["victima", "engano"]]
    # la clave JSON mantiene los pares separados estructuralmente
    assert '["tercero","engano"]' in f.clave()


# ---------------------------------------------------------------------------
# Sorteo de firmas, construcción de escenarios y planificación del lote
# (maquinaria sobre la matriz propuesta — G3 pendiente; los textos del
# lote siguen bloqueados por G5)
# ---------------------------------------------------------------------------

import random

import pytest

from generador_sinteticos import (CAUSA_POR_CATEGORIA, CAUSAS_EXCLUYENTES,
                                  EFECTOS_CONTROLADOS,
                                  ESTADO_POR_CATEGORIA,
                                  construir_escenarios, planificar_lote,
                                  redactar_texto, sortear_firma)


def test_sortear_firma_devuelve_firma_valida():
    rng = random.Random(0)
    for cat in ("R4", "R2", "R1", "R3", "R5", "R6"):
        firma = sortear_firma(rng, cat)
        assert firma.categoria == cat  # Firma.__post_init__ ya validó todo


def test_sortear_firma_categoria_invalida():
    with pytest.raises(ValueError, match="categoría"):
        sortear_firma(random.Random(0), "RX")


def test_sortear_firma_determinista():
    f1 = sortear_firma(random.Random(7), "R4")
    f2 = sortear_firma(random.Random(7), "R4")
    assert f1 == f2 and f1.clave() == f2.clave()


def test_construir_escenarios_dedup_y_numeracion():
    rng = random.Random(1)
    firmas = [_firma(), _firma(),  # duplicada → un solo escenario
              _firma(estado_hecho="consumado",
                     roles=(("tercero", "engano"), ("victima", "engano")))]
    escenarios = construir_escenarios(rng, firmas)
    assert len(escenarios) == 2
    assert [e.escenario_id for e in escenarios] == ["ESC-000001", "ESC-000002"]
    assert all(e.grupo_particion == e.escenario_id for e in escenarios)
    assert all(1 <= e.n_variantes <= 3 for e in escenarios)
    # ids opacos: no codifican categoría
    assert all("R4" not in e.escenario_id for e in escenarios)


def test_construir_escenarios_atributos_matriz_compartida():
    esc = construir_escenarios(random.Random(2), [_firma()])[0]
    assert set(esc.atributos) == {"canal_recepcion", "sector",
                                "perfil_redactor", "horario_reporte",
                                "usuarios_afectados"}


def test_planificar_lote_determinista_y_reparto():
    p1 = planificar_lote(semilla=11, n_escenarios=30)
    p2 = planificar_lote(semilla=11, n_escenarios=30)
    assert [e.firma.clave() for e in p1] == [e.firma.clave() for e in p2]
    # reparto proporcional 30: R4=8 R2=6 R1=6 R3=5 R5=3 R6=3 (round)
    assert len(p1) == sum(round(30 * v) for v in
                          (0.25, 0.20, 0.20, 0.15, 0.10, 0.10))
    assert len({e.firma.clave() for e in p1}) == len(p1)


def test_redactar_texto_sigue_bloqueado():
    """G5 pendiente (tutor, Art. 10): la redacción no se implementa."""
    esc = construir_escenarios(random.Random(0), [_firma()])[0]
    with pytest.raises(NotImplementedError, match="G5"):
        redactar_texto(esc, 1, random.Random(0))


def test_main_sigue_bloqueado():
    from generador_sinteticos import main
    with pytest.raises(NotImplementedError, match="G1, G3, G5"):
        main()


# ---------------------------------------------------------------------------
# Compatibilidad semántica de la firma (matriz aprobada + docs/02 §6.1/§6.3)
# ---------------------------------------------------------------------------

def test_causa_debe_ser_compatible_con_categoria():
    """docs/04 §3.2: la causa no se sortea libremente — cada categoría
    admite solo las causas de la matriz aprobada (p. ej. «R5 con
    causa=engaño» queda prohibido)."""
    with pytest.raises(ValueError, match="causa no admitida para R4"):
        _firma(causa=("falla técnica",))
    with pytest.raises(ValueError, match="causa no admitida para R5"):
        _firma(categoria="R5", estado_hecho="consumado",
               vector=("propagación por red",),
               roles=(("proceso_interno", "ninguno"),),
               causa=("engaño o suplantación",))
    with pytest.raises(ValueError, match="causa no admitida para R6"):
        _firma(categoria="R6", causa=("engaño o suplantación",),
               vector=("aplicación web",),
               roles=(("indeterminado", "indeterminado"),))
    # válidas: R5 interna y R6 indeterminada
    _firma(categoria="R5", estado_hecho="consumado",
           vector=("propagación por red",),
           roles=(("proceso_interno", "ninguno"),),
           causa=("falla técnica",), efectos=("servicio afectado",),
           accion_solicitada=())
    _firma(categoria="R6", causa=("desconocido",),
           vector=("aplicación web",),
           roles=(("indeterminado", "indeterminado"),))


def test_causa_desconocido_no_aplica_excluyentes():
    """docs/02 §6.1: «desconocido»/«no aplica» son excluyentes de las
    causas concretas y entre sí."""
    r6 = dict(categoria="R6", vector=("aplicación web",),
              roles=(("indeterminado", "indeterminado"),))
    with pytest.raises(ValueError, match="excluyentes"):
        _firma(**r6, causa=("desconocido", "otra causa identificada"))
    with pytest.raises(ValueError, match="excluyentes|no admitida"):
        _firma(**r6, causa=("desconocido", "no aplica"))
    with pytest.raises(ValueError, match="excluyentes|no admitida"):
        _firma(**r6, causa=("no aplica", "error humano u operativo"))
    _firma(**r6, causa=("desconocido",))            # sola: válida
    _firma(**r6, causa=("error humano u operativo",
                        "otra causa identificada"))  # concretas mezclan


def test_estado_hecho_por_categoria():
    """docs/02 §6.3: R5 siempre consumado; R6 nunca consumado."""
    with pytest.raises(ValueError, match="estado_hecho 'intento'"):
        _firma(categoria="R5", estado_hecho="intento",
               vector=("propagación por red",), causa=("falla técnica",),
               roles=(("proceso_interno", "ninguno"),))
    with pytest.raises(ValueError, match="estado_hecho 'desconocido'"):
        _firma(categoria="R5", estado_hecho="desconocido",
               vector=("propagación por red",), causa=("falla técnica",),
               roles=(("proceso_interno", "ninguno"),))
    with pytest.raises(ValueError, match="estado_hecho 'consumado'"):
        _firma(categoria="R6", estado_hecho="consumado",
               causa=("desconocido",), vector=("aplicación web",),
               roles=(("indeterminado", "indeterminado"),))
    _firma(categoria="R5", estado_hecho="consumado",
           vector=("propagación por red",), causa=("falla técnica",),
           roles=(("proceso_interno", "ninguno"),),
           efectos=("servicio afectado",), accion_solicitada=())


def test_intento_sin_efectos_consumados():
    """docs/02 §6.3: intento = acto sin éxito → no hay pérdida, datos ni
    servicio observados; sí «ninguno»/«desconocido»."""
    with pytest.raises(ValueError, match="efectos concretos exigen"):
        _firma(estado_hecho="intento", efectos=("pérdida económica",))
    with pytest.raises(ValueError, match="efectos concretos exigen"):
        _firma(estado_hecho="intento", efectos=("datos expuestos",))
    _firma(estado_hecho="intento", efectos=("ninguno",))
    _firma(estado_hecho="intento", efectos=("desconocido",))
    _firma(estado_hecho="consumado", efectos=("pérdida económica",),
           roles=(("tercero", "engano"), ("victima", "engano")))
    with pytest.raises(ValueError, match="efectos concretos exigen"):
        _firma(estado_hecho="desconocido", efectos=("servicio afectado",))
    _firma(estado_hecho="desconocido", efectos=("desconocido",))


def test_r6_exige_indicio_observable():
    """P-A (docs/02 §4/§12): R6 necesita ≥1 elemento determinado; una
    firma todo-indeterminada sería «pendiente», no una clase."""
    with pytest.raises(ValueError, match="elemento determinado"):
        _firma(categoria="R6", causa=("desconocido",),
               vector=("desconocido",),
               roles=(("indeterminado", "indeterminado"),))
    # cada componente determinado basta por sí solo
    _firma(categoria="R6", causa=("desconocido",),
           vector=("aplicación web",),
           roles=(("indeterminado", "indeterminado"),))
    _firma(categoria="R6", causa=("otra causa identificada",),
           vector=("desconocido",),
           roles=(("indeterminado", "indeterminado"),))
    _firma(categoria="R6", causa=("desconocido",),
           vector=("desconocido",),
           roles=(("tercero", "directo"),))


def test_sortear_firma_solo_produce_combinaciones_validas():
    """Propiedad: el sorteo nunca emite una firma que viole las reglas
    semánticas (la validación de Firma ya lo garantiza por construcción;
    aquí se ejercitan todas las categorías)."""
    import random as _r
    rng = _r.Random(20261128)
    for cat in ("R1", "R2", "R3", "R4", "R5", "R6"):
        for _ in range(60):
            f = sortear_firma(rng, cat)
            assert set(f.causa) <= set(CAUSA_POR_CATEGORIA[cat])
            assert f.estado_hecho in ESTADO_POR_CATEGORIA[cat]
            if f.estado_hecho == "intento":
                assert not set(f.efectos) & set(EFECTOS_CONTROLADOS)
            if set(f.causa) & set(CAUSAS_EXCLUYENTES):
                assert len(f.causa) == 1
            if cat == "R6":
                assert (any(v not in ("desconocido", "no aplica")
                            for v in f.vector)
                        or any(c not in CAUSAS_EXCLUYENTES
                               for c in f.causa)
                        or any(r != ("indeterminado", "indeterminado")
                               for r in f.roles))


# ---------------------------------------------------------------------------
# Conjuntos de roles admitidos y coherencia roles↔estado (docs/07 §5.4,
# docs/02 §6.3) — corrección de firmas detectada en auditoría de L1
# ---------------------------------------------------------------------------

from generador_sinteticos import CONJUNTOS_ROLES_POR_CATEGORIA


def test_roles_conjuntos_exactos_tabla():
    """El conjunto de roles debe ser uno de los admitidos por la tabla
    §5.4, no una combinación arbitraria del pool."""
    # válidos: conjuntos exactos de la tabla
    _firma()                                                     # R4 {t·engano}
    _firma(estado_hecho="consumado",
           roles=(("tercero", "engano"), ("victima", "engano")))  # R4 {t·e, v·e}
    _firma(categoria="R2", causa=("robo o filtración de credenciales",),
           vector=("acceso remoto",), roles=(("tercero", "directo"),),
           accion_solicitada=())
    _firma(categoria="R5", estado_hecho="consumado",
           vector=("propagación por red",), causa=("falla técnica",),
           roles=(("proceso_interno", "ninguno"),),
           efectos=("servicio afectado",), accion_solicitada=())
    _firma(categoria="R6", causa=("otra causa identificada",),
           vector=("propagación por red",),
           roles=(("usuario_interno", "abuso_privilegios"),))
    # inválidos: combinaciones que la tabla no lista
    with pytest.raises(ValueError, match="conjunto de roles no admitido"):
        _firma(estado_hecho="consumado",
               roles=(("victima", "engano"),))          # R4 sin tercero
    with pytest.raises(ValueError, match="conjunto de roles no admitido"):
        _firma(categoria="R5", estado_hecho="consumado",
               vector=("propagación por red",), causa=("falla técnica",),
               roles=(("proceso_interno", "ninguno"),
                      ("tercero", "directo")))          # R5 mezclado
    with pytest.raises(ValueError, match="conjunto de roles no admitido"):
        _firma(categoria="R6", causa=("otra causa identificada",),
               vector=("propagación por red",),
               roles=(("tercero", "directo"),
                      ("usuario_interno", "abuso_privilegios")))
    with pytest.raises(ValueError, match="no admitido para R6"):
        _firma(categoria="R6", causa=("otra causa identificada",),
               vector=("propagación por red",),
               roles=(("tercero", "indeterminado"),))   # fuera de la tabla


def test_victima_engano_exige_consumado():
    """«La víctima solo aparece si ejecuta» (§5.4): victima·engano
    afirma ejecución — intento la niega y desconocido no la afirma."""
    roles_v = (("tercero", "engano"), ("victima", "engano"))
    with pytest.raises(ValueError, match="victima·engano exige estado"):
        _firma(estado_hecho="intento", roles=roles_v)
    with pytest.raises(ValueError, match="victima·engano exige estado"):
        _firma(estado_hecho="desconocido", roles=roles_v)
    # también en R2 y R3 (la regla es del rol, no solo de R4)
    with pytest.raises(ValueError, match="victima·engano exige estado"):
        _firma(categoria="R2",
               causa=("robo o filtración de credenciales",),
               vector=("acceso remoto",), estado_hecho="intento",
               roles=(("tercero", "directo"), ("victima", "engano")))
    with pytest.raises(ValueError, match="victima·engano exige estado"):
        _firma(categoria="R3", vector=("llamada o voz",),
               estado_hecho="desconocido", roles=roles_v)
    # consumado: válido en todas las categorías con engaño
    _firma(estado_hecho="consumado", roles=roles_v)
    _firma(categoria="R3", vector=("llamada o voz",),
           estado_hecho="consumado", roles=roles_v,
           accion_solicitada=("pagar o entregar bienes",))
    _firma(categoria="R2",
           causa=("robo o filtración de credenciales",),
           vector=("acceso remoto",), estado_hecho="consumado",
           roles=(("tercero", "directo"), ("victima", "engano")),
           accion_solicitada=())


def test_engano_consumado_exige_victima():
    """§6.3: engaño consumado afirma que la víctima ejecutó lo inducido
    — tercero·engano + consumado sin victima·engano es contradictorio."""
    for cat, vec, cau, acc in (
            ("R4", ("SMS",), ("engaño o suplantación",),
             ("revelar datos",)),
            ("R3", ("llamada o voz",), ("engaño o suplantación",),
             ("pagar o entregar bienes",)),
            ("R1", ("correo electrónico",), ("engaño o suplantación",),
             ("accion inducida",))):
        with pytest.raises(ValueError, match="exige victima·engano"):
            _firma(categoria=cat, vector=vec, causa=cau,
                   estado_hecho="consumado",
                   roles=(("tercero", "engano"),),
                   accion_solicitada=acc)
        _firma(categoria=cat, vector=vec, causa=cau,
               estado_hecho="consumado",
               roles=(("tercero", "engano"), ("victima", "engano")),
               accion_solicitada=acc)
    # R1/R2 consumado por acción directa: la víctima NO es obligatoria
    # (matriz aprobada E-05: R2 consumado con tercero·directo solo)
    _firma(categoria="R1", vector=("correo electrónico",),
           causa=("engaño o suplantación",), estado_hecho="consumado",
           roles=(("tercero", "directo"),),
           accion_solicitada=("accion inducida",))
    _firma(categoria="R2", vector=("acceso remoto",),
           causa=("robo o filtración de credenciales",),
           estado_hecho="consumado", roles=(("tercero", "directo"),),
           accion_solicitada=())


def test_sortear_firma_roles_coherentes_con_estado():
    """Propiedad reforzada: el sorteo nunca emite un conjunto de roles
    fuera de la tabla ni incoherente con el estado sorteado."""
    import random as _r
    rng = _r.Random(20261128)
    admitidos = {cat: {frozenset(s) for s in sets}
                 for cat, sets in CONJUNTOS_ROLES_POR_CATEGORIA.items()}
    for cat in ("R1", "R2", "R3", "R4", "R5", "R6"):
        for _ in range(60):
            f = sortear_firma(rng, cat)
            assert frozenset(f.roles) in admitidos[cat]
            if ("victima", "engano") in f.roles:
                assert f.estado_hecho == "consumado"
            if f.estado_hecho == "consumado"                     and ("tercero", "engano") in f.roles:
                assert ("victima", "engano") in f.roles
            if f.estado_hecho != "consumado":
                assert not set(f.efectos) & set(EFECTOS_CONTROLADOS)


# ---------------------------------------------------------------------------
# R-CONS (docs/07 §6) — consistencia intrafirma para la generación ampliada.
# Reglas incondicionales en Firma.__post_init__ (R-CONS-1..4); R-CONS-5
# («tercero·engano ⇒ engaño en causa») queda en el sorteo + verificar_rcons
# porque L1 conserva la excepción ESC-000190. La extensión a
# «victima·engano ⇒ causa ≠ desconocido» fue revertida como indebida.
# ---------------------------------------------------------------------------

from generador_sinteticos import (ACCION_ADMITIDA_POR_CATEGORIA,
                                  verificar_rcons)


def _r5(**kw):
    base = dict(categoria="R5", estado_hecho="consumado",
                vector=("propagación por red",), causa=("falla técnica",),
                efectos=("servicio afectado",),
                roles=(("proceso_interno", "ninguno"),),
                accion_solicitada=())
    base.update(kw)
    return Firma(**base)


def test_rcons1_r5_exige_servicio_afectado():
    """R-CONS-1: la indisponibilidad es inherente a R5."""
    _r5(efectos=("servicio afectado", "datos expuestos"))
    for efe in (("ninguno",), ("desconocido",), ("datos expuestos",)):
        with pytest.raises(ValueError, match="R-CONS-1"):
            _r5(efectos=efe)


def test_rcons2_accion_por_categoria():
    """R-CONS-2: acción coherente con la categoría (docs/02 §5.4)."""
    # R3 solo admite «pagar o entregar bienes» o vacía — «revelar datos»
    # fue el origen de los 19 defectos F2 de L1
    with pytest.raises(ValueError, match="R-CONS-2"):
        _firma(categoria="R3", vector=("llamada o voz",))
    _firma(categoria="R3", vector=("llamada o voz",),
           accion_solicitada=("pagar o entregar bienes",))
    _firma(categoria="R3", vector=("llamada o voz",),
           accion_solicitada=())
    # R4 no admite «pagar o entregar bienes» (eso es R3)
    with pytest.raises(ValueError, match="R-CONS-2"):
        _firma(accion_solicitada=("pagar o entregar bienes",))
    # R5/R0 no documentan pedido a la víctima: solo vacía
    with pytest.raises(ValueError, match="R-CONS-2"):
        _r5(accion_solicitada=("accion inducida",))
    # R1/R2 solo «accion inducida» o vacía (salvo la opción B de R2)
    with pytest.raises(ValueError, match="R-CONS-2"):
        _firma(categoria="R1", accion_solicitada=("revelar datos",))


def test_rcons2_opcion_b_r2_accion_secundaria():
    """Opción B (docs/07 §6, 30/11/2026): en R2 con `victima·engano`
    (la firma afirma que la víctima ejecutó lo inducido) se admiten
    `pagar o entregar bienes` (E-06, +R3 sec.) y `revelar datos`
    (E-18, +R4 sec.)."""
    roles_v = (("tercero", "directo"), ("victima", "engano"))
    # E-06: víctima transfiere guiada con sesión activa → +R3 secundaria
    e06 = _firma(categoria="R2", estado_hecho="consumado",
                 vector=("acceso remoto",), causa=("engaño o suplantación",),
                 efectos=("pérdida económica",), roles=roles_v,
                 accion_solicitada=("pagar o entregar bienes",))
    # E-18: token revelado + transferencias del tercero → +R4 secundaria
    e18 = _firma(categoria="R2", estado_hecho="consumado",
                 vector=("aplicación web",), causa=("engaño o suplantación",),
                 efectos=("pérdida económica",), roles=roles_v,
                 accion_solicitada=("revelar datos",))
    assert verificar_rcons(e06) == verificar_rcons(e18) == []
    # «accion inducida» y vacía siguen admitidas con victima·engano
    _firma(categoria="R2", estado_hecho="consumado",
           vector=("acceso remoto",), causa=("engaño o suplantación",),
           roles=roles_v, accion_solicitada=("accion inducida",))
    _firma(categoria="R2", estado_hecho="consumado",
           vector=("acceso remoto",), causa=("engaño o suplantación",),
           roles=roles_v, accion_solicitada=())


def test_rcons2_opcion_b_no_habilita_indiscriminadamente():
    """La apertura es condicional: sin `victima·engano` la restricción
    base se mantiene, y no se extiende a otras categorías."""
    roles_d = (("tercero", "directo"),)
    base = dict(categoria="R2", estado_hecho="consumado",
                vector=("acceso remoto",), roles=roles_d)
    # R2 sin victima·engano: pagar/revelar rechazados
    with pytest.raises(ValueError, match="R-CONS-2"):
        _firma(**base, causa=("engaño o suplantación",),
               efectos=("pérdida económica",),
               accion_solicitada=("pagar o entregar bienes",))
    with pytest.raises(ValueError, match="R-CONS-2"):
        _firma(**base, causa=("robo o filtración de credenciales",),
               accion_solicitada=("revelar datos",))
    # R1 con victima·engano NO se abre: solo R2 tiene la opción B
    with pytest.raises(ValueError, match="R-CONS-2"):
        _firma(categoria="R1", estado_hecho="consumado",
               vector=("correo electrónico",),
               causa=("engaño o suplantación",),
               roles=(("tercero", "directo"), ("victima", "engano")),
               accion_solicitada=("pagar o entregar bienes",))
    # R3 con victima·engano: «revelar datos» sigue prohibido (es R4)
    with pytest.raises(ValueError, match="R-CONS-2"):
        _firma(categoria="R3", estado_hecho="consumado",
               vector=("llamada o voz",),
               roles=(("tercero", "engano"), ("victima", "engano")),
               accion_solicitada=("revelar datos",))


def test_sorteo_r2_puede_emitir_accion_secundaria():
    """El sorteo puede producir firmas R2 con acción secundaria solo
    cuando hay `victima·engano` — nunca sin ella."""
    import random as _r
    rng = _r.Random(20261201)
    vistos = 0
    for _ in range(400):
        f = sortear_firma(rng, "R2")
        assert verificar_rcons(f) == []
        if set(f.accion_solicitada) & {"pagar o entregar bienes",
                                       "revelar datos"}:
            assert ("victima", "engano") in f.roles
            vistos += 1
    assert vistos > 0  # el sorteo cubre el caso


def test_rcons3_vector_no_aplica_excluyente():
    """R-CONS-3: «no aplica» afirma que el canal no corresponde — no se
    mezcla; «desconocido» sí puede convivir con concretos (D2/E-31)."""
    with pytest.raises(ValueError, match="R-CONS-3"):
        _r5(vector=("no aplica", "otro identificado"))
    with pytest.raises(ValueError, match="R-CONS-3"):
        _r5(vector=("no aplica", "desconocido"))
    _r5(vector=("no aplica",))                          # sola: válida
    _r5(vector=("desconocido", "otro identificado"))    # mezcla válida


def test_rcons4_explotacion_exige_agente():
    """R-CONS-4: «explotación de servicio» es inaplicable a una falla
    interna sin agente ({proceso_interno·ninguno})."""
    with pytest.raises(ValueError, match="R-CONS-4"):
        _r5(vector=("explotación de servicio",))
    _r5(vector=("explotación de servicio",),
        roles=(("tercero", "directo"),))  # con agente: válida


def test_rcons5_victima_engano_no_restringe_causa():
    """R-CONS-5 se limita a ``tercero·engano``: ``victima·engano`` por sí
    solo no impone la causa (docs/07 §6). Las combinaciones admitidas
    por E-14 y afines no deben rechazarse:
    - v·engano con causa concreta distinta de engaño (E-14: robo de
      credenciales — la víctima ejecutó tras un acceso por credenciales);
    - v·engano con causa «desconocido» (la extensión que lo prohibía fue
      revertida: el factor causal puede no ser determinable aunque la
      ejecución de la víctima sí esté documentada)."""
    roles_v = (("tercero", "directo"), ("victima", "engano"))
    for causa in (("robo o filtración de credenciales",),
                  ("desconocido",)):
        f = _firma(categoria="R2", estado_hecho="consumado",
                   vector=("aplicación web",), causa=causa,
                   roles=roles_v, accion_solicitada=())
        assert verificar_rcons(f) == []
    # conjunto {t·engano, v·engano} con causa sin engaño: sigue informado
    # por R-CONS-5 vía tercero·engano
    f2 = _firma(categoria="R1", estado_hecho="consumado",
                vector=("correo electrónico",),
                causa=("otra causa identificada",),
                roles=(("tercero", "engano"), ("victima", "engano")),
                accion_solicitada=("accion inducida",))
    assert any("R-CONS-5" in v for v in verificar_rcons(f2))


def test_verificar_rcons_informa_la_excepcion():
    """«tercero·engano» sin «engaño» en causa no rompe el constructor
    (la excepción ESC-000190 de L1 existe) pero se informa, y el sorteo
    nunca la produce."""
    f = _firma(categoria="R1", causa=("otra causa identificada",),
               accion_solicitada=("accion inducida",))  # roles {t·engano}
    assert any("R-CONS-5" in v for v in verificar_rcons(f))
    assert verificar_rcons(_firma()) == []
    import random as _r
    rng = _r.Random(20261130)
    for cat in ("R1", "R2", "R3", "R4", "R5", "R6"):
        for _ in range(60):
            assert verificar_rcons(sortear_firma(rng, cat)) == []
