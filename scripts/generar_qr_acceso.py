#!/usr/bin/env python3
"""Genera el código QR del enlace de acceso docente a Cibertriaje.

El QR contiene **únicamente la URL de acceso** — nunca el token ni
ninguna credencial. El docente abre el enlace con el QR y luego ingresa
su token de forma privada en la ventana de conexión de la interfaz.

Uso:
    python scripts/generar_qr_acceso.py --url https://cibertriaje.example.org
    python scripts/generar_qr_acceso.py            # toma DOMAIN de deploy/.env o del entorno
    python scripts/generar_qr_acceso.py --url http://192.168.1.50:8000 --permitir-http

Dependencia: ``segno`` (Python puro, en requirements.txt).
"""

from __future__ import annotations

import argparse
import ipaddress
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

RAIZ = Path(__file__).resolve().parent.parent


def _domain_desde_env() -> str | None:
    """DOMAIN desde deploy/.env (si existe) o la variable de entorno."""
    import os

    if os.environ.get("DOMAIN"):
        return os.environ["DOMAIN"].strip()
    env = RAIZ / "deploy" / ".env"
    if env.is_file():
        for linea in env.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("DOMAIN="):
                valor = linea.split("=", 1)[1].strip()
                return valor or None
    return None


def construir_payload(url: str, permitir_http: bool = False) -> str:
    """Devuelve el texto exacto que codifica el QR: solo la URL.

    - HTTPS se acepta sin importar mayúsculas; sin esquema se asume
      HTTPS. HTTP solo con ``permitir_http=True`` (--permitir-http).
    - Rechaza otros esquemas, credenciales (user@host / user:pass@),
      parámetros de consulta, fragmentos y URLs malformadas.
    - El token y cualquier credencial NUNCA viajan en el QR ni en el
      enlace.
    """
    raw = url.strip()
    if not raw:
        raise ValueError("la URL de acceso está vacía")
    # Barras invertidas y espacios/controles cambian la interpretación
    # de la URL en el navegador (\ se normaliza a /, "https:\\host"
    # puede resolverse como https://host) — se rechazan de entrada.
    if "\\" in raw:
        raise ValueError(
            "la URL no puede contener barras invertidas — los "
            "navegadores las reinterpretan y podrían cambiar el destino")
    if any(c.isspace() or ord(c) < 0x21 or ord(c) == 0x7f for c in raw):
        raise ValueError("la URL contiene espacios o caracteres de control")
    if "://" not in raw:
        raw = "https://" + raw
    try:
        p = urlsplit(raw)
    except ValueError as e:
        raise ValueError(f"URL malformada: {e}") from e

    esquema = p.scheme.lower()
    if esquema == "https":
        pass
    elif esquema == "http":
        if not permitir_http:
            raise ValueError(
                "el enlace docente debe ser HTTPS; para uso en red "
                "local agregar --permitir-http")
    else:
        raise ValueError(
            f"esquema no admitido ({p.scheme or 'sin esquema'}): "
            "solo se acepta https:// (o http:// con --permitir-http)")

    host = p.hostname or ""
    if not host:
        raise ValueError("la URL no tiene un host válido")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if not re.fullmatch(
                r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
                r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*",
                host):
            raise ValueError(
                f"hostname inválido ({host!r}): solo letras, dígitos, "
                "guiones internos y puntos entre etiquetas") from None
    try:
        puerto = p.port  # urlsplit valida el puerto al accederlo
    except ValueError as e:
        raise ValueError(f"puerto inválido en la URL: {e}") from e
    if puerto is not None and not 1 <= puerto <= 65535:
        raise ValueError(f"puerto fuera de rango (1-65535): {puerto}")
    if p.username is not None or p.password is not None or "@" in p.netloc:
        raise ValueError("la URL no puede incluir credenciales (user@host)")
    if p.query:
        raise ValueError(
            "la URL no puede llevar parámetros de consulta — "
            "el token nunca viaja en el enlace")
    if p.fragment:
        raise ValueError("la URL no puede llevar fragmento (#)")

    # Reconstruir canónica: esquema en minúsculas, sin query ni
    # fragmento; el netloc queda como se ingresó (host[:puerto]).
    return urlunsplit((esquema, p.netloc, p.path, "", "")).rstrip("/") \
        or f"{esquema}://{p.netloc}"


def main() -> int:
    ap = argparse.ArgumentParser(
        description="QR del enlace de acceso docente (nunca incluye el token)")
    ap.add_argument("--url",
                    help="URL de acceso; si falta, se toma DOMAIN de "
                         "deploy/.env o del entorno")
    ap.add_argument("--permitir-http", action="store_true",
                    help="admite http:// solo para demostración en red local")
    ap.add_argument("--salida", default="qr_acceso.png",
                    help="archivo PNG de salida (default: qr_acceso.png)")
    ap.add_argument("--escala", type=int, default=10,
                    help="escala del QR en píxeles por módulo (default: 10)")
    args = ap.parse_args()

    url = args.url or _domain_desde_env()
    if not url:
        ap.error("falta la URL: pasar --url o definir DOMAIN en deploy/.env")
    try:
        payload = construir_payload(url, permitir_http=args.permitir_http)
    except ValueError as e:
        ap.error(str(e))

    import segno
    qr = segno.make(payload)
    salida = Path(args.salida)
    qr.save(str(salida), scale=args.escala, border=2)
    print(f"QR generado: {salida.resolve()}")
    print(f"Contenido del QR (solo el enlace): {payload}")
    print("El token NO está en el QR: cada docente lo ingresa en la "
          "ventana de conexión de la interfaz.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
