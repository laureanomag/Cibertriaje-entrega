"""Capturas de evidencia visual de la ficha enriquecida.

Uso (con la app levantada en :8501)::

    python scripts/capturas_ficha.py

Genera PNGs en docs/evidencia_ficha/ mostrando las secciones nuevas:
resumen, categoría principal con confianza, categorías relacionadas
con origen, modalidad de phishing tipada, indicadores, evidencia,
observaciones del analista y relación confirmada por revisión.

Consola rediseñada (01/12): el flujo es Inicio → «Ingreso de
reportes» (por unidad) → «Bandeja de atención» con panel de detalle;
el análisis completo queda dentro de «Ver análisis completo».
"""

import pathlib
import time

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8501"
OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "evidencia_ficha"
OUT.mkdir(exist_ok=True)

# Reporte BEC/whaling real: el mensaje llega AL contador (objetivo
# jerárquico) suplantando al gerente general → transferencia (R4↔R3),
# con spear (dirigido a su nombre), enlace fraudulento, recurso
# sitio falso y pago realizado («transfirió»).
TEXTO = (
    "A la contadora de la cooperativa le llegó un correo dirigido a su "
    "nombre que parecía del gerente general, pidiendo una transferencia "
    "urgente de adelanto al nuevo CBU del proveedor. El correo traía un "
    "enlace a un sitio que imita al del banco para revisar la factura; "
    "la contadora transfirió el adelanto y al rato notó que el CBU no "
    "era el habitual. Se avisó al banco."
)

# Segundo reporte: modalidad aislada sin evidencia de engaño — debe
# mostrarse como «Posible caso para revisión» (estado orientativo).
TEXTO_ORIENTATIVO = "Me llegó un WhatsApp hoy, medio raro, no contesté."


def shot(page, name):
    page.screenshot(path=str(OUT / name), full_page=False)
    print("ok", name)


def ir_a_ingreso(page):
    page.locator('[data-testid="stSidebar"] label:has-text('
                 '"Ingreso de reportes")').click()
    page.wait_for_selector("text=Ingreso por unidad", timeout=15000)
    time.sleep(0.6)


def procesar_unidad(page, texto):
    ta = page.locator("textarea").first
    ta.fill(texto)
    time.sleep(0.4)
    page.get_by_role("button", name="Procesar reporte").first.click()
    page.wait_for_selector("text=Detalle del incidente", timeout=30000)
    time.sleep(1.2)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1500, "height": 950})
    page.goto(BASE)
    page.wait_for_selector("text=bienvenida", timeout=30000)
    time.sleep(1.5)

    shot(page, "01_consola_vacia.png")

    # ingreso por unidad del reporte BEC
    ir_a_ingreso(page)

    # datos complementarios (opcionales, dentro del expander)
    try:
        page.get_by_text("Datos declarados del reporte (opcional)"
                         ).click()
        time.sleep(0.6)
        page.get_by_label("Canal de recepción").fill("whatsapp")
        page.get_by_label("Sistema afectado").fill(
            "portal de turnos del sanatorio")
    except Exception as e:
        print("descriptivos:", e)

    procesar_unidad(page, TEXTO)

    page.mouse.wheel(0, -2000)  # tope de la bandeja/detalle
    time.sleep(0.5)
    shot(page, "02_ficha_enriquecida.png")

    # abrir el análisis completo del detalle
    page.get_by_text("Ver análisis completo").click()
    time.sleep(1.2)
    page.mouse.wheel(0, 700)
    time.sleep(0.4)
    shot(page, "02b_ficha_modalidad.png")

    # observación del analista (último textarea del análisis)
    obs = page.locator("textarea").last
    obs.fill("Revisado: la víctima cargó credenciales en el sitio falso; "
            "acceso posterior confirmado por sesiones desconocidas.")
    obs.press("Tab")
    time.sleep(0.6)

    # agregar relación confirmada por el analista — el selectbox de
    # Streamlit no es un <select> nativo: hay que abrir el desplegable
    try:
        caja = page.locator(
            'input[aria-label="Agregar categoría relacionada '
            '(revisión humana)"]')
        caja.click()
        time.sleep(0.5)
        caja.fill("R3")
        time.sleep(0.4)
        page.keyboard.press("Enter")
        time.sleep(0.6)
        page.locator('input[aria-label="Motivo del vínculo"]').fill(
            "el engaño derivó en pedidos de pago a contactos")
        page.get_by_role("button", name="Confirmar relación").click()
        page.wait_for_selector("text=Revisión humana", timeout=15000)
        time.sleep(0.8)
        page.mouse.wheel(0, -2000)  # la relación confirmada queda arriba
        time.sleep(0.5)
        shot(page, "03b_relacion_humana.png")
        page.mouse.wheel(0, 1500)
        time.sleep(0.4)
    except Exception as e:
        print("relación humana no capturada:", e)

    shot(page, "03_ficha_con_revision.png")

    # detalle técnico expandido
    try:
        page.get_by_text("Detalle técnico").click()
        time.sleep(0.8)
        page.mouse.wheel(0, 600)
        time.sleep(0.4)
    except Exception:
        pass
    shot(page, "04_detalle_tecnico.png")

    # --- caso orientativo: modalidad aislada -------------------------
    try:
        page.goto(BASE)
        page.wait_for_selector("text=bienvenida", timeout=30000)
        time.sleep(1.2)
        ir_a_ingreso(page)
        procesar_unidad(page, TEXTO_ORIENTATIVO)
        shot(page, "05_ficha_orientativo.png")
        page.get_by_text("Ver análisis completo").click()
        time.sleep(1.0)
        page.mouse.wheel(0, 600)
        time.sleep(0.4)
        shot(page, "05b_orientativo_detalle.png")
    except Exception as e:
        print("caso orientativo no capturado:", e)

    browser.close()

print("Capturas en", OUT)
