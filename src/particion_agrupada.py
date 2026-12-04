"""Partición agrupada del lote sintético — `grupo_particion` como unidad.

Regla (docs/04 §1.2, ítem 2): **toda partición se hace por
``grupo_particion``, antes de cualquier split** — las variantes de un
grupo permanecen juntas en ``pool_sel``, ``val_sub`` o ``test``.
Los tamaños por defecto son los aprobados en G4: pool_sel 180,
val_sub 60, test 60 escenarios (docs/04 §3.2–3.3).

Fundamento: la CV/split aleatorio sobre datos con estructura de
dependencia subestima el error (Roberts et al. 2017, *Ecography*
40(8):913–929, doi:10.1111/ecog.02881); aquí la estructura es el grupo
de escenario — variantes de un mismo escenario son reexpresiones del
mismo hecho y no deben separarse nunca.

Diseño determinista: con la misma semilla y el mismo conjunto de grupos
la partición es idéntica (reproducibilidad, trazabilidad Art. 10). El
reparto por clase usa el método del resto mayor, así cada partición
conserva —hasta donde el conteo entero lo permite— la proporción de
clases del conjunto (mismo objetivo que ``StratifiedGroupKFold``, pero
con conteos exactos por partición como exige G4).

Limitación declarada: es un reparto estratificado por clase, no por
``u`` de similitud — la fusión de grupos por similitud (E2) ocurre
**antes**, al asignar ``grupo_particion``; este módulo solo respeta la
agrupación ya decidida.
"""

from __future__ import annotations

import random
from collections import defaultdict

# Tamaños aprobados (G4, docs/04 §3.2–3.3): unidad = escenario/grupo.
PARTICIONES_G4 = {"pool_sel": 180, "val_sub": 60, "test": 60}


def _reparto_proporcional(n_grupos: int, tamanos: dict) -> dict:
    """Reparto entero proporcional por método del resto mayor.

    Determinista: el desempate usa el nombre de la partición (orden
    lexicográfico), no el orden de inserción ni el azar.
    """
    total_obj = sum(tamanos.values())
    if total_obj <= 0:
        raise ValueError("los tamaños objetivo deben sumar un valor > 0")
    base, restos = {}, []
    for nombre, objetivo in tamanos.items():
        exacto = n_grupos * objetivo / total_obj
        base[nombre] = int(exacto)
        restos.append((exacto - base[nombre], nombre))
    faltan = n_grupos - sum(base.values())
    for _, nombre in sorted(restos, key=lambda t: (-t[0], t[1]))[:faltan]:
        base[nombre] += 1
    return base


def _estrato(clases) -> frozenset:
    """Normaliza la etiqueta(s) de un grupo a ``frozenset`` de clases.

    Acepta un ``str`` (grupo monoclase) o un iterable de clases (grupo
    multiclase fusionado por similitud, E2). El multi-conjunto completo
    es el estrato del grupo (docs/04 §3.2: «cuenta con su multi-conjunto
    de etiquetas completo») — un grupo fusionado no se fracciona entre
    estratos porque es atómico y los tamaños por partición son exactos.
    """
    fs = frozenset([clases]) if isinstance(clases, str) else frozenset(clases)
    if not fs:
        raise ValueError("grupo sin clases")
    return fs


def particionar_grupos(grupos_clases: dict, tamanos: dict = None,
                       semilla: int = 0) -> dict:
    """Asigna cada ``grupo_particion`` a una partición, sin solapamiento.

    Parámetros
    ----------
    grupos_clases : dict {grupo_id: clase | iterable de clases}
        Clase(s) de cada grupo. Un grupo monoclase recibe ``str``; un
        grupo **multiclase** (fusión E2 de escenarios de categorías
        distintas) recibe el conjunto completo de clases — es su estrato
        (docs/04 §3.2) y permanece atómico.
    tamanos : dict {nombre_particion: cantidad_objetivo}, opcional
        Unidad: grupos. Por defecto :data:`PARTICIONES_G4`.
    semilla : int
        Semilla del sorteo; misma semilla + mismos grupos → misma
        partición (determinista).

    Devuelve
    --------
    dict {nombre_particion: frozenset(grupo_id)} — particiones
    disjuntas cuya unión son todos los grupos.

    Lanza ``ValueError`` si hay menos grupos que el total pedido, si un
    nombre de partición se repite, si algún grupo no tiene clases o si
    ``grupos_clases`` está vacío.
    """
    if not grupos_clases:
        raise ValueError("grupos_clases está vacío")
    tamanos = dict(PARTICIONES_G4 if tamanos is None else tamanos)
    if len(tamanos) != len(set(tamanos)):
        raise ValueError("nombres de partición duplicados")
    if len(grupos_clases) < sum(tamanos.values()):
        raise ValueError(
            f"hay {len(grupos_clases)} grupos pero las particiones piden "
            f"{sum(tamanos.values())}")

    por_estrato = defaultdict(list)
    for grupo, clases in grupos_clases.items():
        por_estrato[_estrato(clases)].append(grupo)

    rng = random.Random(semilla)
    particiones = {nombre: [] for nombre in tamanos}
    # Orden de particiones fijo para el reparto: nombre de mayor objetivo
    # primero (empate → lexicográfico) — determinista y documentado.
    orden_part = sorted(tamanos, key=lambda p: (-tamanos[p], p))
    # Estratos en orden determinista: multi-conjunto ordenado de clases.
    for estrato in sorted(por_estrato, key=lambda e: sorted(e)):
        grupos = sorted(por_estrato[estrato])
        rng.shuffle(grupos)
        cuota = _reparto_proporcional(len(grupos), tamanos)
        pos = 0
        for nombre in orden_part:
            particiones[nombre].extend(grupos[pos:pos + cuota[nombre]])
            pos += cuota[nombre]
    resultado = {n: frozenset(g) for n, g in particiones.items()}
    verificar_sin_solape(resultado)
    return resultado


def verificar_sin_solape(particiones: dict):
    """Verifica que las particiones sean disjuntas y lanza si no lo son."""
    vistos = set()
    for nombre, grupos in particiones.items():
        inter = vistos & set(grupos)
        if inter:
            raise ValueError(
                f"partición {nombre!r} comparte grupos con otra: "
                f"{sorted(inter)[:5]}")
        vistos |= set(grupos)


def asignar_particion(particiones: dict) -> dict:
    """Devuelve el mapa inverso {grupo_id: nombre_particion}."""
    mapa = {}
    for nombre, grupos in particiones.items():
        for grupo in grupos:
            mapa[grupo] = nombre
    return mapa


def particion_de_registros(registros, tamanos: dict = None,
                           semilla: int = 0) -> dict:
    """Particiona un lote de registros por su ``grupo_particion``.

    Acepta objetos con atributos (``Registro`` del generador) o dicts.
    Devuelve el mismo formato que :func:`particionar_grupos`.
    """
    def get(r, campo):
        return r[campo] if isinstance(r, dict) else getattr(r, campo)

    grupos_clases = defaultdict(set)
    for r in registros:
        grupos_clases[get(r, "grupo_particion")].add(
            get(r, "categoria_intencionada"))
    return particionar_grupos(grupos_clases, tamanos, semilla)
