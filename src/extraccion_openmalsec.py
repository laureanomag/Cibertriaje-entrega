"""Extracción de la representación textual canónica de Open-MalSec.

Decisión aprobada (22/11/2026):

- Registros de esquema ``plano`` (claves en mayúsculas: ``Input``):
  ``texto = Input`` completo.
- Registros de esquema estructurado (claves en minúsculas):
  ``texto = subject + " " + message`` con los campos presentes y no vacíos.
- Se excluyen ``attachment``, ``instruction``, ``output``, ``metadata``,
  ``context``, ``actor`` y ``case_reference`` del texto canónico.
- Nunca se descarta un registro: los problemas se reportan en
  ``extraer_registro(...).["problemas"]`` sin inventar contenido.
- Las variantes de ``record_family`` NO son duplicados reales: el campo se
  conserva solo como trazabilidad.

Uso::

    from extraccion_openmalsec import cargar_registros, texto_canonico

    om = cargar_registros("data/raw/open-malsec/<revisión>/")
    om["texto"] = om["extraer"].map(texto_canonico)  # o ya viene en om["texto"]
"""

import json
from pathlib import Path

SEPARADOR = " "


def esquema(reg):
    """Devuelve el dialecto del registro: 'plano', 'estructurado_v2' o
    'estructurado_compat' (dict sin metadata, p. ej. ceo-hr)."""
    if "Input" in reg:
        return "plano"
    if "metadata" in reg:
        return "estructurado_v2"
    return "estructurado_compat"


def _texto_estructurado(inp):
    """Concatena subject + message de un input dict, usando solo cadenas
    presentes y no vacías. Devuelve (texto, campos_omitidos)."""
    if not isinstance(inp, dict):
        return "", ["input_no_dict"]
    partes, omitidos = [], []
    for campo in ("subject", "message"):
        valor = inp.get(campo)
        if isinstance(valor, str) and valor:
            partes.append(valor)
        elif valor is not None:
            omitidos.append(f"{campo}_no_str" if not isinstance(valor, str) else f"{campo}_vacio")
        else:
            omitidos.append(f"{campo}_ausente")
    return SEPARADOR.join(partes), omitidos


def texto_canonico(reg):
    """Representación textual canónica según la especificación aprobada."""
    e = esquema(reg)
    if e == "plano":
        valor = reg.get("Input")
        return valor if isinstance(valor, str) else ""
    texto, _ = _texto_estructurado(reg.get("input"))
    return texto


def extraer_registro(subconjunto, reg):
    """Extrae el registro a una fila plana con trazabilidad.

    Conserva el ``id`` original, el esquema detectado y los metadatos de
    trazabilidad. Nunca descarta el registro; los problemas se listan en
    ``problemas``.
    """
    e = esquema(reg)
    problemas = []
    rid = reg.get("id")
    if rid is None:
        problemas.append("id_ausente")

    if e == "plano":
        md_ = reg.get("Metadata")
        if not isinstance(md_, dict):
            if md_ is not None:
                problemas.append("Metadata_no_dict")
            md_ = {}
        valor = reg.get("Input")
        texto = valor if isinstance(valor, str) else ""
        if isinstance(valor, str) and not valor:
            problemas.append("Input_vacio")
        elif not isinstance(valor, str):
            problemas.append("Input_ausente_o_no_str")
        fila = dict(subconjunto=subconjunto, id=rid, esquema=e, texto=texto,
                    asunto=None,
                    classification=None, threat_type=md_.get("threat_type"),
                    record_family=None, variant=None, synthetic=None,
                    provenance=md_.get("provenance"),
                    idioma_declarado=md_.get("language"),
                    case_reference=None, organisation=None)
    else:
        inp = reg.get("input")
        inp = inp if isinstance(inp, dict) else {}
        out = reg.get("output")
        out = out if isinstance(out, dict) else {}
        md_ = reg.get("metadata")
        if not isinstance(md_, dict):
            if md_ is not None:
                problemas.append("metadata_no_dict")
            md_ = {}
        ctx = inp.get("context")
        ctx = ctx if isinstance(ctx, dict) else {}
        texto, omitidos = _texto_estructurado(reg.get("input"))
        problemas += omitidos
        if not texto:
            problemas.append("texto_vacio")
        fila = dict(subconjunto=subconjunto, id=rid, esquema=e, texto=texto,
                    asunto=inp.get("subject"),
                    classification=out.get("classification"),
                    threat_type=out.get("threat_type"),
                    record_family=md_.get("record_family"),
                    variant=md_.get("variant"),
                    synthetic=md_.get("synthetic"),
                    provenance=md_.get("provenance"),
                    idioma_declarado=None,
                    case_reference=ctx.get("case_reference"),
                    organisation=ctx.get("organisation"))
    fila["problemas"] = problemas
    return fila


def cargar_registros(directorio):
    """Carga todos los archivos JSON de datos del directorio (excluye
    MANIFEST.json) y devuelve una lista de filas de ``extraer_registro``.
    Solo lectura: los archivos fuente no se modifican."""
    directorio = Path(directorio)
    filas = []
    for ruta in sorted(directorio.glob("*.json")):
        if ruta.name == "MANIFEST.json":
            continue
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if not isinstance(datos, list):
            continue
        subconjunto = ruta.stem
        for reg in datos:
            if isinstance(reg, dict):
                filas.append(extraer_registro(subconjunto, reg))
            else:
                filas.append(dict(subconjunto=subconjunto, id=None,
                                  esquema="malformado", texto="", asunto=None,
                                  classification=None, threat_type=None,
                                  record_family=None, variant=None,
                                  synthetic=None, provenance=None,
                                  idioma_declarado=None,
                                  case_reference=None, organisation=None,
                                  problemas=["registro_no_dict"]))
    return filas
