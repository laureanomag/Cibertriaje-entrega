"""Validación de `construir_payload` del generador QR de acceso docente.

El QR codifica ÚNICAMENTE el enlace: HTTPS por defecto, HTTP solo con
--permitir-http; nunca credenciales, token, parámetros ni fragmentos.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "scripts"))

from generar_qr_acceso import construir_payload


# ------------------------------------------------------------------ válidas

@pytest.mark.parametrize("url,esperado", [
    ("https://cibertriaje.example.org", "https://cibertriaje.example.org"),
    ("https://cibertriaje.example.org/", "https://cibertriaje.example.org"),
    # esquema en mayúsculas se acepta y se normaliza a minúsculas
    ("HTTPS://cibertriaje.example.org", "https://cibertriaje.example.org"),
    ("HtTpS://cibertriaje.example.org", "https://cibertriaje.example.org"),
    # sin esquema se asume HTTPS
    ("cibertriaje.example.org", "https://cibertriaje.example.org"),
    # puerto y path legítimos se conservan
    ("https://demo.ejemplo.org:8443/app",
     "https://demo.ejemplo.org:8443/app"),
    ("https://192.168.1.50:8000", "https://192.168.1.50:8000"),
])
def test_url_valida(url, esperado):
    assert construir_payload(url) == esperado


def test_http_solo_con_flag():
    url = "http://192.168.1.50:8000"
    with pytest.raises(ValueError):
        construir_payload(url)
    assert construir_payload(url, permitir_http=True) == url


def test_http_con_flag_normaliza_esquema():
    assert construir_payload(
        "HTTP://192.168.1.50:8000", permitir_http=True
    ) == "http://192.168.1.50:8000"


# ----------------------------------------------------------------- inválidas

@pytest.mark.parametrize("url", [
    # otros esquemas — nunca
    "ftp://demo.ejemplo.org",
    "file:///etc/passwd",
    "javascript:alert(1)",
    "data:text/html;base64,AAAA",
    "intent://demo",
])
def test_esquemas_no_admitidos(url):
    with pytest.raises(ValueError):
        construir_payload(url)


@pytest.mark.parametrize("url", [
    "https://usuario@demo.ejemplo.org",
    "https://usuario:clave@demo.ejemplo.org",
    "http://token:valor@192.168.1.50:8000",
])
def test_credenciales_en_url_rechazadas(url):
    with pytest.raises(ValueError):
        construir_payload(url, permitir_http=True)


@pytest.mark.parametrize("url", [
    # parámetros de consulta: el token nunca viaja en el enlace
    "https://demo.ejemplo.org?token=abc123",
    "https://demo.ejemplo.org/?x=1",
    "http://192.168.1.50:8000?clave=x",
])
def test_query_params_rechazados(url):
    with pytest.raises(ValueError):
        construir_payload(url, permitir_http=True)


@pytest.mark.parametrize("url", [
    "https://demo.ejemplo.org#seccion",
    "https://demo.ejemplo.org/app#token=x",
])
def test_fragmentos_rechazados(url):
    with pytest.raises(ValueError):
        construir_payload(url)


@pytest.mark.parametrize("url", [
    "",
    "   ",
    "https://",
    "https://:443",
    "https://demo.ejemplo.org:no-es-puerto",
])
def test_urls_malformadas(url):
    with pytest.raises(ValueError):
        construir_payload(url)


# ------------------------------------------------- D: casos de la auditoría

@pytest.mark.parametrize("url", [
    "https://demo.ejemplo.org:0",        # puerto 0 prohibido
    "https://demo.ejemplo.org:65536",    # fuera de rango
    "https://demo.ejemplo.org:99999",
    "https://demo.ejemplo.org:-1",
    "http://192.168.1.50:0",
])
def test_puertos_fuera_de_rango(url):
    """D: solo puertos 1-65535; el 0 se rechaza explícitamente."""
    with pytest.raises(ValueError):
        construir_payload(url, permitir_http=True)


@pytest.mark.parametrize("url", [
    "https://demo .ejemplo.org",         # espacio en el hostname
    "https://demo.ejem plo.org",
    "https://demo .org:8000",
    "https://demo..ejemplo.org",         # etiqueta vacía
    "https://-demo.ejemplo.org",         # guion al inicio de etiqueta
    "https://demo-.ejemplo.org",         # guion al final de etiqueta
    "https://demo_.ejemplo.org",         # guion bajo no es DNS válido
    "https://demo%20.ejemplo.org",       # % no es carácter de hostname
])
def test_hostname_invalido(url):
    with pytest.raises(ValueError):
        construir_payload(url)


@pytest.mark.parametrize("url", [
    "https:\\demo.ejemplo.org",          # \ se normaliza a // en browsers
    "https://\\demo.ejemplo.org",
    "https://demo.ejemplo.org\\evil.com",
    "https://demo.ejemplo.org/ruta\\evil",
    "http:\\192.168.1.50:8000",
])
def test_barras_invertidas_rechazadas(url):
    with pytest.raises(ValueError):
        construir_payload(url, permitir_http=True)


@pytest.mark.parametrize("url", [
    "https://demo .\nejemplo.org",
    "https://demo.\tejemplo.org",
])
def test_espacios_y_controles_rechazados(url):
    with pytest.raises(ValueError):
        construir_payload(url)


@pytest.mark.parametrize("url,esperado", [
    ("https://demo.ejemplo.org:443", "https://demo.ejemplo.org:443"),
    ("https://demo.ejemplo.org:65535", "https://demo.ejemplo.org:65535"),
    ("https://sub.dominio-largo.duckdns.org",
     "https://sub.dominio-largo.duckdns.org"),
    ("https://[::1]", "https://[::1]"),
    ("https://192.168.1.50:8000", "https://192.168.1.50:8000"),
])
def test_normalizacion_https_preservada(url, esperado):
    """D: las URLs HTTPS válidas siguen normalizando igual."""
    assert construir_payload(url) == esperado
