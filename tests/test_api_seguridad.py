"""Endurecimiento de la API — R6 (token obligatorio en producción) y R7
(rate limiting, /docs fuera de producción, configuración de despliegue).

Casos R6 del alcance aprobado:
- producción + token vacío → arranque rechazado (cualquier API_BIND)
- producción + token válido → arranque permitido
- producción + API_BIND no loopback → arranque rechazado
- request sin token → 401; token incorrecto → 401; válido → 200
- producción + DEMO_TOKEN vacío a nivel request → 401, nunca abierto
- desarrollo local: comportamiento conservado
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from fastapi import Request
from fastapi.testclient import TestClient

import api_app
import persistencia_fichas as pf


@pytest.fixture(autouse=True)
def _entorno_limpio(monkeypatch):
    """Hermético: ni DEMO_TOKEN ni CIBERTRIAJE_ENV ni API_BIND ni
    FORWARDED_ALLOW_IPS del entorno deben alterar los tests — cada
    caso los fija explícitamente."""
    monkeypatch.delenv("DEMO_TOKEN", raising=False)
    monkeypatch.delenv("CIBERTRIAJE_ENV", raising=False)
    monkeypatch.delenv("API_BIND", raising=False)
    monkeypatch.delenv("FORWARDED_ALLOW_IPS", raising=False)
    api_app._ips_no_confirmadas_avisadas.clear()


def _client(monkeypatch):
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    return TestClient(api_app.crear_app(engine=eng))


# --------------------------------------------------------------------- R6

def test_produccion_sin_token_rechaza_arranque(monkeypatch):
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    with pytest.raises(RuntimeError, match="DEMO_TOKEN"):
        api_app.verificar_seguridad()


def test_produccion_loopback_sin_token_rechaza_arranque(monkeypatch):
    """El defecto de la auditoría: detrás del proxy API_BIND es loopback
    y el guard de LAN solo no bastaba — en producción igual se exige."""
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("API_BIND", "127.0.0.1")
    with pytest.raises(RuntimeError, match="DEMO_TOKEN"):
        api_app.verificar_seguridad()


TOKEN_32 = "token-largo-aleatorio-de-32-caracteres"


def test_produccion_con_token_arranca(monkeypatch):
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("API_BIND", "127.0.0.1")
    monkeypatch.setenv("DEMO_TOKEN", TOKEN_32)
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "172.30.0.0/24")
    api_app.verificar_seguridad()


def test_produccion_bind_externo_rechazado(monkeypatch):
    """La entrada pública es el proxy; la API nunca publica 8000."""
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("API_BIND", "0.0.0.0")
    monkeypatch.setenv("DEMO_TOKEN", TOKEN_32)
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "172.30.0.0/24")
    with pytest.raises(RuntimeError, match="loopback"):
        api_app.verificar_seguridad()


# ------------------------------------------------- O1: longitud mínima y XFF

def test_lan_token_corto_rechazado(monkeypatch):
    """O1: en red local (bind no loopback) DEMO_TOKEN exige >=32."""
    monkeypatch.setenv("API_BIND", "0.0.0.0")
    monkeypatch.setenv("DEMO_TOKEN", "corto")
    with pytest.raises(RuntimeError, match="32"):
        api_app.verificar_seguridad()


def test_produccion_token_corto_rechazado(monkeypatch):
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("API_BIND", "127.0.0.1")
    monkeypatch.setenv("DEMO_TOKEN", "corto")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "172.30.0.0/24")
    with pytest.raises(RuntimeError, match="32"):
        api_app.verificar_seguridad()


def test_loopback_token_corto_no_bloquea(monkeypatch):
    """Desarrollo local aislado conservado: loopback + token corto
    no se rechaza (el guard de longitud apunta a redes expuestas)."""
    monkeypatch.setenv("API_BIND", "127.0.0.1")
    monkeypatch.setenv("DEMO_TOKEN", "corto")
    api_app.verificar_seguridad()


def test_forwarded_allow_ips_comodin_rechazado(monkeypatch):
    """FORWARDED_ALLOW_IPS=* confiaría XFF de cualquier cliente."""
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "*")
    with pytest.raises(RuntimeError, match="FORWARDED_ALLOW_IPS"):
        api_app.verificar_seguridad()


# ----------------------------------------------- B: validación de redes proxy

@pytest.mark.parametrize("fwd", [
    "*",                      # confía en todos
    "127.0.0.1,*",            # comodín mezclado con entradas válidas
    "0.0.0.0/0",              # todo IPv4
    "::/0",                   # todo IPv6
    "0.0.0.0/1",
    "10.0.0.0/8",             # más amplio que /16
    "192.168.0.0/15",
    "2001:db8::/32",          # más amplio que /64
    "texto-no-ip",            # entrada inválida
    "caddy",                  # hostname: uvicorn lo acepta literal pero
                            # jamás coincide con un par IP — config muerta
    "256.1.1.1",
    "192.168.1.1/33",
    "172.30.0.1/24",          # bits de host activos (strict=True)
    "10.0.0.7/16",
])
def test_forwarded_allow_ips_invalidos_rechazados(monkeypatch, fwd):
    """B: una configuración inválida aborta el arranque — nunca se
    degrada silenciosamente a 'no confiar en nadie' ni a 'todos'."""
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", fwd)
    with pytest.raises(RuntimeError, match="FORWARDED_ALLOW_IPS"):
        api_app.verificar_seguridad()


@pytest.mark.parametrize("fwd", [
    "127.0.0.1",
    "127.0.0.1,::1",
    "172.30.0.0/24",
    "10.0.0.0/16",
    "172.30.0.5,172.30.0.0/24",
    "fd00::/64",
])
def test_forwarded_allow_ips_validos_aceptados(monkeypatch, fwd):
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", fwd)
    api_app.verificar_seguridad()
    assert api_app._redes_proxy_confiables()  # parsea sin excepción


# ------------------------------ C: producción exige la lista de proxies

def test_produccion_sin_forwarded_rechaza_arranque(monkeypatch):
    """C: sin FORWARDED_ALLOW_IPS explícito la IP real nunca se
    conoce — la API vería a Caddy como único visitante y el bloqueo
    estricto castigaría a todos. Falta la lista → no arranca."""
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("API_BIND", "127.0.0.1")
    monkeypatch.setenv("DEMO_TOKEN", TOKEN_32)
    with pytest.raises(RuntimeError, match="FORWARDED_ALLOW_IPS"):
        api_app.verificar_seguridad()


def test_produccion_forwarded_vacio_rechaza_arranque(monkeypatch):
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("API_BIND", "127.0.0.1")
    monkeypatch.setenv("DEMO_TOKEN", TOKEN_32)
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "   ")
    with pytest.raises(RuntimeError, match="FORWARDED_ALLOW_IPS"):
        api_app.verificar_seguridad()


def test_produccion_forwarded_invalido_rechaza_arranque(monkeypatch):
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("API_BIND", "127.0.0.1")
    monkeypatch.setenv("DEMO_TOKEN", TOKEN_32)
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "0.0.0.0/0")
    with pytest.raises(RuntimeError, match="FORWARDED_ALLOW_IPS"):
        api_app.verificar_seguridad()


def test_request_sin_token_401(monkeypatch):
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    with _client(monkeypatch) as c:
        assert c.get("/bandeja").status_code == 401


def test_request_token_incorrecto_401(monkeypatch):
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    with _client(monkeypatch) as c:
        r = c.get("/bandeja", headers={"X-Demo-Token": "incorrecto"})
        assert r.status_code == 401


def test_request_token_valido_200(monkeypatch):
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    with _client(monkeypatch) as c:
        r = c.get("/bandeja", headers={"X-Demo-Token": "secreto"})
        assert r.status_code == 200


def test_salud_reporta_auth_requerida(monkeypatch):
    """/salud (exento) informa si la API exige token: la UI lo sondea
    para pedir la credencial ANTES de cualquier consulta protegida."""
    with _client(monkeypatch) as c:
        monkeypatch.setenv("DEMO_TOKEN", "secreto")
        assert c.get("/salud").json()["auth_requerida"] is True
        monkeypatch.delenv("DEMO_TOKEN")
        assert c.get("/salud").json()["auth_requerida"] is False


def test_produccion_token_vacio_request_401(monkeypatch):
    """Defensa en profundidad: si la app se creara igual (sin pasar por
    el guard), producción + token vacío responde 401, nunca abierto."""
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    with _client(monkeypatch) as c:
        assert c.get("/bandeja").status_code == 401


def test_desarrollo_loopback_sin_token_abierto(monkeypatch):
    """Desarrollo local conservado: loopback sin token → acceso."""
    with _client(monkeypatch) as c:
        assert c.get("/bandeja").status_code == 200


def test_desarrollo_lan_sin_token_rechaza_arranque(monkeypatch):
    monkeypatch.setenv("API_BIND", "0.0.0.0")
    with pytest.raises(RuntimeError):
        api_app.verificar_seguridad()


# --------------------------------------------------------------------- R7

def test_docs_fuera_de_produccion(monkeypatch):
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    with _client(monkeypatch) as c:
        assert c.get("/docs").status_code == 404
        assert c.get("/redoc").status_code == 404
        assert c.get("/openapi.json").status_code == 404


def test_docs_disponibles_en_desarrollo(monkeypatch):
    with _client(monkeypatch) as c:
        assert c.get("/docs").status_code == 200
        assert c.get("/openapi.json").status_code == 200


def test_rate_limit_intentos_fallidos(monkeypatch):
    """Más de MAX_INTENTOS_TOKEN fallos seguidos → 429 para el token
    incorrecto; el token VÁLIDO siempre pasa (I-4): una IP saturada no
    puede bloquear a quienes sí tienen la credencial."""
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    with _client(monkeypatch) as c:
        for _ in range(api_app.MAX_INTENTOS_TOKEN):
            r = c.get("/bandeja", headers={"X-Demo-Token": "incorrecto"})
            assert r.status_code == 401
        r = c.get("/bandeja", headers={"X-Demo-Token": "incorrecto"})
        assert r.status_code == 429
        r = c.get("/bandeja", headers={"X-Demo-Token": "secreto"})
        assert r.status_code == 200


def test_sin_token_no_alimenta_limitador(monkeypatch):
    """Requests sin credenciales son sondeos, no intentos de adivinar:
    ninguna cantidad de 401 sin token produce un 429 ni degrada al
    usuario que después ingresa el token correcto."""
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    with _client(monkeypatch) as c:
        for _ in range(api_app.MAX_INTENTOS_TOKEN * 3):
            assert c.get("/bandeja").status_code == 401
        # nunca hubo un solo intento con token → nada que limitar
        assert c.get("/bandeja").status_code == 401
        # y el token válido funciona de inmediato
        r = c.get("/bandeja", headers={"X-Demo-Token": "secreto"})
        assert r.status_code == 200


def test_ip_compartida_gateway_no_bloquea_legitimos(monkeypatch):
    """Detrás del gateway de Docker todos los clientes comparten la IP
    de origen: un dispositivo que satura el limitador no puede impedir
    el acceso de otro con el token correcto (I-4)."""
    from fastapi import HTTPException

    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    api_app.crear_app()  # reinicia el contador de intentos
    atacante = _request_falsa("172.18.0.1", "incorrecto")
    for _ in range(api_app.MAX_INTENTOS_TOKEN):
        with pytest.raises(HTTPException) as exc:
            api_app.verificar_token(atacante)
        assert exc.value.status_code == 401
    with pytest.raises(HTTPException) as exc:
        api_app.verificar_token(atacante)
    assert exc.value.status_code == 429
    # misma IP (gateway compartido), token válido → pasa igual
    api_app.verificar_token(_request_falsa("172.18.0.1", "secreto"))
    # sin token sigue recibiendo 401 informativo, no 429
    with pytest.raises(HTTPException) as exc:
        api_app.verificar_token(_request_falsa("172.18.0.1"))
    assert exc.value.status_code == 401


def _request_falsa(ip: str, token: str | None = None) -> Request:
    """Request con la IP de origen que Uvicorn resolvió tras Caddy."""
    headers = []
    if token is not None:
        headers.append((b"x-demo-token", token.encode()))
    return Request({"type": "http", "method": "GET", "path": "/bandeja",
                    "headers": headers, "client": (ip, 443)})


# --------------------------------- O1: bloqueo estricto solo en producción

def _saturar(ip: str, token: str = "incorrecto") -> None:
    """Llena la ventana del limitador con credenciales incorrectas."""
    for _ in range(api_app.MAX_INTENTOS_TOKEN):
        api_app._registrar_intento_fallido(ip)


def test_produccion_ip_real_bloqueo_estricto(monkeypatch):
    """O1/producción: con IP real confirmada (XFF confiable y cliente
    resuelto como IP GLOBAL fuera de la lista de proxies), ni el
    token válido pasa desde una IP bloqueada durante la ventana."""
    from fastapi import HTTPException

    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "10.0.0.0/24")
    api_app.crear_app()  # reinicia el contador
    _saturar("8.8.8.8")
    assert api_app._ip_bloqueada("8.8.8.8")
    # 8.8.8.8 es global y no pertenece a la lista de proxies → real
    with pytest.raises(HTTPException) as exc:
        api_app.verificar_token(_request_falsa("8.8.8.8", "secreto"))
    assert exc.value.status_code == 429
    # otra IP real con el mismo token: no hereda el bloqueo
    api_app.verificar_token(_request_falsa("1.1.1.1", "secreto"))


def test_produccion_ip_proxy_no_confirmada_modo_permisivo(monkeypatch):
    """O1/producción: si la IP resuelta ES la del proxy (el XFF no
    venía o no se aplicó), la IP real no está confirmada — un bloqueo
    estricto castigaría a todos; se conserva el modo permisivo."""
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "10.0.0.0/24")
    api_app.crear_app()
    _saturar("10.0.0.2")  # "IP" vista = la del propio proxy
    assert api_app._ip_bloqueada("10.0.0.2")
    # IP no confirmada → el token válido sigue pasando
    api_app.verificar_token(_request_falsa("10.0.0.2", "secreto"))


def test_desarrollo_sin_produccion_nunca_estricto(monkeypatch):
    """Fuera de producción el bloqueo estricto nunca se aplica,
    aunque la IP parezca real."""
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "10.0.0.0/24")
    api_app.crear_app()
    _saturar("203.0.113.9")
    api_app.verificar_token(_request_falsa("203.0.113.9", "secreto"))


def test_ip_real_confirmada_helper(monkeypatch):
    """La confirmación exige que el cliente resuelto sea una IP
    GLOBAL y quede FUERA de la lista de proxies confiables (C):
    una IP privada o igual a la del proxy significa que XFF no se
    aplicó — tratarla como real bloquearía colectivamente."""
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "10.0.0.0/24")
    assert api_app._ip_real_confirmada(_request_falsa("8.8.8.8"))
    # la IP del proxy (dentro de la lista) no es la del visitante
    assert not api_app._ip_real_confirmada(_request_falsa("10.0.0.2"))
    # privada fuera de la lista: no global → no confirmada
    assert not api_app._ip_real_confirmada(_request_falsa("172.20.0.9"))
    # rangos de documentación no son globales
    assert not api_app._ip_real_confirmada(_request_falsa("203.0.113.9"))
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "127.0.0.1")
    assert not api_app._ip_real_confirmada(_request_falsa("127.0.0.1"))


def test_aviso_ip_no_confirmada_solo_sin_confirmar(monkeypatch):
    """El aviso de degradación se emite ÚNICAMENTE cuando la IP no
    está confirmada — una IP global confirmada no genera ruido y la
    autenticación no cambia."""
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "10.0.0.0/24")
    api_app.crear_app()
    # IP global confirmada: pasa sin avisar
    api_app.verificar_token(_request_falsa("8.8.8.8", "secreto"))
    assert "8.8.8.8" not in api_app._ips_no_confirmadas_avisadas
    # IP no confirmada (la del proxy): pasa, pero deja aviso
    api_app.verificar_token(_request_falsa("10.0.0.2", "secreto"))
    assert "10.0.0.2" in api_app._ips_no_confirmadas_avisadas


def test_produccion_ip_privada_no_confirmada_modo_permisivo(monkeypatch):
    """C: si la cadena Caddy→API está rota y la IP resuelta es la del
    proxy u otra interna, el bloqueo estricto no se aplica sobre esa
    dirección — bloquearla castigaría a TODOS los visitantes."""
    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "10.0.0.0/24")
    api_app.crear_app()
    # saturación sobre una IP privada resuelta (proxy o interna)
    _saturar("172.30.0.2")
    assert api_app._ip_bloqueada("172.30.0.2")
    # el token válido sigue pasando: no hay bloqueo colectivo
    api_app.verificar_token(_request_falsa("172.30.0.2", "secreto"))


def test_cadena_proxy_headers_middleware(monkeypatch):
    """C/I-2 — la cadena real: uvicorn.middleware.ProxyHeadersMiddleware
    aplica XFF solo si el PAR es confiable; la API confirma la IP
    resultante antes del bloqueo estricto.

    TestClient presenta el par como "testclient"; el middleware lo
    declara confiable junto a la subred del proxy, igual que
    FORWARDED_ALLOW_IPS en producción.
    """
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

    monkeypatch.setenv("CIBERTRIAJE_ENV", "produccion")
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "10.0.0.0/24")
    api_app.crear_app()  # reinicia el contador
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    app = ProxyHeadersMiddleware(
        api_app.crear_app(engine=eng),
        trusted_hosts=["testclient", "10.0.0.0/24"])
    with TestClient(app) as c:
        xff_a = {"x-forwarded-for": "8.8.8.8"}
        xff_b = {"x-forwarded-for": "1.1.1.1"}
        # visitante A satura su propia ventana con tokens malos
        for _ in range(api_app.MAX_INTENTOS_TOKEN):
            r = c.get("/bandeja", headers={**xff_a,
                                           "X-Demo-Token": "incorrecto"})
            assert r.status_code == 401
        # el mismo visitante con token válido: bloqueo ESTRICTO → 429
        r = c.get("/bandeja", headers={**xff_a, "X-Demo-Token": "secreto"})
        assert r.status_code == 429
        # visitante B (XFF distinto) no hereda el bloqueo
        r = c.get("/bandeja", headers={**xff_b, "X-Demo-Token": "secreto"})
        assert r.status_code == 200
        # par confiable SIN XFF: el cliente resuelto queda sin
        # confirmar → modo permisivo, no bloqueo colectivo
        r = c.get("/bandeja", headers={"X-Demo-Token": "secreto"})
        assert r.status_code == 200


def test_rate_limit_aislado_por_ip(monkeypatch):
    """I-2: el bloqueo es por IP de origen — 10 fallos de una IP no
    bloquean a quienes entran desde otra (docentes en otra red)."""
    from fastapi import HTTPException

    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    api_app.crear_app()  # reinicia el contenedor de intentos
    atacante = _request_falsa("203.0.113.9", "incorrecto")
    for _ in range(api_app.MAX_INTENTOS_TOKEN):
        with pytest.raises(HTTPException) as exc:
            api_app.verificar_token(atacante)
        assert exc.value.status_code == 401
    with pytest.raises(HTTPException) as exc:
        api_app.verificar_token(atacante)
    assert exc.value.status_code == 429
    # otra IP con token válido: ni bloqueada ni rechazada
    api_app.verificar_token(_request_falsa("192.0.2.7", "secreto"))


def test_ip_bloqueada_y_ventana(monkeypatch):
    """La ventana deslizante expira: intentos viejos no cuentan."""
    api_app.crear_app()
    api_app._registrar_intento_fallido("203.0.113.9")
    assert api_app._intentos_token["203.0.113.9"] == [
        api_app._intentos_token["203.0.113.9"][0]]
    assert not api_app._ip_bloqueada("203.0.113.9")
    ventana = api_app._intentos_token["203.0.113.9"]
    import time as _t
    ventana[0] = _t.monotonic() - (api_app.VENTANA_INTENTOS_SEG + 1)
    assert not api_app._ip_bloqueada("203.0.113.9")


# -------------------------------------------- configuración de despliegue

RAIZ = Path(__file__).resolve().parent.parent


def test_compose_oci_api_sin_puertos_publicos():
    """R7: la API no publica el 8000; Caddy es la única entrada."""
    import yaml
    conf = yaml.safe_load(
        (RAIZ / "deploy" / "docker-compose.oci.yml").read_text(
            encoding="utf-8"))
    assert "ports" not in conf["services"]["api"]
    assert "ports" not in conf["services"]["postgres"]
    puertos = conf["services"]["caddy"]["ports"]
    assert "80:80" in puertos and "443:443" in puertos


def test_compose_oci_forja_entorno_produccion():
    import yaml
    conf = yaml.safe_load(
        (RAIZ / "deploy" / "docker-compose.oci.yml").read_text(
            encoding="utf-8"))
    env = conf["services"]["api"]["environment"]
    assert env["CIBERTRIAJE_ENV"] == "produccion"
    assert env["API_BIND"] == "127.0.0.1"
    assert env["DEMO_TOKEN"].startswith("${DEMO_TOKEN:?")


def test_caddy_recibe_domain_obligatorio():
    """B1: DOMAIN viaja al contenedor Caddy con sintaxis obligatoria."""
    import yaml
    conf = yaml.safe_load(
        (RAIZ / "deploy" / "docker-compose.oci.yml").read_text(
            encoding="utf-8"))
    domain = conf["services"]["caddy"]["environment"]["DOMAIN"]
    assert domain.startswith("${DOMAIN:?")
    # el Caddyfile lo consume como {$DOMAIN}
    caddyfile = (RAIZ / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    assert "{$DOMAIN}" in caddyfile


def test_forwarded_allow_ips_acotado_a_subred_caddy():
    """I-2: la API confía X-Forwarded-For solo de la subred de Docker —
    coincide con la subred declarada en networks."""
    import yaml
    conf = yaml.safe_load(
        (RAIZ / "deploy" / "docker-compose.oci.yml").read_text(
            encoding="utf-8"))
    fwd = conf["services"]["api"]["environment"]["FORWARDED_ALLOW_IPS"]
    assert fwd != "*" and "DOCKER_SUBNET" in fwd
    subnet = conf["networks"]["interna"]["ipam"]["config"][0]["subnet"]
    assert "DOCKER_SUBNET" in subnet
    for svc in ("postgres", "api", "caddy"):
        assert "interna" in conf["services"][svc]["networks"]


def test_gitignore_plantilla_oci_versionable_secretos_fuera():
    """I-1: la plantilla de ejemplo se versiona; los .env reales no."""
    import subprocess
    def ignorado(ruta):
        return subprocess.run(
            ["git", "check-ignore", "-q", ruta], cwd=RAIZ).returncode == 0
    assert not ignorado("deploy/.env.oci.example")
    assert ignorado("deploy/.env")
    assert ignorado(".env")


def test_readme_orden_restauracion():
    """I-3: postgres y el restore van ANTES de levantar api+caddy —
    la API no crea tablas que choquen con el dump."""
    readme = (RAIZ / "deploy" / "README.md").read_text(encoding="utf-8")
    i_pg = readme.index("up -d postgres")
    i_restore = readme.index("--no-owner --no-privileges")
    i_api = readme.index("up -d --build api caddy")
    assert i_pg < i_restore < i_api


def test_env_examples_sin_secretos_ni_defaults_peligrosos():
    """Los ejemplos no llevan secretos reales y la plantilla OCI apunta
    a la base demo, nunca a `cibertriaje` (I1)."""
    ejemplo = (RAIZ / ".env.example").read_text(encoding="utf-8")
    oci = (RAIZ / "deploy" / ".env.oci.example").read_text(encoding="utf-8")
    assert "PGDATABASE=cibertriaje_demo" in oci
    assert "PGDATABASE=cibertriaje\n" not in oci
    assert "DEMO_TOKEN=\n" in oci  # vacío: lo genera el operador
    for plantilla in (ejemplo, oci):
        assert "cambiar" in plantilla or "generar" in plantilla
