import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from extraccion_openmalsec import (cargar_registros, esquema, extraer_registro,
                                   texto_canonico)

REG_CAPS = {
    "id": "caps-ejemplo-001",
    "Instruction": "Determina si este correo es phishing.",
    "Input": "Subject: \"Aviso\" Body: \"Verifique su cuenta en https://x.example.org\"",
    "Output": "Phishing por enlace externo.",
    "Metadata": {"threat_type": "phishing", "language": "es",
                 "provenance": "synthetic_curated"},
}

REG_LOWER = {
    "id": "lower-ejemplo-003",
    "instruction": "Analizá este escenario de seguridad.",
    "input": {
        "source": "email",
        "actor": "synthetic-familia-3",
        "subject": "Su contraseña vence hoy",
        "message": "Ingrese en https://password-3.example.org para renovar.",
        "artifacts": [],
        "context": {"case_reference": "INC-2403", "organisation": "Org X",
                    "subject_user": "User Y", "device": "WS-021"},
    },
    "output": {"classification": "phishing", "threat_type": "phishing",
               "summary": "Phishing de renovación de contraseña.",
               "indicators": [], "attack_techniques": [],
               "recommended_actions": []},
    "metadata": {"record_family": "password-expiry", "variant": 3,
                 "synthetic": True, "provenance": "synthetic_curated"},
}

REG_COMPAT = {  # dict sin metadata (caso ceo-hr)
    "id": "compat-001",
    "instruction": "Analizá este correo ejecutivo.",
    "input": {"channel": "email", "sender": "ceo@example.org",
              "subject": "Pago urgente", "message": "Transfiera ya.",
              "attachment": "factura.pdf contenido que no debe entrar"},
    "output": {"classification": "fraud", "threat_type": "bec",
               "description": "Suplantación de CEO."},
}


def test_esquema_caps():
    assert esquema(REG_CAPS) == "plano"
    assert texto_canonico(REG_CAPS) == REG_CAPS["Input"]


def test_esquema_lowercase():
    assert esquema(REG_LOWER) == "estructurado_v2"
    assert texto_canonico(REG_LOWER) == (
        "Su contraseña vence hoy "
        "Ingrese en https://password-3.example.org para renovar.")


def test_esquema_compat():
    assert esquema(REG_COMPAT) == "estructurado_compat"
    texto = texto_canonico(REG_COMPAT)
    assert texto == "Pago urgente Transfiera ya."
    assert "factura.pdf" not in texto  # attachment excluido


def test_campos_ausentes():
    reg = {"id": "x", "input": {"message": "solo mensaje"}}
    assert texto_canonico(reg) == "solo mensaje"
    reg = {"id": "x", "input": {"subject": "solo asunto"}}
    assert texto_canonico(reg) == "solo asunto"


def test_valores_vacios():
    reg = {"id": "x", "input": {"subject": "", "message": "  "}}
    # "  " no es cadena vacía: se conserva tal cual (sin inventar ni recortar)
    assert texto_canonico(reg) == "  "
    reg = {"id": "x", "input": {"subject": "", "message": ""}}
    fila = extraer_registro("s", reg)
    assert fila["texto"] == "" and "texto_vacio" in fila["problemas"]


def test_registro_malformado():
    for reg in ({}, {"input": None}, {"input": 42}, {"Input": 7}):
        fila = extraer_registro("s", reg)
        assert fila["id"] is None or isinstance(fila["texto"], str)
    fila = extraer_registro("s", {})
    assert "id_ausente" in fila["problemas"] and fila["texto"] == ""


def test_exclusion_campos_contaminantes():
    texto = texto_canonico(REG_LOWER)
    for filtrado in ("Analizá",                      # instruction
                     "renovación de contraseña",     # output.summary
                     "synthetic-familia-3",          # actor
                     "INC-2403",                     # case_reference
                     "Org X"):                       # context.organisation
        assert filtrado not in texto


def test_conservacion_identificador():
    assert extraer_registro("s", REG_CAPS)["id"] == "caps-ejemplo-001"
    assert extraer_registro("s", REG_LOWER)["id"] == "lower-ejemplo-003"
    assert extraer_registro("s", REG_LOWER)["record_family"] == "password-expiry"


def test_no_muta_registro():
    reg = copy.deepcopy(REG_LOWER)
    antes = copy.deepcopy(reg)
    texto_canonico(reg)
    extraer_registro("s", reg)
    assert reg == antes


def test_integridad_archivos(tmp_path):
    datos = [REG_LOWER, REG_CAPS, REG_COMPAT]
    ruta = tmp_path / "subconjunto-ejemplo.json"
    ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    h_antes = hashlib.sha256(ruta.read_bytes()).hexdigest()
    filas = cargar_registros(tmp_path)
    h_despues = hashlib.sha256(ruta.read_bytes()).hexdigest()
    assert h_antes == h_despues
    assert len(filas) == 3
    assert {f["subconjunto"] for f in filas} == {"subconjunto-ejemplo"}


def test_cargar_excluye_manifest(tmp_path):
    (tmp_path / "MANIFEST.json").write_text("{}", encoding="utf-8")
    (tmp_path / "a.json").write_text(json.dumps([REG_CAPS]), encoding="utf-8")
    assert len(cargar_registros(tmp_path)) == 1


def test_dataset_real_sin_descartes():
    raiz = Path(__file__).resolve().parent.parent / (
        "data/raw/open-malsec/"
        "df0418369096daa255a172f591a32927b1fcfb90")
    if not raiz.is_dir():
        pytest.skip("dataset Open-MalSec no presente")
    filas = cargar_registros(raiz)
    assert len(filas) == 1104                       # ningún registro descartado
    assert len({f["id"] for f in filas}) == 1104    # ids únicos conservados
    vacios = [f for f in filas if f["texto"] == ""]
    assert vacios == []                             # dato observado: 0 vacíos
