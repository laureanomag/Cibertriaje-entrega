"""Herramientas de calibración E2 — análisis previo a fijar el umbral `u`.

Implementa el procedimiento aprobado (D5 + docs/04 §1.1) **sin fijar
valor**: enumera pares cross-escenario con similitud coseno TF-IDF
(`char_wb`, 3–5), calcula componentes conexas parametrizadas por `u` y
censa su composición. **No fusiona datos, no modifica `grupo_particion`,
no escribe sobre datasets del proyecto** — la fusión se aplica en los
scripts de entrenamiento con el umbral elegido (u = 0,70).

Representante por escenario: la variante 1 (decisión provisional y
configurable vía parámetro — docs/04 §1.1 exige comparar «textos
representativos» entre escenarios).
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from similitud_textual import vectorizar


def _get(reg, campo, default=""):
    return reg[campo] if isinstance(reg, dict) else getattr(reg, campo, default)


# ---------------------------------------------------------------------------
# Representantes y pares
# ---------------------------------------------------------------------------

def representantes(registros, variante_pref: int = 1) -> dict:
    """``{escenario_id: texto}`` con la variante ``variante_pref`` por
    escenario; si un escenario no la tiene, toma la de menor número
    (determinista). Nunca mezcla textos de escenarios distintos."""
    por_esc = defaultdict(list)
    for r in registros:
        por_esc[_get(r, "escenario_id")].append(
            (_get(r, "variante"), str(_get(r, "texto") or "")))
    reps = {}
    for esc, vars_ in por_esc.items():
        elegida = next((t for v, t in vars_ if v == variante_pref), None)
        reps[esc] = elegida if elegida is not None \
            else min(vars_)[1]
    return reps


def pares_similares(reps: dict, umbral_min: float = 0.6) -> tuple:
    """Todos los pares cross-escenario con coseno ≥ ``umbral_min``.

    Devuelve ``(pares, ids, S)`` donde ``pares`` es una lista ordenada de
    ``(esc_a, esc_b, sim)`` con ``esc_a < esc_b`` (sin auto-pares ni
    duplicados), ``ids`` el orden posicional y ``S`` la matriz densa de
    similitudes (diagonal incluida) para análisis posteriores.
    ``umbral_min`` es el piso de **exploración**, no el umbral de fusión."""
    ids = sorted(reps)
    X, _ = vectorizar([reps[i] for i in ids])
    S = (X @ X.T).toarray()
    pares = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            s = float(S[i, j])
            if s >= umbral_min:
                pares.append((ids[i], ids[j], s))
    return pares, ids, S


def sim_max_por_escenario(reps: dict) -> dict:
    """``{escenario_id: similitud con su vecino cross-escenario más
    cercano}`` — la distribución que E2 inspecciona."""
    _, ids, S = pares_similares(reps, umbral_min=0.0)
    n = len(ids)
    out = {}
    for i, esc in enumerate(ids):
        fila = S[i].copy()
        fila[i] = -1.0
        out[esc] = float(fila.max()) if n > 1 else 0.0
    return out


# ---------------------------------------------------------------------------
# Componentes conexas parametrizadas por u
# ---------------------------------------------------------------------------

def componentes_conexas(pares: list, u: float) -> list:
    """Componentes conexas del grafo escenario–arista(sim ≥ ``u``).

    Agrupamiento transitivo (D5): si A~B y B~C, los tres comparten
    componente aunque A–C queden por debajo de ``u``. Devuelve lista de
    frozensets ordenada por tamaño desc y luego por menor id."""
    if not (0.0 <= u <= 1.0):
        raise ValueError(f"u fuera de [0,1]: {u!r}")
    padre = {}

    def raiz(x):
        padre.setdefault(x, x)
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    for a, b, s in pares:
        if s >= u:
            ra, rb = raiz(a), raiz(b)
            if ra != rb:
                padre[max(ra, rb)] = min(ra, rb)   # raíz = menor id
    comps = defaultdict(set)
    for a, b, s in pares:
        if s >= u:
            comps[raiz(a)].add(a)
            comps[raiz(a)].add(b)
    return sorted((frozenset(c) for c in comps.values()),
                  key=lambda c: (-len(c), min(c)))


def solitarios(ids: list, componentes: list) -> list:
    """Escenarios sin arista ≥ ``u``: componentes unitarios (su grupo
    sigue siendo su propio ``escenario_id``)."""
    fusionados = set().union(*componentes) if componentes else set()
    return sorted(set(ids) - fusionados)


def censo_componentes(componentes: list, ids: list, S,
                      clases: dict = None) -> list:
    """Censo por componente: tamaño, miembros, similitud mínima interna
    (diámetro — una cadena transitiva la deprime) y composición por clase
    si se provee ``clases`` = {escenario_id: clase}."""
    pos = {e: i for i, e in enumerate(ids)}
    censo = []
    for comp in componentes:
        miembros = sorted(comp)
        sims = [float(S[pos[a], pos[b]])
                for x, a in enumerate(miembros) for b in miembros[x + 1:]]
        fila = {"miembros": miembros, "tamano": len(miembros),
                "sim_min_interna": min(sims) if sims else None}
        if clases:
            por_clase = defaultdict(int)
            for m in miembros:
                por_clase[clases.get(m, "?")] += 1
            fila["por_clase"] = dict(sorted(por_clase.items()))
            fila["multiclase"] = len(por_clase) > 1
        censo.append(fila)
    return censo


def sensibilidad_u(pares: list, ids: list, S, valores_u: list,
                   clases: dict = None) -> dict:
    """Por cada ``u`` candidato: censo de componentes fusionadas más el
    conteo de solitarios — estabilidad del agrupamiento alrededor del
    valor finalmente elegido (±0,05 sugerido)."""
    out = {}
    for u in valores_u:
        comps = componentes_conexas(pares, u)
        censo = censo_componentes(comps, ids, S, clases)
        out[u] = {"componentes": censo,
                  "n_componentes_fusionadas": len(comps),
                  "n_solitarios": len(solitarios(ids, comps)),
                  "n_multiclase": sum(
                      c.get("multiclase", False) for c in censo)}
    return out


# ---------------------------------------------------------------------------
# Auditoría
# ---------------------------------------------------------------------------

def escribir_auditoria_pares(pares: list, ruta: Path, clases: dict = None):
    """CSV de revisión: un par por fila, ordenado por similitud desc.

    ``clases`` ({escenario_id: clase}) añade las columnas de clase para la
    revisión de falsos agrupamientos."""
    campos = ["escenario_a", "escenario_b", "similitud"]
    if clases:
        campos += ["clase_a", "clase_b", "misma_clase"]
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for a, b, s in sorted(pares, key=lambda p: (-p[2], p[0], p[1])):
            fila = {"escenario_a": a, "escenario_b": b,
                    "similitud": f"{s:.6f}"}
            if clases:
                fila.update(clase_a=clases.get(a, ""),
                            clase_b=clases.get(b, ""),
                            misma_clase=clases.get(a) == clases.get(b))
            w.writerow(fila)
