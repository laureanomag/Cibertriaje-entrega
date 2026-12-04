"""API HTTP mínima de Cibertriaje — Plan técnico v3.

Expone el circuito del MVP sobre la lógica vigente (``triaje``,
``inferencia``, ``priorizacion``, ``relaciones`` — sin modificarlas) y
persiste fichas en PostgreSQL vía ``persistencia_fichas``.

Endpoints (5):
    POST   /reportes              ingreso por unidad
    POST   /reportes/lote         ingreso por lote (JSON o archivo .txt)
    GET    /bandeja               cola ordenada (docs/02 §9.3.5)
    PATCH  /fichas/{id}/revision  revisión humana (campos mutables)
    GET    /salud                 healthcheck (exenta de token)

Ejecución controlada (único modo permitido):
    python -m api_app
Lee ``API_BIND`` (default ``127.0.0.1``) y ``API_PORT`` para el bind;
dentro de Docker (``CIBERTRIAJE_DOCKER=1``) el bind interno es siempre
``0.0.0.0:8000`` y ``API_BIND``/``API_PORT`` describen solo la
publicación del host. Fuera de loopback exige ``DEMO_TOKEN`` o no
arranca. ``CIBERTRIAJE_ENV`` =``produccion`` endurece el arranque
(R6/R7, ver ``verificar_seguridad``).
"""

from __future__ import annotations

import hmac
import ipaddress
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.exc import IntegrityError

import persistencia_fichas as pf
import triaje
from generador_sinteticos import CATEGORIAS
from priorizacion import VALORES_CON_DESCONOCIDO

# ----------------------------------------------------------------- constantes

LOOPBACKS = {"127.0.0.1", "localhost", "::1"}
MAX_ITEMS_LOTE = 100
MAX_CARACTERES_REPORTE = 5_000
MAX_BYTES_ARCHIVO = 100 * 1024
WEB_DIR = Path(__file__).resolve().parent.parent / "web"

# Límite de intentos con token INCORRECTO por IP (ventana deslizante).
# Comportamiento por entorno (I-4):
# - Red local / desarrollo: las requests sin credencial no se cuentan
#   y el token válido SIEMPRE pasa — detrás del gateway de Docker los
#   clientes comparten la IP de origen y un dispositivo no puede
#   bloquear a los demás.
# - Producción (CIBERTRIAJE_ENV=produccion) con IP real confirmada
#   (X-Forwarded-For confiable solo desde FORWARDED_ALLOW_IPS, I-2):
#   bloqueo ESTRICTO — durante la ventana ni el token correcto pasa
#   desde la IP bloqueada. Si la IP real no está confirmada (el origen
#   es el propio proxy), el modo estricto se desactiva para no castigar
#   a todos los visitantes por la IP compartida.
MAX_INTENTOS_TOKEN = 10
VENTANA_INTENTOS_SEG = 60
_intentos_token: dict[str, list[float]] = {}

# DEMO_TOKEN: longitud mínima exigida en red local y producción (O1).
# En desarrollo local aislado (loopback) el token es opcional.
MIN_LONGITUD_TOKEN = 32

# Prefijos mínimos admitidos en FORWARDED_ALLOW_IPS (B): la lista debe
# nombrar solo la subred del proxy. Rangos más amplios — hasta /0, que
# equivale a "*" — confiarían X-Forwarded-For de orígenes ajenos.
MIN_PREFIJO_PROXY_V4 = 16
MIN_PREFIJO_PROXY_V6 = 64

log = logging.getLogger("cibertriaje")


# ------------------------------------------------------------------ seguridad

def en_produccion() -> bool:
    """``CIBERTRIAJE_ENV=produccion`` activa el endurecimiento externo."""
    return os.environ.get("CIBERTRIAJE_ENV", "").strip().lower() \
        == "produccion"


def verificar_seguridad() -> None:
    """Guard de arranque (R6): el token no puede faltar ni ser débil.

    - ``CIBERTRIAJE_ENV=produccion`` exige ``DEMO_TOKEN`` con
      cualquier ``API_BIND`` — detrás del proxy la API queda en
      loopback y el guard de LAN solo no alcanza.
    - En producción ``API_BIND`` debe ser loopback: la publicación al
      exterior corresponde al proxy (Caddy), nunca al puerto 8000.
    - Fuera de producción, bind no loopback (LAN) exige token.
    - En red local y producción el token exige longitud mínima
      ``MIN_LONGITUD_TOKEN`` (O1) — el mensaje no imprime el valor.
    - ``FORWARDED_ALLOW_IPS`` se valida siempre (B): ``*``, rangos
      más amplios que /16 (v4) o /64 (v6) y entradas que no sean IP
      o red CIDR abortan el arranque — una lista inválida nunca
      desactiva la protección silenciosamente.
    - En producción además la lista es OBLIGATORIA y explícita (C):
      sin ella la API vería a Caddy como único visitante y el
      limitador estricto castigaría a todos por igual.
    """
    token = os.environ.get("DEMO_TOKEN")
    bind = os.environ.get("API_BIND", "127.0.0.1")
    expone_red = en_produccion() or bind not in LOOPBACKS
    if en_produccion():
        if not token:
            raise RuntimeError(
                "CIBERTRIAJE_ENV=produccion exige DEMO_TOKEN definido: "
                "la API no puede publicarse sin autenticación")
        if bind not in LOOPBACKS:
            raise RuntimeError(
                "CIBERTRIAJE_ENV=produccion exige API_BIND loopback: "
                "la entrada pública es el proxy, no el puerto 8000")
        if not (os.environ.get("FORWARDED_ALLOW_IPS") or "").strip():
            raise RuntimeError(
                "CIBERTRIAJE_ENV=produccion exige FORWARDED_ALLOW_IPS "
                "explícito: es la única vía para conocer la IP real "
                "del visitante — sin la lista, el limitador operaría "
                "sobre la IP del proxy y bloquearía a todos")
    elif bind not in LOOPBACKS and not token:
        raise RuntimeError(
            "API_BIND no es loopback y DEMO_TOKEN no está definido: "
            "la API no puede exponerse en LAN sin token de demostración")
    if token and expone_red and len(token) < MIN_LONGITUD_TOKEN:
        raise RuntimeError(
            f"DEMO_TOKEN debe tener al menos {MIN_LONGITUD_TOKEN} "
            "caracteres en red local y producción — generarlo con: "
            "python -c \"import secrets; print(secrets.token_urlsafe(32))\"")
    try:
        _redes_proxy_confiables()
    except ValueError as e:
        raise RuntimeError(str(e)) from e


def _redes_proxy_confiables(raw: str | None = None) -> list:
    """IPs/subredes cuyo X-Forwarded-For uvicorn considera confiables.

    Interpretación coherente con Uvicorn (IPs sueltas y redes CIDR)
    endurecida (B): ``*``, entradas no-IP y rangos más amplios que
    /16 (v4) o /64 (v6) — incluidos ``0.0.0.0/0`` y ``::/0`` — son
    configuración inválida y abortan; nunca se ignoran en silencio.
    """
    if raw is None:
        raw = os.environ.get("FORWARDED_ALLOW_IPS") or "127.0.0.1"
    redes = []
    for parte in raw.split(","):
        p = parte.strip()
        if not p:
            continue
        if p == "*":
            raise ValueError(
                "FORWARDED_ALLOW_IPS=* confiaría X-Forwarded-For de "
                "cualquier cliente")
        try:
            if "/" in p:
                # strict=True: se exige la dirección de red exacta —
                # "172.30.0.1/24" (bits de host) es configuración
                # ambigua y se rechaza.
                red = ipaddress.ip_network(p, strict=True)
                minimo = (MIN_PREFIJO_PROXY_V4
                          if isinstance(red, ipaddress.IPv4Network)
                          else MIN_PREFIJO_PROXY_V6)
                if red.prefixlen < minimo:
                    raise ValueError(
                        f"rango demasiado amplio (mínimo /{minimo})")
                redes.append(red)
            else:
                redes.append(ipaddress.ip_address(p))
        except ValueError as e:
            raise ValueError(
                f"FORWARDED_ALLOW_IPS contiene una entrada inválida "
                f"({p!r}): {e}") from e
    return redes


def _ip_real_confirmada(request: Request) -> bool:
    """True si ``request.client`` ya es la IP real del visitante.

    Uvicorn sustituye ``client.host`` por X-Forwarded-For solo cuando
    el par llega desde ``FORWARDED_ALLOW_IPS``. La IP resuelta se
    confirma solo si es **global** y cae FUERA de la lista de proxies
    (C): una resolución privada o igual a la del proxy significa que
    el encabezado no se aplicó — tratarla como real bloquearía
    colectivamente a todos los visitantes detrás del proxy.
    """
    if not request.client:
        return False
    try:
        ip = ipaddress.ip_address(request.client.host)
    except ValueError:
        return False
    if not ip.is_global:
        return False
    try:
        redes = _redes_proxy_confiables()
    except ValueError:
        return False
    for red in redes:
        if isinstance(red, (ipaddress.IPv4Network, ipaddress.IPv6Network)):
            if ip in red:
                return False
        elif ip == red:
            return False
    return True


_ips_no_confirmadas_avisadas: set[str] = set()


def _avisar_ip_no_confirmada(ip: str) -> None:
    """La degradación a modo permisivo nunca es silenciosa (C): un
    aviso por IP indica que XFF no se aplicó y hay que revisar la
    cadena Caddy→API (FORWARDED_ALLOW_IPS)."""
    if ip not in _ips_no_confirmadas_avisadas:
        _ips_no_confirmadas_avisadas.add(ip)
        log.warning(
            "IP real no confirmada para %s: X-Forwarded-For no se "
            "aplicó — revisar FORWARDED_ALLOW_IPS y la cadena "
            "Caddy→API; limitador en modo permisivo", ip)


def _registrar_intento_fallido(ip: str) -> None:
    ahora = time.monotonic()
    ventana = _intentos_token.setdefault(ip, [])
    ventana[:] = [t for t in ventana if ahora - t < VENTANA_INTENTOS_SEG]
    ventana.append(ahora)


def _ip_bloqueada(ip: str) -> bool:
    ventana = _intentos_token.get(ip) or []
    ahora = time.monotonic()
    return sum(1 for t in ventana
               if ahora - t < VENTANA_INTENTOS_SEG) >= MAX_INTENTOS_TOKEN


def verificar_token(request: Request) -> None:
    """Dependencia de los endpoints de API (C1): solo ellos la usan.

    No se aplica a ``/salud``, a estáticos ni a ``OPTIONS`` (preflight
    CORS se resuelve en el middleware, antes de la ruta). Comparación
    de tiempo constante con ``hmac.compare_digest``.

    Única credencial aceptada: el encabezado ``X-Demo-Token``,
    ingresado por la persona usuaria en la interfaz o enviado por
    clientes API. No hay sesión ni credencial implícita.

    Reglas del limitador (R7), por entorno:

    - Las solicitudes **sin credenciales** no se contabilizan: son
      sondeos, no intentos de adivinar el token.
    - Solo los tokens **presentados e incorrectos** alimentan el
      limitador por IP — superado el tope, 429.
    - **Red local / desarrollo:** el token válido siempre pasa, incluso
      desde una IP saturada — detrás del gateway de Docker varios
      dispositivos comparten la IP de origen y ninguno puede bloquear
      a los demás (I-4).
    - **Producción con IP real confirmada** (XFF confiable desde
      ``FORWARDED_ALLOW_IPS`` y el cliente resuelto como IP global
      fuera de la lista de proxies): bloqueo ESTRICTO — ni el token
      correcto pasa desde una IP bloqueada durante la ventana. Si la
      IP no está confirmada (XFF no se aplicó: la vista es la del
      proxy u otra interna) el modo permisivo evita el bloqueo
      colectivo y la degradación queda registrada en el log.
    """
    esperado = os.environ.get("DEMO_TOKEN") or None
    if not esperado:
        if en_produccion():
            raise HTTPException(status_code=401,
                                detail="autenticación no configurada")
        return
    ip = request.client.host if request.client else "?"
    recibido = request.headers.get("X-Demo-Token", "")
    if recibido and hmac.compare_digest(recibido.encode("utf-8"),
                                        esperado.encode("utf-8")):
        if en_produccion():
            ip_real = _ip_real_confirmada(request)
            if ip_real and _ip_bloqueada(ip):
                # Bloqueo estricto (I-4/prod): la IP real está
                # confirmada — el castigo alcanza solo al visitante.
                raise HTTPException(status_code=429,
                                    detail="demasiados intentos "
                                           "fallidos")
            if not ip_real:
                _avisar_ip_no_confirmada(ip)
        return
    if not recibido:
        raise HTTPException(
            status_code=401,
            detail="se requiere el token de acceso (X-Demo-Token)")
    ip = request.client.host if request.client else "?"
    if _ip_bloqueada(ip):
        raise HTTPException(status_code=429,
                            detail="demasiados intentos fallidos")
    _registrar_intento_fallido(ip)
    raise HTTPException(status_code=401,
                        detail="token de demostración inválido")


# -------------------------------------------------------------------- modelos

class ReporteEntrada(BaseModel):
    """Cuerpo de ingreso por unidad / ítem de lote JSON."""
    model_config = ConfigDict(extra="forbid")

    texto: str
    campos: dict[str, str] | None = None
    canal: str | None = None
    sector: str | None = None
    sistema_afectado: str | None = None
    impacto: str | None = None
    usuarios_afectados: str | None = None

    @field_validator("texto")
    @classmethod
    def _texto_no_vacio(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("el reporte no tiene texto: nada que triar")
        return v

    @field_validator("campos")
    @classmethod
    def _campos_admitidos(cls, v: dict | None) -> dict | None:
        if v is None:
            return v
        desconocidos = set(v) - set(VALORES_CON_DESCONOCIDO)
        if desconocidos:
            raise ValueError(
                f"campos no admitidos: {sorted(desconocidos)}")
        invalidos = {c: val for c, val in v.items()
                     if val not in VALORES_CON_DESCONOCIDO[c]}
        if invalidos:
            raise ValueError(f"valores no admitidos: {invalidos}")
        return v


class RelacionHumana(BaseModel):
    model_config = ConfigDict(extra="forbid")

    categoria: str
    relacion: str | None = None

    @field_validator("categoria")
    @classmethod
    def _categoria_valida(cls, v: str) -> str:
        if v not in CATEGORIAS:
            raise ValueError(
                f"categoría no admitida: {v} (esperadas R1–R6)")
        return v


class RevisionEntrada(BaseModel):
    """PATCH de revisión humana — solo campos mutables (extra → 422)."""
    model_config = ConfigDict(extra="forbid")

    observaciones_analista: str | None = None
    agregar_relacion_humana: RelacionHumana | None = None


# ----------------------------------------------------------------- auxiliares

def _content_type(request: Request) -> str:
    """Content-Type sin parámetros (``; charset=…``, ``; boundary=…``)."""
    return request.headers.get("content-type", "").split(";")[0].strip().lower()


def _procesar(entrada: ReporteEntrada, fecha, lote_id: str | None = None,
              origen: str = "ingreso api") -> dict:
    return triaje.procesar_reporte(
        texto=entrada.texto, campos=entrada.campos,
        canal=entrada.canal, sector=entrada.sector,
        sistema_afectado=entrada.sistema_afectado,
        impacto=entrada.impacto,
        usuarios_afectados=entrada.usuarios_afectados,
        origen=origen, fecha=fecha)


# ----------------------------------------------------------------------- app

def crear_app(engine=None) -> FastAPI:
    """Fábrica de la app. Sin engine → se crea en ``lifespan`` (O3)."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if app.state.engine is None:
            app.state.engine = pf.crear_engine_fichas()
            pf.inicializar_fichas(app.state.engine)
        yield

    produccion = en_produccion()
    app = FastAPI(
        title="Cibertriaje API", lifespan=lifespan,
        # R7: /docs, /redoc y /openapi.json quedan fuera de producción;
        # en desarrollo siguen disponibles para pruebas locales.
        docs_url=None if produccion else "/docs",
        redoc_url=None if produccion else "/redoc",
        openapi_url=None if produccion else "/openapi.json")
    app.state.engine = engine
    # Contador de intentos fallidos por instancia de app (aisla tests).
    _intentos_token.clear()

    # CORS — externo al control de autenticación (C1): el preflight
    # OPTIONS lo resuelve el middleware antes de llegar a la ruta.
    origins = [o.strip() for o in
               os.environ.get("CIBERTRIAJE_CORS_ORIGINS", "").split(",")
               if o.strip()]
    if origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=origins,
            allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
            allow_headers=["Content-Type", "X-Demo-Token"])

    @app.exception_handler(RequestValidationError)
    async def _validacion(request: Request, exc: RequestValidationError):
        # JSON mal formado → 400; esquema inválido → 422 (I3).
        if any(e.get("type") == "json_invalid" for e in exc.errors()):
            return JSONResponse(status_code=400,
                                content={"detail": "JSON mal formado"})
        detalle = []
        for e in exc.errors():
            e = dict(e)
            if "ctx" in e:
                e["ctx"] = {k: str(v) for k, v in e["ctx"].items()}
            detalle.append(e)
        return JSONResponse(status_code=422, content={"detail": detalle})

    @app.post("/reportes", status_code=201,
              dependencies=[Depends(verificar_token)])
    def crear_reporte(entrada: ReporteEntrada, request: Request):
        if len(entrada.texto) > MAX_CARACTERES_REPORTE:
            raise HTTPException(413, "el reporte supera 5.000 caracteres")
        try:
            # fecha=None → procesar_reporte usa su propio reloj
            # (triaje.datetime): el reloj congelado de pruebas lo controla.
            ficha = _procesar(entrada, fecha=None)
        except (TypeError, ValueError) as e:
            raise HTTPException(422, str(e))
        eng = request.app.state.engine
        if pf.existe_ficha(eng, ficha["id"]):
            raise HTTPException(409, "el reporte ya existe")
        try:
            pf.guardar_ficha(eng, ficha)
        except IntegrityError:
            raise HTTPException(409, "el reporte ya existe")
        return ficha

    @app.post("/reportes/lote", dependencies=[Depends(verificar_token)])
    async def crear_lote(request: Request):
        ct = _content_type(request)
        # Cada ítem conserva su línea/posición ORIGINAL (N1): los
        # rechazados deben informar la línea de la solicitud, no la
        # posición dentro de la lista ya filtrada.
        items: list[tuple[int, ReporteEntrada]] = []
        rechazados: list[dict] = []

        if ct == "application/json":
            try:
                datos = json.loads(await request.body())
            except json.JSONDecodeError:
                raise HTTPException(400, "JSON mal formado")
            try:
                reportes = datos["reportes"]
                if not isinstance(reportes, list):
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                raise HTTPException(
                    422, "se espera {'reportes': […]}")
            for i, item in enumerate(reportes, 1):
                try:
                    items.append((i, ReporteEntrada.model_validate(item)))
                except Exception as e:
                    rechazados.append({"linea": i, "motivo": str(e)})

        elif ct == "multipart/form-data":
            form = await request.form()
            archivo = form.get("archivo")
            if archivo is None:
                raise HTTPException(422, "falta el archivo .txt")
            if not (getattr(archivo, "filename", None) or ""
                    ).lower().endswith(".txt"):
                raise HTTPException(
                    422, "el archivo debe tener extensión .txt")
            datos = await archivo.read()
            if len(datos) > MAX_BYTES_ARCHIVO:
                raise HTTPException(413, "el archivo supera 100 KB")
            try:
                lineas = datos.decode("utf-8").splitlines()
            except UnicodeDecodeError:
                raise HTTPException(400, "el archivo no es UTF-8")
            for i, linea in enumerate(lineas, 1):
                if not linea.strip():
                    continue  # líneas vacías se omiten
                items.append((i, ReporteEntrada(texto=linea.strip())))

        else:
            raise HTTPException(415, "Content-Type no admitido")

        if len(items) + len(rechazados) > MAX_ITEMS_LOTE \
                or len(items) > MAX_ITEMS_LOTE:
            raise HTTPException(413, "el lote supera 100 reportes")

        # D-1: un lote sin ningún ítem ni rechazo no contiene
        # reportes — se rechaza antes de persistir la fila de lote.
        if not items and not rechazados:
            raise HTTPException(422, "el lote no contiene reportes")

        # T1: fila del lote con n_recibidos antes de procesar (I1/O1).
        eng = request.app.state.engine
        # Reloj de triaje (monkeypatchable en pruebas): los ítems del
        # lote comparten fecha → líneas idénticas → mismo REP → dup.
        fecha_lote = triaje.datetime.now(timezone.utc)
        lote_id = pf.crear_lote(eng, n_recibidos=len(items) + len(rechazados))

        creados, duplicados, ids = 0, 0, []
        for i, entrada in items:
            if len(entrada.texto) > MAX_CARACTERES_REPORTE:
                rechazados.append({"linea": i,
                                   "motivo": "supera 5.000 caracteres"})
                continue
            try:
                ficha = _procesar(entrada, fecha=fecha_lote,
                                  origen="ingreso por lote")
            except (TypeError, ValueError) as e:
                rechazados.append({"linea": i, "motivo": str(e)})
                continue
            if pf.existe_ficha(eng, ficha["id"]) \
                    or ficha["id"] in ids:
                duplicados += 1
                continue
            try:
                pf.guardar_ficha(eng, ficha, lote_id=lote_id)
            except IntegrityError:
                duplicados += 1
                continue
            creados += 1
            ids.append(ficha["id"])

        # T_final: conteos del lote en transacción independiente (I1).
        pf.actualizar_conteos_lote(
            eng, lote_id, n_creados=creados, n_duplicados=duplicados,
            n_rechazados=len(rechazados))
        return {"lote_id": lote_id, "creados": creados,
                "duplicados": duplicados, "rechazados": rechazados,
                "fichas": ids}

    @app.get("/bandeja", dependencies=[Depends(verificar_token)])
    def bandeja(request: Request):
        fichas = pf.listar_fichas(request.app.state.engine)
        return triaje.ordenar_fichas(fichas)

    @app.patch("/fichas/{ficha_id}/revision",
               dependencies=[Depends(verificar_token)])
    def revisar(ficha_id: str, entrada: RevisionEntrada,
                request: Request):
        ficha = pf.actualizar_revision(
            request.app.state.engine, ficha_id,
            observaciones=entrada.observaciones_analista,
            agregar_relacion=(
                entrada.agregar_relacion_humana.model_dump()
                if entrada.agregar_relacion_humana else None))
        if ficha is None:
            raise HTTPException(404, "ficha no encontrada")
        return ficha

    @app.get("/salud")
    def salud(request: Request):
        eng = request.app.state.engine
        db = False
        if eng is not None:
            try:
                with eng.connect():
                    db = True
            except Exception:
                db = False
        # auth_requerida: la UI puede sondear este endpoint exento para
        # saber si debe pedir el token ANTES de cualquier consulta
        # protegida — sin gastar un 401 del limitador.
        return {"estado": "ok", "modelo": "baseline_v3", "db": db,
                "auth_requerida": bool(os.environ.get("DEMO_TOKEN"))}

    # Estáticos: solo si existe el directorio y DESPUÉS de las rutas
    # API (B2). Sin web/ → "/" responde 404, no error 500.
    if WEB_DIR.is_dir():
        if (WEB_DIR / "index.html").is_file():
            @app.get("/", include_in_schema=False)
            @app.get("/index.html", include_in_schema=False)
            def _indice():
                return FileResponse(WEB_DIR / "index.html")

        app.mount("/", StaticFiles(directory=WEB_DIR, html=True),
                  name="web")

    return app


# --------------------------------------------------------- ejecución (I8/O4)

def main() -> None:
    """Único modo de ejecución permitido: ``python -m api_app``.

    Dentro de Docker (``CIBERTRIAJE_DOCKER=1``) Uvicorn escucha en
    ``0.0.0.0`` y ``API_BIND`` describe la publicación del host; fuera
    de Docker ``API_BIND`` controla el bind (C2). Invocar
    ``uvicorn --host`` directamente está fuera del modo permitido.
    """
    verificar_seguridad()
    en_docker = os.environ.get("CIBERTRIAJE_DOCKER") == "1"
    host = "0.0.0.0" if en_docker \
        else os.environ.get("API_BIND", "127.0.0.1")
    port = 8000 if en_docker else int(os.environ.get("API_PORT", "8000"))
    # I-2: X-Forwarded-For solo desde proxies confiables (subred de
    # Caddy en producción; loopback en el resto). Nunca "*".
    fwd = os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1")
    uvicorn.run(crear_app(), host=host, port=port,
                forwarded_allow_ips=fwd)


if __name__ == "__main__":
    main()
