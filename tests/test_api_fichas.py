"""Pruebas de la API mínima — circuito unidad/lote, revisión, seguridad."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from fastapi.testclient import TestClient

import api_app
import persistencia_fichas as pf
import triaje

TEXTO = ("La computadora de la recepción descargó un archivo desconocido "
         "y ahora el antivirus está bloqueado.")


@pytest.fixture()
def client(monkeypatch):
    # Hermético: DEMO_TOKEN del entorno (p. ej. .env) no debe alterar
    # los tests; los casos de token lo fijan explícitamente.
    monkeypatch.delenv("DEMO_TOKEN", raising=False)
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    with TestClient(api_app.crear_app(engine=eng)) as c:
        yield c, eng


class _RelojFijo(datetime):
    """Reloj congelado compatible con isinstance(fecha, datetime) (O2)."""
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 5, 0, 0, 0, tzinfo=timezone.utc)


def test_circuito_unidad_completo(client):
    c, eng = client
    r = c.post("/reportes", json={"texto": TEXTO})
    assert r.status_code == 201
    ficha = r.json()
    assert ficha["estado_revision"] == "pendiente de revisión humana"
    assert pf.existe_ficha(eng, ficha["id"])
    bandeja = c.get("/bandeja").json()
    assert [f["id"] for f in bandeja] == [ficha["id"]]
    r2 = c.patch(f"/fichas/{ficha['id']}/revision",
                 json={"observaciones_analista": "ok",
                       "agregar_relacion_humana": {"categoria": "R4"}})
    assert r2.status_code == 200
    servida = r2.json()
    assert servida["observaciones_analista"] == "ok"
    assert any(x["origen"] == "revision_humana"
               for x in servida["categorias_relacionadas"])


def test_duplicado_reloj_congelado(client, monkeypatch):
    c, _ = client
    monkeypatch.setattr(triaje, "datetime", _RelojFijo)
    assert c.post("/reportes", json={"texto": TEXTO}).status_code == 201
    assert c.post("/reportes", json={"texto": TEXTO}).status_code == 409


def test_entrada_invalida(client):
    c, _ = client
    assert c.post("/reportes", json={"texto": "  "}).status_code == 422
    assert c.post("/reportes", json={
        "texto": TEXTO, "campos": {"alcance": "galaxia"}}).status_code == 422
    assert c.post("/reportes", json={
        "texto": TEXTO, "campo_extra": 1}).status_code == 422


def test_lote_json_con_resultados_parciales(client):
    c, eng = client
    r = c.post("/reportes/lote", json={"reportes": [
        {"texto": TEXTO},
        {"texto": TEXTO},              # mismo texto + fecha del lote → dup
        {"texto": ""},                 # inválido
        {"texto": "x" * 5001},         # supera límite por ítem
        {"texto": "Otro incidente distinto del sistema de correo."},
    ]})
    assert r.status_code == 200
    res = r.json()
    assert res["creados"] == 2 and res["duplicados"] == 1
    assert len(res["rechazados"]) == 2
    assert res["lote_id"].startswith("LT-")
    fichas = pf.listar_fichas(eng)
    assert {f["lote_id"] for f in fichas} == {res["lote_id"]}


def test_lote_txt_multipart(client):
    c, _ = client
    txt = f"{TEXTO}\nOtro reporte por línea del archivo.\n\n"
    r = c.post("/reportes/lote",
               files={"archivo": ("reportes.txt", txt, "text/plain")})
    assert r.status_code == 200
    assert r.json()["creados"] == 2


def test_lote_errores_de_solicitud(client):
    c, eng = client
    # Content-Type no admitido
    r = c.post("/reportes/lote", content=b"hola",
               headers={"content-type": "text/plain"})
    assert r.status_code == 415
    # JSON mal formado → 400
    r = c.post("/reportes/lote", content=b"{roto",
               headers={"content-type": "application/json"})
    assert r.status_code == 400
    # 101 ítems → 413 antes de crear la fila de lote
    r = c.post("/reportes/lote", json={
        "reportes": [{"texto": f"reporte {i} del sistema."}
                     for i in range(101)]})
    assert r.status_code == 413
    assert pf.contar_lotes(eng) == 0
    # archivo > 100 KB → 413
    r = c.post("/reportes/lote",
               files={"archivo": ("x.txt", "x" * (101 * 1024),
                                  "text/plain")})
    assert r.status_code == 413


def test_lote_vacio_rechazado_d1(client):
    """D-1: un lote sin ítems ni rechazados no se persiste (422)."""
    c, eng = client
    # JSON con lista vacía
    r = c.post("/reportes/lote", json={"reportes": []})
    assert r.status_code == 422
    # archivo .txt vacío
    r = c.post("/reportes/lote",
               files={"archivo": ("vacio.txt", "", "text/plain")})
    assert r.status_code == 422
    # archivo .txt solo con líneas en blanco
    r = c.post("/reportes/lote",
               files={"archivo": ("blancos.txt", "\n \n\t\n",
                                  "text/plain")})
    assert r.status_code == 422
    assert pf.contar_lotes(eng) == 0


def test_lote_solo_rechazados_se_registra_n1(client):
    """N1 conservado: ítems recibidos pero todos inválidos sí
    registran el lote con sus rechazos."""
    c, eng = client
    r = c.post("/reportes/lote", json={"reportes": [
        {"texto": ""},
        {"campos": {"alcance": "galaxia"},
         "texto": "Este ítem falla la validación."},
    ]})
    assert r.status_code == 200
    res = r.json()
    assert res["creados"] == 0 and len(res["rechazados"]) == 2
    assert pf.contar_lotes(eng) == 1


def test_lote_multipart_requiere_extension_txt_d2(client):
    """D-2: la ruta multipart solo admite archivos .txt."""
    c, eng = client
    cuerpo = "linea de reporte valida.\n"
    for nombre in ("payload.exe", "imagen.png", "reporte",
                   "archivo.txt.json"):
        r = c.post("/reportes/lote",
                   files={"archivo": (nombre, cuerpo, "text/plain")})
        assert r.status_code == 422, nombre
    # sin nombre de archivo
    r = c.post("/reportes/lote",
               files={"archivo": (None, cuerpo)})
    assert r.status_code == 422
    # .TXT en mayúsculas se admite
    r = c.post("/reportes/lote",
               files={"archivo": ("REPORTES.TXT", cuerpo,
                                  "text/plain")})
    assert r.status_code == 200
    assert r.json()["creados"] == 1
    assert pf.contar_lotes(eng) == 1


def test_content_type_con_parametros(client):
    c, _ = client
    r = c.post("/reportes/lote",
               content=b'{"reportes": [{"texto": "%s"}]}' % TEXTO.encode(),
               headers={"content-type": "application/json; charset=utf-8"})
    assert r.status_code == 200


def test_lote_json_rechazados_reportan_linea_original(client):
    """N1: los rechazados informan la posición original, no la de la
    lista filtrada."""
    c, _ = client
    r = c.post("/reportes/lote", json={"reportes": [
        {"texto": TEXTO},                          # pos 1 → creado
        {"texto": ""},                             # pos 2 → inválido
        {"texto": "Otro incidente distinto."},     # pos 3 → creado
        {"texto": "x" * 5001},                     # pos 4 → >5.000
        {"campos": {"alcance": "galaxia"},
         "texto": "Este ítem falla la validación."},  # pos 5 → inválido
    ]})
    assert r.status_code == 200
    res = r.json()
    assert res["creados"] == 2
    # los de validación se registran al parsear (2, 5) y el de >5.000
    # al procesar (4): el orden de la lista es [2, 5, 4]
    assert [x["linea"] for x in res["rechazados"]] == [2, 5, 4]
    assert "5.000" in res["rechazados"][2]["motivo"]


def test_lote_txt_rechazados_reportan_linea_original(client):
    """N1: en .txt las líneas vacías se omiten pero no renumeran."""
    c, _ = client
    txt = (f"{TEXTO}\n"          # línea 1 → creado
           "\n"                   # línea 2 → vacía, se omite
           "Linea tres valida.\n"  # línea 3 → creado
           + "y" * 5001 + "\n")  # línea 4 → >5.000
    r = c.post("/reportes/lote",
               files={"archivo": ("r.txt", txt, "text/plain")})
    assert r.status_code == 200
    res = r.json()
    assert res["creados"] == 2
    assert res["rechazados"] == [
        {"linea": 4, "motivo": "supera 5.000 caracteres"}]


def test_preflight_cors_sin_token(monkeypatch):
    """C1/N2: el preflight OPTIONS lo resuelve el middleware CORS
    antes del control de token — funciona sin X-Demo-Token."""
    monkeypatch.setenv("CIBERTRIAJE_CORS_ORIGINS",
                       "http://localhost:8080")
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    with TestClient(api_app.crear_app(engine=eng)) as c:
        r = c.options("/reportes", headers={
            "Origin": "http://localhost:8080",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "X-Demo-Token,Content-Type"})
        assert r.status_code == 200
        assert r.headers["access-control-allow-origin"] == \
            "http://localhost:8080"
        assert "POST" in r.headers["access-control-allow-methods"]
        # origen no permitido → el middleware rechaza el preflight
        r2 = c.options("/reportes", headers={
            "Origin": "http://origen-ajeno.example",
            "Access-Control-Request-Method": "POST"})
        assert r2.status_code == 400
        assert "access-control-allow-origin" not in r2.headers


def test_revision_errores(client):
    c, _ = client
    assert c.patch("/fichas/REP-inexistente/revision",
                   json={"observaciones_analista": "x"}).status_code == 404
    c.post("/reportes", json={"texto": TEXTO})
    fid = pf.listar_fichas(client[1])[0]["id"]
    assert c.patch(f"/fichas/{fid}/revision",
                   json={"agregar_relacion_humana": {"categoria": "R9"}}
                   ).status_code == 422
    assert c.patch(f"/fichas/{fid}/revision",
                   json={"categoria": "R4"}).status_code == 422


def test_salud_sin_token(client):
    c, _ = client
    r = c.get("/salud")
    assert r.status_code == 200 and r.json()["estado"] == "ok"


def test_web_dir_ausente_da_404(tmp_path, monkeypatch):
    # B2: web/ inexistente → no se monta StaticFiles, "/" → 404
    monkeypatch.setattr(api_app, "WEB_DIR",
                        tmp_path / "web-inexistente")
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    with TestClient(api_app.crear_app(engine=eng)) as c:
        assert c.get("/").status_code == 404


def test_web_dir_vacio_da_404(tmp_path, monkeypatch):
    # B2: web/ existe pero vacío (montado por compose sin build)
    # → StaticFiles montado sin index.html → "/" → 404 igual.
    web = tmp_path / "web"
    web.mkdir()
    monkeypatch.setattr(api_app, "WEB_DIR", web)
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    with TestClient(api_app.crear_app(engine=eng)) as c:
        assert c.get("/").status_code == 404


def test_token_protege_api_pero_no_salud(client, monkeypatch):
    c, _ = client
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    assert c.post("/reportes", json={"texto": TEXTO}).status_code == 401
    assert c.get("/bandeja").status_code == 401
    assert c.post("/reportes", json={"texto": TEXTO},
                  headers={"X-Demo-Token": "malo"}).status_code == 401
    assert c.post("/reportes", json={"texto": TEXTO},
                  headers={"X-Demo-Token": "secreto"}).status_code == 201
    # /salud exenta (C1)
    assert c.get("/salud").status_code == 200


def test_index_no_instala_cookie_y_cookie_no_autentica(tmp_path, monkeypatch):
    # La única credencial aceptada es el encabezado X-Demo-Token
    # (D4): servir "/" no instala cookies y la cookie cibertriaje_ui,
    # cualquiera sea su valor, no autentica ningún endpoint protegido.
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<html>ui</html>", encoding="utf-8")
    monkeypatch.setattr(api_app, "WEB_DIR", web)
    monkeypatch.setenv("DEMO_TOKEN", "secreto")
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    with TestClient(api_app.crear_app(engine=eng)) as c:
        r = c.get("/")
        assert r.status_code == 200
        assert "set-cookie" not in r.headers
        r = c.get("/index.html")
        assert r.status_code == 200
        assert "set-cookie" not in r.headers
        for metodo, url in (("GET", "/bandeja"), ("POST", "/reportes"),
                            ("POST", "/reportes/lote"),
                            ("PATCH", "/fichas/x/revision")):
            assert c.request(metodo, url, cookies={
                "cibertriaje_ui": "cualquier-valor"}).status_code == 401
        # el encabezado sigue siendo la credencial válida
        assert c.get("/bandeja",
                     headers={"X-Demo-Token": "secreto"}).status_code == 200


def test_sin_demo_token_no_se_instala_cookie(tmp_path, monkeypatch):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<html>ui</html>", encoding="utf-8")
    monkeypatch.setattr(api_app, "WEB_DIR", web)
    monkeypatch.delenv("DEMO_TOKEN", raising=False)
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    with TestClient(api_app.crear_app(engine=eng)) as c:
        r = c.get("/")
        assert r.status_code == 200
        assert "set-cookie" not in r.headers
        assert c.get("/bandeja").status_code == 200  # loopback sin token


def test_guard_seguridad(monkeypatch):
    monkeypatch.setenv("API_BIND", "0.0.0.0")
    monkeypatch.delenv("DEMO_TOKEN", raising=False)
    with pytest.raises(RuntimeError):
        api_app.verificar_seguridad()
    monkeypatch.setenv("DEMO_TOKEN",
                       "token-largo-aleatorio-de-32-caracteres")
    api_app.verificar_seguridad()
    monkeypatch.setenv("API_BIND", "127.0.0.1")
    monkeypatch.delenv("DEMO_TOKEN", raising=False)
    api_app.verificar_seguridad()
