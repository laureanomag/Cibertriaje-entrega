"""Pruebas de configuración de Docker Compose y del Dockerfile del dashboard.

Validan la *declaración* de los archivos (parseando el YAML real): qué
servicios activa cada compose file, que el dashboard no arrastra
PostgreSQL ni exige PGPASSWORD, que data/ se monta solo lectura y que el
HEALTHCHECK apunta al endpoint real de Streamlit. No construyen imágenes
ni levantan contenedores — eso se verificó aparte con el daemon.
"""

import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent


def _leer_compose(nombre):
    with open(RAIZ / nombre, encoding="utf-8") as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# docker-compose.yml: solo PostgreSQL, dashboard fuera del archivo
# ---------------------------------------------------------------------------

def test_compose_principal_solo_postgres():
    conf = _leer_compose("docker-compose.yml")
    assert set(conf["services"]) == {"postgres"}


def test_dashboard_no_esta_en_compose_principal():
    conf = _leer_compose("docker-compose.yml")
    assert "dashboard" not in conf["services"]


def test_postgres_exige_pgpassword():
    """PGPASSWORD sigue siendo obligatoria (sintaxis :? de compose)."""
    conf = _leer_compose("docker-compose.yml")
    env = conf["services"]["postgres"]["environment"]
    pw = env.get("POSTGRES_PASSWORD", "")
    assert ":?" in pw  # falla en `compose config` si falta — no se debilita


def test_postgres_healthcheck_pg_isready():
    conf = _leer_compose("docker-compose.yml")
    test = conf["services"]["postgres"]["healthcheck"]["test"]
    assert any("pg_isready" in parte for parte in test)


# ---------------------------------------------------------------------------
# docker-compose.dashboard.yml: dashboard solo, sin postgres ni PGPASSWORD
# ---------------------------------------------------------------------------

def test_compose_dashboard_servicio_unico():
    conf = _leer_compose("docker-compose.dashboard.yml")
    assert set(conf["services"]) == {"dashboard"}


def test_dashboard_no_requiere_pgpassword():
    """El compose del dashboard no interpola ninguna variable PG*."""
    texto = (RAIZ / "docker-compose.dashboard.yml").read_text(
        encoding="utf-8")
    assert not re.search(r"\$\{PG[A-Z]+", texto)


def test_dashboard_cibertriaje_db_ruta_contenedor():
    conf = _leer_compose("docker-compose.dashboard.yml")
    env = conf["services"]["dashboard"].get("environment", {})
    db = env.get("CIBERTRIAJE_DB", "")
    # Default válido dentro del contenedor bajo el mount /app/data
    assert ":-/app/data/processed/cibertriaje.sqlite}" in db


def test_dashboard_monta_data_solo_lectura():
    conf = _leer_compose("docker-compose.dashboard.yml")
    vols = conf["services"]["dashboard"].get("volumes", [])
    assert "./data:/app/data:ro" in vols


def test_dashboard_expone_puerto_8501():
    conf = _leer_compose("docker-compose.dashboard.yml")
    puertos = conf["services"]["dashboard"].get("ports", [])
    assert any(str(p).endswith(":8501") for p in puertos)


# ---------------------------------------------------------------------------
# Dockerfile.dashboard: endpoint de salud real y usuario no-root
# ---------------------------------------------------------------------------

def _dockerfile():
    return (RAIZ / "Dockerfile.dashboard").read_text(encoding="utf-8")


def test_dockerfile_healthcheck_endpoint_streamlit():
    """/_stcore/health es el endpoint real de Streamlit (no /healthz)."""
    texto = _dockerfile()
    assert "HEALTHCHECK" in texto
    assert "/_stcore/health" in texto


def test_dockerfile_usuario_no_root():
    texto = _dockerfile()
    m = re.search(r"^USER\s+(\S+)", texto, re.M)
    assert m and m.group(1) != "root"
