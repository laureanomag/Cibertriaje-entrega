"""Pruebas del análisis textual determinista (src/relaciones.py).

Cubre: señales por condición, relaciones entre categorías con su
origen honesto (analisis_textual — nunca presentado como predicción
del modelo), modalidad de phishing tipada por dimensiones, campos
``no_determinado`` sin evidencia, y la regla docs/02 §6.2 (malware +
caída no produce categoría relacionada R5).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from relaciones import (analizar_reporte, resumen_incidente)  # noqa: E402


# --- señales y relaciones -------------------------------------------------

def test_engano_mas_acceso_tercero_genera_relacion_r4_r2():
    texto = ("Nos llegó un correo del banco pidiendo verificar la cuenta. "
             "Entré a un sitio igual al del banco y un tercero entró a la "
             "cuenta y cobró sesiones duplicadas.")
    a = analizar_reporte(texto)
    cats = {r["categoria"] for r in a["categorias_relacionadas"]}
    assert "R4" in cats and "R2" in cats
    for r in a["categorias_relacionadas"]:
        assert r["origen"] == "analisis_textual"
        assert r["evidencia"]


def test_engano_mas_pago_genera_relacion_r3():
    texto = ("Un correo del proveedor me pidió pagar un aporte por un "
             "beneficio. Pagué la cuota y perdí plata.")
    a = analizar_reporte(texto)
    cats = {r["categoria"] for r in a["categorias_relacionadas"]}
    assert "R3" in cats
    r3 = next(r for r in a["categorias_relacionadas"]
              if r["categoria"] == "R3")
    assert "pague" in r3["relacion"] or "entregue" in r3["relacion"]


def test_malware_mas_caida_no_es_categoria_r5_secundaria():
    """docs/02 §6.2: la degradación por malware no es R5 aparte."""
    texto = ("Descargó un archivo malicioso que infectó el equipo y el "
             "servicio quedó fuera de servicio.")
    a = analizar_reporte(texto)
    rel_r5 = [r for r in a["categorias_relacionadas"]
              if r["categoria"] == "R5"]
    # El texto tiene malware + indisponibilidad: la relación debe
    # existir (una lista vacía no puede pasar inadvertida).
    assert rel_r5
    # DF-4: el análisis textual declara coocurrencia; el tipo causal
    # queda reservado a revisión humana.
    assert all(r["tipo"] == "coocurrencia" for r in rel_r5)


def test_sin_evidence_no_relaciones():
    a = analizar_reporte("Hola, reporto un tema con la aplicación.")
    assert a["categorias_relacionadas"] == []
    assert a["phishing"] is None


def test_texto_vacio_retorna_estructura_vacia():
    a = analizar_reporte("")
    assert a["seniales"] == {} and a["indicadores"] == []


# --- modalidad de phishing ------------------------------------------------

def test_modalidad_vishing():
    texto = ("Llamaron como si fuera el banco pidiendo el código del "
             "token por teléfono.")
    a = analizar_reporte(texto)
    assert a["phishing"] is not None
    assert "vishing" in a["phishing"]["modalidades"]


def test_modalidad_mensajeria():
    texto = ("Llegó un WhatsApp 'de la clínica' pidiendo entrar a "
             "verificar el turno.")
    a = analizar_reporte(texto)
    assert a["phishing"] is not None
    assert "mensajeria" in a["phishing"]["canal"]
    assert "mensajeria" in a["phishing"]["modalidades"]


def test_modalidad_email():
    texto = ("Correo del proveedor pidiendo actualizar las credenciales "
             "desde un enlace.")
    a = analizar_reporte(texto)
    assert a["phishing"] is not None
    assert "email_phishing" in a["phishing"]["modalidades"]


def test_campos_phishing_no_determinado_sin_evidence():
    texto = "Llegó un mensaje sospechoso pidiendo verificar datos."
    a = analizar_reporte(texto)
    ph = a["phishing"]
    # dimensiones multivaluadas: sin evidencia la lista queda vacía
    # (= no_determinado)
    for campo in ("canal", "estrategia_segmentacion", "tecnicas",
                  "suplantacion", "informacion_buscada"):
        assert isinstance(ph[campo], list)
    # sin señal clara de canal concreto debe quedar vacío
    if not ph["modalidades"]:
        assert ph["canal"] == []


def test_objetivo_credenciales_detectado():
    texto = ("Correo del banco pidiendo la contraseña y la clave para "
             "verificar la cuenta.")
    a = analizar_reporte(texto)
    assert "revelar_credenciales" in a["phishing"]["objetivo"]


def test_accion_seguir_enlace():
    texto = ("Correo del proveedor con un enlace para entrar a "
             "verificar la cuenta.")
    a = analizar_reporte(texto)
    assert any(v in a["phishing"]["accion_solicitada"]
               for v in ("seguir_enlace", "verificar_datos",
                         "ejecutar_accion"))


# --- estrategia de segmentación (evidencia obligatoria) -------------------

def test_whaling_con_objetivo_jerarquico():
    texto = ("Al gerente de la cooperativa le llegó un correo como si "
             "fuera del banco pidiendo verificar la cuenta.")
    a = analizar_reporte(texto)
    assert "whaling" in a["phishing"]["estrategia_segmentacion"]
    ev = a["phishing"]["evidencia"]["estrategia_segmentacion"]
    assert "whaling" in ev


def test_spear_con_personalizacion():
    texto = ("Correo dirigido a mi nombre con datos internos de la "
             "empresa pidiendo verificar credenciales.")
    a = analizar_reporte(texto)
    assert "spear_phishing" in a["phishing"]["estrategia_segmentacion"]


def test_sin_evidencia_no_whaling_ni_spear():
    texto = ("Correo del banco pidiendo verificar la cuenta desde un "
             "enlace.")
    a = analizar_reporte(texto)
    assert a["phishing"]["estrategia_segmentacion"] == []


# --- técnicas y variantes -------------------------------------------------

def test_pharming_con_redireccion_sin_clic():
    texto = ("Escribí la dirección correcta del banco y me llevó a otra "
             "página igual que pedía la clave.")
    a = analizar_reporte(texto)
    assert "pharming" in a["phishing"]["tecnicas"]


def test_pharming_no_por_url_sospechosa():
    texto = ("Llegó un correo del banco con el link "
             "https://banco-seguridad.xyz/ para entrar.")
    a = analizar_reporte(texto)
    assert "pharming" not in a["phishing"]["tecnicas"]
    tipos = {i["tipo"] for i in a["phishing"]["indicios"]}
    assert "url_sospechosa" in tipos


def test_adjunto_solo_es_indicio_no_malware():
    texto = ("Llegó un correo del proveedor con un archivo adjunto "
             "para revisar los datos.")
    a = analizar_reporte(texto)
    tec = a["phishing"]["tecnicas"]
    assert "adjunto_malicioso" not in tec
    assert "malware_como_carga" not in tec
    tipos = {i["tipo"] for i in a["phishing"]["indicios"]}
    assert "adjunto_mencionado" in tipos


def test_adjunto_malicioso_con_ejecucion():
    texto = ("Abrí el adjunto que mandó el supuesto proveedor e infectó "
             "la máquina.")
    a = analizar_reporte(texto)
    tec = a["phishing"]["tecnicas"]
    assert "adjunto_malicioso" in tec
    assert "malware_como_carga" in tec  # alternativa: adjunto ya identificado


def test_bec_suplantacion_mas_pedido():
    texto = ("Llegó un correo del proveedor pidiendo cambiar el CBU "
             "para la próxima transferencia de la factura.")
    a = analizar_reporte(texto)
    assert "bec" in a["phishing"]["tecnicas"]
    assert "proveedor_servicio" in a["phishing"]["suplantacion"]


def test_no_bec_por_sola_transferencia():
    texto = ("Pagué la cuota que pedía el mensaje y perdí la plata.")
    a = analizar_reporte(texto)
    # sin engaño/vector el bloque puede no existir; si existe, BEC no
    assert (a["phishing"] is None
            or "bec" not in a["phishing"]["tecnicas"])


def test_consent_phishing():
    texto = ("La aplicación que instalé pidió permisos de acceso a la "
             "cuenta y acepté los permisos.")
    a = analizar_reporte(texto)
    assert "consent_phishing" in a["phishing"]["tecnicas"]
    assert "otorgar_permisos" in a["phishing"]["accion_solicitada"]


def test_aitm_con_sesion_y_mfa():
    texto = ("Ingresé la clave y el código de verificación en el sitio "
             "que parecía el banco; a pesar del 2fa un tercero entró a "
             "la cuenta.")
    a = analizar_reporte(texto)
    assert "aitm" in a["phishing"]["tecnicas"]
    assert "acceso_tercero" in a["phishing"]["resultado_observado"]


def test_clone_phishing_replica():
    texto = ("Llegó el mismo correo de siempre del proveedor pero con "
             "otro link para verificar los datos.")
    a = analizar_reporte(texto)
    assert "clone_phishing" in a["phishing"]["tecnicas"]


def test_angler_soporte_falso_en_redes():
    texto = ("Un perfil falso de soporte en Instagram me contactó "
             "ofreciendo ayuda para verificar la cuenta.")
    a = analizar_reporte(texto)
    assert "angler_phishing" in a["phishing"]["tecnicas"]
    assert "redes_sociales" in a["phishing"]["modalidades"]


# --- vishing y llamadas (regla de evidencia) -------------------------------

def test_vishing_no_por_cualquier_llamada():
    texto = ("Llegó un correo del banco pidiendo verificar la cuenta; "
             "después llamé al banco para avisar.")
    a = analizar_reporte(texto)
    assert "vishing" not in a["phishing"]["modalidades"]


def test_llamada_automatizada():
    texto = ("Llegó una llamada grabada del banco pidiendo verificar "
             "los datos de la cuenta.")
    a = analizar_reporte(texto)
    assert "llamada_automatizada" in a["phishing"]["modalidades"]


def test_indicios_suprimidos_cuando_hay_identificacion():
    texto = ("Llamaron como si fuera el banco pidiendo el código del "
             "token por teléfono.")
    a = analizar_reporte(texto)
    assert "vishing" in a["phishing"]["modalidades"]
    tipos = {i["tipo"] for i in a["phishing"]["indicios"]}
    assert "llamada_mencionada" not in tipos


# --- nuevas dimensiones ----------------------------------------------------

def test_informacion_buscada_financiera():
    texto = ("Correo del banco pidiendo el número de tarjeta y el CBU "
             "para verificar la cuenta.")
    a = analizar_reporte(texto)
    info = a["phishing"]["informacion_buscada"]
    assert "datos_financieros" in info


def test_resultado_observado_entrego_datos():
    texto = ("Entré al link que llegó por WhatsApp e ingresé los datos "
             "de la cuenta.")
    a = analizar_reporte(texto)
    assert "entrego_informacion" in a["phishing"]["resultado_observado"]


def test_resultado_sin_interaccion():
    texto = ("Llegó un SMS del banco pidiendo verificar la cuenta; "
             "no abrí el enlace y lo reporté.")
    a = analizar_reporte(texto)
    res = a["phishing"]["resultado_observado"]
    assert "sin_interaccion" in res


def test_evidencia_por_dimension():
    texto = ("Correo del banco pidiendo verificar la cuenta desde un "
             "enlace falso.")
    a = analizar_reporte(texto)
    ev = a["phishing"]["evidencia"]
    assert "modalidades" in ev
    assert ev["modalidades"].get("email_phishing")


# --- indicadores ----------------------------------------------------------

def test_indicadores_url_y_canal():
    texto = ("WhatsApp del banco con el link https://falso.banco.com.ar "
             "para verificar la cuenta.")
    a = analizar_reporte(texto)
    tipos = {i["tipo"] for i in a["indicadores"]}
    assert "url" in tipos
    assert any("https://falso.banco.com.ar" in v
               for i in a["indicadores"] for v in i["valores"])


def test_indicadores_credenciales():
    texto = "Pidieron la contraseña y la clave por correo."
    a = analizar_reporte(texto)
    tipos = {i["tipo"] for i in a["indicadores"]}
    assert "mencion_credenciales" in tipos


# --- resumen ---------------------------------------------------------------

def test_resumen_incluye_campos_declarados():
    r = resumen_incidente("R2", "clasificado",
                          "cuenta del docente", "correo")
    assert "R2" in r and "cuenta del docente" in r and "correo" in r


def test_resumen_sin_categoria_no_inventa():
    r = resumen_incidente(None, "derivada_baja_confianza", None, None)
    assert "baja confianza" in r.lower()
    assert "R1" not in r


# --- fase 2: correcciones C.1–C.8, estado orientativo y recurso -----------

def test_whaling_no_por_cargo_suplantado():
    """C.1: «correo con firma del rector» — el cargo es del EMISOR
    falso, no de la víctima. Es suplantación, no whaling."""
    texto = ("Me llegó un mail como si fuera del rector, de una "
             "casilla rara, pidiendo verificar los datos.")
    a = analizar_reporte(texto)
    assert "whaling" not in a["phishing"]["estrategia_segmentacion"]
    assert "superior_jerarquico" in a["phishing"]["suplantacion"]


def test_spear_no_por_nombre_del_emisor():
    """C.2: «cuenta con el nombre de la secretaría» — denomina al
    suplantado, no personalización sobre la víctima."""
    texto = ("Me escribió por Telegram una cuenta con el nombre y el "
             "escudo de la secretaría académica pidiendo verificar.")
    a = analizar_reporte(texto)
    assert "spear_phishing" not in a["phishing"]["estrategia_segmentacion"]


def test_consent_no_por_acceso_a_app():
    """C.3: robo de credenciales vía app falsa no es OAuth consent."""
    texto = ("Un correo del banco me llevó a una app igual a la real "
             "para verificar la cuenta. Cargué todo; el acceso a la "
             "cuenta quedó caído.")
    a = analizar_reporte(texto)
    assert "consent_phishing" not in a["phishing"]["tecnicas"]


def test_clone_no_por_sitio_identico():
    """C.4: sitio idéntico al portal = typosquat, no réplica de
    mensaje."""
    texto = ("Hay un sitio idéntico al portal de trámites que aparece "
             "primero en los buscadores.")
    a = analizar_reporte(texto)
    ph = a["phishing"]
    assert ph is not None
    assert "clone_phishing" not in ph["tecnicas"]
    assert "sitio_falso" in ph["recurso"]


def test_vishing_me_llamo_diciendo_ser():
    """C.5: construcción entrante «me llamó una persona diciendo ser»."""
    texto = ("Me llamó una persona diciendo ser del banco y me pidió "
             "la clave de la cuenta.")
    a = analizar_reporte(texto)
    assert "vishing" in a["phishing"]["modalidades"]


def test_vishing_llamada_de_alguien_presentandose():
    texto = ("Una llamada de alguien que se presentaba como empleado "
             "de la obra social pidió verificar los datos.")
    a = analizar_reporte(texto)
    assert "vishing" in a["phishing"]["modalidades"]


def test_vishing_llamada_a_linea_interna():
    texto = ("Un hombre llamó a la línea interna del call center "
             "presentándose como del área de seguridad.")
    a = analizar_reporte(texto)
    assert "vishing" in a["phishing"]["modalidades"]


def test_vishing_no_por_llamada_saliente():
    """La llamada que hace la víctima no es vishing."""
    texto = ("Llegó un correo del banco; yo llamé al banco para "
             "consultar si era real.")
    a = analizar_reporte(texto)
    if a["phishing"]:
        assert "vishing" not in a["phishing"]["modalidades"]


def test_presencial_se_acerco_con_credencial():
    """C.6: aproximación física «se acercó con chaleco y credencial»."""
    texto = ("Se acercó una mujer con chaleco y credencial del banco y "
             "nos dijo que bajáramos una app para no hacer la fila.")
    a = analizar_reporte(texto)
    assert "phishing_en_persona" in a["phishing"]["modalidades"]


def test_presencial_nota_impresa():
    texto = ("Nos llegó un papel impreso supuestamente de la obra "
             "social avisando de un trámite.")
    a = analizar_reporte(texto)
    assert "phishing_en_persona" in a["phishing"]["modalidades"]


def test_pago_realizado_conjugaciones():
    """C.7: conjugaciones de pago efectivamente realizado."""
    for frase in ("transfirió el dinero", "transferí el monto",
                  "hice la transferencia", "deposité el valor"):
        a = analizar_reporte(
            "Un correo del banco pidió pagar. " + frase)
        assert "pago_realizado" in a["phishing"]["resultado_observado"], frase


def test_pago_solicitado_no_es_realizado():
    """«pidieron transferir» es solicitud, no pago realizado."""
    texto = ("Un correo del proveedor pidió transferir la factura "
             "urgente; no pagué nada.")
    a = analizar_reporte(texto)
    assert "pago_realizado" not in a["phishing"]["resultado_observado"]


def test_sitio_falso_es_recurso_no_canal():
    """B: «sitio web falso» es destino del engaño, no canal."""
    texto = ("Encontré un sitio que copia el campus y puse mi usuario "
             "y contraseña ahí.")
    a = analizar_reporte(texto)
    ph = a["phishing"]
    assert "sitio_falso" in ph["recurso"]
    assert "sitio_falso" not in ph["canal"]


def test_modalidad_aislada_estado_orientativo():
    """Decisión A: canal solo, sin evidencia de engaño → estado
    orientativo, sin afirmar phishing."""
    texto = "Me llegó un correo hoy, medio raro."
    a = analizar_reporte(texto)
    ph = a["phishing"]
    assert ph is not None
    assert ph["estado"] == "orientativo"
    assert ph["modalidades"] == ["email_phishing"]
    for d in ("tecnicas", "suplantacion", "objetivo",
              "informacion_buscada", "resultado_observado"):
        assert ph[d] == []


def test_orientativo_no_afirma_engano():
    """El bloque orientativo no fabrica señales de engaño."""
    a = analizar_reporte("Me llegó un correo hoy, medio raro.")
    assert "engano" not in a["seniales"]


def test_engano_se_hacia_pasar():
    """C.8: forma impersonativa frecuente del corpus."""
    texto = ("Una persona se hacía pasar por técnico del banco y me "
             "pidió verificar la clave.")
    a = analizar_reporte(texto)
    assert a["phishing"] is not None
    assert a["seniales"]["engano"]


def test_engano_sitio_que_imita():
    texto = ("Encontré un sitio que imita al del banco y pedía "
             "instalar un complemento.")
    a = analizar_reporte(texto)
    ph = a["phishing"]
    assert ph is not None
    assert "sitio_falso" in ph["recurso"]


def test_reporte_formal_tercero_se_hizo_pasar():
    """C.8: reporte de soporte en tercera persona con «se hizo pasar»."""
    texto = ("Registro de soporte: llamada telefónica a un docente por "
             "parte de una persona que se hizo pasar por personal de "
             "informática. El docente cortó.")
    a = analizar_reporte(texto)
    assert a["phishing"] is not None
    assert "vishing" in a["phishing"]["modalidades"]


def test_recurso_qr_como_destino():
    texto = ("La carta traía un código QR que dirigía a una página "
             "parecida a la del municipio.")
    a = analizar_reporte(texto)
    ph = a["phishing"]
    assert "qr" in ph["recurso"]
    assert "sitio_falso" in ph["recurso"]


def test_mensajes_de_texto_plural():
    texto = ("Llegaron mensajes de texto con un link falso pidiendo "
             "verificar.")
    a = analizar_reporte(texto)
    assert "smishing" in a["phishing"]["modalidades"]


def test_whaling_objetivo_real():
    """Whaling legítimo: el mensaje llega AL cargo jerárquico."""
    texto = ("A la gerente le llegó un correo como si fuera del banco "
             "pidiendo verificar la cuenta.")
    a = analizar_reporte(texto)
    assert "whaling" in a["phishing"]["estrategia_segmentacion"]


def test_presencial_no_por_visita_legitima():
    """Una visita declarada sin engaño no afirma phishing."""
    texto = "Fui a la oficina del banco y me atendieron bien."
    a = analizar_reporte(texto)
    if a["phishing"]:
        # como mucho: orientativo por señal de presencia, nunca firme
        assert a["phishing"].get("estado") == "orientativo"

# --- DF-1: malware_como_carga exige engaño + malware (docs/09) ----------

def test_df1_malware_sin_engano_no_es_carga():
    """La sola señal de malware no habilita ``malware_como_carga``."""
    a = analizar_reporte(
        "El antivirus encontró un virus en la notebook de RRHH.")
    assert a["phishing"] is None


def test_df1_ransomware_sin_vector_no_es_carga():
    """Ransomware reportado sin engaño: sin carga ni afirmación phishing."""
    a = analizar_reporte(
        "Un ransomware encriptó los archivos del servidor de la oficina.")
    assert a["phishing"] is None


def test_df1_engano_mas_malware_si_es_carga():
    """Engaño + código malicioso sí habilita ``malware_como_carga``."""
    a = analizar_reporte(
        "Me llegó un correo falso que decía ser del banco con un enlace; "
        "al abrirlo se instaló un virus en el equipo.")
    assert "malware_como_carga" in a["phishing"]["tecnicas"]


# --- DF-4: relaciones automáticas solo declaran coocurrencia -------------

def test_df4_regresion_c1():
    """C1: engaño + acciones del tercero — coocurrencia, no causalidad."""
    a = analizar_reporte(
        "Me llegó un correo del banco pidiendo la clave y no respondí. "
        "Aparte, ayer alguien inició sesión en la cuenta del sector "
        "desde otro equipo.")
    rels = a["categorias_relacionadas"]
    assert {r["categoria"] for r in rels} >= {"R4", "R2"}
    assert all(r["tipo"] == "coocurrencia" for r in rels)
    assert all(r["origen"] == "analisis_textual" for r in rels)
    assert all(r["evidencia"] for r in rels)


def test_df4_regresion_c2():
    """C2: malware + indisponibilidad — coocurrencia; sin carga sin engaño."""
    a = analizar_reporte(
        "El antivirus encontró un virus en la notebook de RRHH. "
        "Por otro lado, el sitio web se cayó por un corte de energía.")
    rel_r5 = [r for r in a["categorias_relacionadas"]
              if r["categoria"] == "R5"]
    assert rel_r5 and all(r["tipo"] == "coocurrencia" for r in rel_r5)
    assert a["phishing"] is None


def test_df4_invariante_tipo_relacion():
    """Toda relación de origen ``analisis_textual`` es ``coocurrencia``.

    ``mecanismo``, ``consecuencia`` y ``efecto`` están reservados a
    vínculos confirmados por revisión humana.
    """
    textos = [
        # engaño + acciones del tercero (rama R4/R2)
        "Me llegó un correo falso del banco pidiendo la clave; "
        "después alguien inició sesión en mi cuenta.",
        # engaño + pago (rama R3)
        "Me llegó un correo del banco pidiendo pagar la deuda y "
        "pagué el resumen.",
        # malware + indisponibilidad (rama R5)
        "Un virus infectó el servidor y el sistema de turnos se cayó.",
        # malware + acciones del tercero (rama R1)
        "Un virus infectó el servidor y un tercero entró a la cuenta.",
    ]
    for texto in textos:
        rels = analizar_reporte(texto)["categorias_relacionadas"]
        # cada rama debe producir al menos una relación — un texto que
        # no activa su regla no prueba nada
        assert rels, texto
        for r in rels:
            assert r["origen"] == "analisis_textual"
            assert r["tipo"] == "coocurrencia", (texto, r)

# --- T-4: regresión F1/F2 de la auditoría ---------------------------------

def test_f1_ransomware_sin_bloque_phishing():
    """F1 (auditoría): ransomware sin engaño no genera phishing.

    DF-3: la cláusula negada «no hubo ningún correo ni mensaje previo»
    ya no activa el canal — queda como regresión ordinaria.
    """
    a = analizar_reporte(
        "Un ransomware encriptó los archivos del servidor de la "
        "oficina; no hubo ningún correo ni mensaje previo.")
    assert a["phishing"] is None


def test_f2_sin_virus_no_genera_phishing():
    """F2 (auditoría): mención negada de virus no genera bloque.

    DF-3: «antivirus» no es malware y «ningún virus» está negado —
    la señal de malware debe quedar vacía.
    """
    a = analizar_reporte(
        "El antivirus no detectó ningún virus, el equipo está bien.")
    assert "malware" not in a["seniales"]
    assert a["phishing"] is None

# --- DF-2: técnicas y estrategias con evidencia específica ---------------

def test_df2_pharming_no_por_mencion_dns():
    """La mención de DNS sin redirección no activa pharming."""
    a = analizar_reporte(
        "Me llegó un correo del banco con un enlace; además el "
        "servidor DNS no responde.")
    assert "pharming" not in a["phishing"]["tecnicas"]
    a2 = analizar_reporte(
        "Desde las 9 el servidor DNS no responde y el sistema de "
        "turnos se cayó para todos.")
    assert a2["phishing"] is None


def test_df2_pharming_por_redireccion():
    a = analizar_reporte(
        "Escribí la dirección correcta del banco y me llevó a otra "
        "página igual.")
    assert "pharming" in a["phishing"]["tecnicas"]


def test_df2_aitm_no_por_mencion_mfa():
    """MFA mencionado sin intercepción no es AiTM."""
    a = analizar_reporte(
        "Tengo la cuenta con MFA y vi intentos de inicio de sesión "
        "desde otro país.")
    assert a["phishing"] is None or "aitm" not in a["phishing"]["tecnicas"]


def test_df2_aitm_por_captura_de_codigo():
    a = analizar_reporte(
        "Me llamaron pidiendo el código de verificación y lo puse "
        "en la página.")
    assert "aitm" in a["phishing"]["tecnicas"]


def test_df2_masivo_no_por_campana():
    """«Campaña» (de vacunación, etc.) no demuestra envío masivo."""
    a = analizar_reporte(
        "Durante la campaña de vacunación el sistema de turnos se "
        "cayó y no funciona.")
    if a["phishing"] is not None:
        assert "phishing_masivo" not in             a["phishing"]["estrategia_segmentacion"]


def test_df2_masivo_por_distribucion():
    a = analizar_reporte(
        "Enviaron el mensaje falso del banco a todos los clientes.")
    assert "phishing_masivo" in a["phishing"]["estrategia_segmentacion"]


def test_df2_spear_no_por_dirigido_generico():
    """«Dirigido a toda la organización» no es personalización."""
    a = analizar_reporte(
        "Llegó un correo dirigido a toda la organización.")
    if a["phishing"] is not None:
        assert "spear_phishing" not in             a["phishing"]["estrategia_segmentacion"]
    a2 = analizar_reporte(
        "El informe dirigido a la gerencia no se pudo enviar porque "
        "el correo no funciona.")
    if a2["phishing"] is not None:
        assert "spear_phishing" not in             a2["phishing"]["estrategia_segmentacion"]


def test_df2_spear_por_personalizacion():
    a = analizar_reporte(
        "Me llegó un correo dirigido a mí personalmente con mi "
        "nombre y legajo.")
    assert "spear_phishing" in a["phishing"]["estrategia_segmentacion"]


def test_df2_angler_no_por_x_informal():
    """«x» como abreviatura de «por» no es la red social X."""
    a = analizar_reporte("Me pidieron x la cuenta del banco.")
    if a["phishing"] is not None:
        assert "angler_phishing" not in a["phishing"]["tecnicas"]


def test_df2_angler_por_red_social_x():
    a = analizar_reporte(
        "Me contactó una cuenta de soporte por X, la red social.")
    assert "angler_phishing" in a["phishing"]["tecnicas"]


# --- DF-5: patrones léxicos demasiado amplios -----------------------------

def test_df5_pago_no_por_apago_ni_propago():
    a = analizar_reporte("Se apagó el router y se propagó por la red.")
    assert "pago_fraude" not in a["seniales"]


def test_df5_pago_formas_legitimas():
    assert "pago_fraude" in analizar_reporte("Pagó la factura.")["seniales"]
    assert "pago_fraude" in analizar_reporte(
        "Hubo pagos que no reconozco.")["seniales"]
    assert "pago_fraude" in analizar_reporte("Hice el pago.")["seniales"]


def test_df5_pago_realizado_no_por_subjuntivo():
    """«que se pague» es solicitud, no pago realizado."""
    a = analizar_reporte(
        "Me llegó un correo del banco pidiendo que se pague la factura.")
    assert "pago_realizado" not in a["phishing"]["resultado_observado"]


def test_df5_pago_realizado_positivo():
    a = analizar_reporte(
        "Me llegó un correo del banco y perdí lo que pagué.")
    assert "pago_realizado" in a["phishing"]["resultado_observado"]


def test_df5_indisponibilidad_no_por_violento():
    a = analizar_reporte(
        "Un cliente violento rompió una pantalla en la ventanilla.")
    assert "indisponibilidad" not in a["seniales"]
    a2 = analizar_reporte("El mensaje fraudulento llegó al correo.")
    assert "indisponibilidad" not in a2["seniales"]


def test_df5_indisponibilidad_lento_positivo():
    assert "indisponibilidad" in analizar_reporte(
        "El equipo está lento y no responde.")["seniales"]


def test_df5_vishing_no_por_llamo_atencion():
    """«le llamó la atención» no es una llamada telefónica."""
    a = analizar_reporte(
        "Me llegó un correo del banco con un enlace; le llamó la "
        "atención el asunto.")
    assert "vishing" not in a["phishing"]["modalidades"]
    assert "llamada_voz" not in a["phishing"]["canal"]


def test_df5_vishing_positivo():
    a = analizar_reporte("Me llamó un asesor para pedirme el DNI.")
    assert "vishing" in a["phishing"]["modalidades"]


def test_df5_presencial_no_por_error_ni_aviso():
    """Un error/aviso que «se presentó» no es presencia física."""
    a = analizar_reporte(
        "Se presentó un error en el sistema contable y no funciona.")
    assert a["phishing"] is None
    a2 = analizar_reporte("Se presentó un aviso de conexión en pantalla.")
    assert a2["phishing"] is None


def test_df5_presencial_positivos():
    """Órdenes reales del corpus: lugar intermedio, adverbios, gerundio."""
    textos = [
        "Se presentó como técnico de soporte y pidió acceso al equipo.",
        "Se presentó una persona con credencial y pidió acceso al equipo.",
        "Ayer se presentó en el local un hombre con una carta que lo "
        "presentaba como auditor.",
        "Una persona se presentó en casa como técnico autorizado.",
        "Una persona se presentó presencialmente haciéndose pasar por "
        "personal autorizado.",
        "Una persona se presentó físicamente haciéndose pasar por "
        "técnico.",
        "Una persona sospechosa se presentó pidiéndome datos.",
    ]
    for texto in textos:
        ph = analizar_reporte(texto)["phishing"]
        assert ph is not None and "phishing_en_persona" in             ph["modalidades"], texto


# --- Regresión de la auditoría: F3-F6, F9-F12 -----------------------------

def test_regresion_f3_dns_sin_phishing():
    a = analizar_reporte(
        "Desde las 9 el servidor DNS no responde y el sistema de "
        "turnos se cayó para todos.")
    assert a["phishing"] is None
    assert "indisponibilidad" in a["seniales"]


def test_regresion_f4_campana_sin_phishing():
    a = analizar_reporte(
        "Durante la campaña de vacunación el sistema de turnos se "
        "cayó y no funciona.")
    assert a["phishing"] is None


def test_regresion_f5_mfa_sin_aitm():
    a = analizar_reporte(
        "Tengo la cuenta con MFA y vi intentos de inicio de sesión "
        "desde otro país.")
    assert a["phishing"] is None


def test_regresion_f9_atencion_no_es_llamada():
    a = analizar_reporte(
        "Le llamó la atención que la computadora estaba lenta.")
    assert a["phishing"] is None
    assert "indisponibilidad" in a["seniales"]


def test_regresion_f10_error_no_es_presencial():
    a = analizar_reporte(
        "Se presentó un error en el sistema contable y no funciona.")
    assert a["phishing"] is None


def test_regresion_f11_violento_no_es_lento():
    a = analizar_reporte(
        "Un cliente violento rompió una pantalla en la ventanilla.")
    assert a["phishing"] is None
    assert "indisponibilidad" not in a["seniales"]


def test_regresion_f12_apago_no_es_pago():
    a = analizar_reporte(
        "Me llegó un correo del banco con un enlace para verificar "
        "la cuenta. Además se apagó el router de la oficina.")
    assert "pago_fraude" not in a["seniales"]
    assert "enlace_fraudulento" in a["phishing"]["tecnicas"]

def test_df5_presencial_negativos_sujeto_no_humano():
    """Errores, avisos, conexiones, pedidos y solicitudes no son
    presencia física del atacante."""
    for texto in (
            "Se presentó un error en el sistema contable.",
            "Se presentó un aviso de conexión en pantalla.",
            "En los equipos se presentó una conexión remota.",
            "Se presentó una falla en el sistema.",
            "Se presentó una solicitud de acceso remoto en la "
            "pantalla."):
        a = analizar_reporte(texto)
        if a["phishing"] is not None:
            assert "phishing_en_persona" not in                 a["phishing"]["modalidades"], texto


def test_df2_pharming_envenenamiento_ambos_ordenes():
    a = analizar_reporte(
        "Hubo envenenamiento de DNS y los clientes terminaban en una "
        "página falsa.")
    assert "pharming" in a["phishing"]["tecnicas"]
    a2 = analizar_reporte(
        "El DNS fue envenenado y el home banking abría una copia "
        "falsa.")
    assert "pharming" in a2["phishing"]["tecnicas"]


def test_df2_pharming_no_por_migracion_planificada():
    """Una modificación planificada del DNS no es pharming."""
    a = analizar_reporte(
        "Me llegó un correo del banco con un enlace; el registro DNS "
        "fue modificado por el proveedor en la migración planificada.")
    assert "pharming" not in a["phishing"]["tecnicas"]


def test_df2_pharming_redireccion_por_cambio_dns():
    a = analizar_reporte(
        "Cambiaron el DNS del router y al escribir la dirección del "
        "banco me llevó a otra página.")
    assert "pharming" in a["phishing"]["tecnicas"]


def test_df2_spear_no_por_colectivos_restantes():
    """«Varios», «clientes», «nuestra área» tampoco personalizan."""
    for texto in (
            "Llegó un correo falso del banco dirigido a varios "
            "empleados pidiendo la clave.",
            "Llegó un correo falso del banco dirigido a clientes del "
            "banco pidiendo la clave.",
            "Llegó un correo falso del banco dirigido a nuestra área "
            "pidiendo la clave."):
        a = analizar_reporte(texto)
        assert "spear_phishing" not in             a["phishing"]["estrategia_segmentacion"], texto


def test_df2_spear_por_nombre_propio():
    a = analizar_reporte(
        "Un mail dirigido a Juan Pérez, de tesorería, con sus datos "
        "internos, pedía la clave.")
    assert "spear_phishing" in a["phishing"]["estrategia_segmentacion"]


def test_df2_masivo_por_sms_y_masiva():
    a = analizar_reporte(
        "Detectamos una campaña de SMS falsos del banco pidiendo la "
        "clave.")
    assert "phishing_masivo" in a["phishing"]["estrategia_segmentacion"]
    a2 = analizar_reporte(
        "Fue una campaña masiva de mails falsos del banco.")
    assert "phishing_masivo" in a2["phishing"]["estrategia_segmentacion"]


def test_df2_angler_x_informal_en_otra_frase():
    """«saben x dónde» (x = por) no activa angler aun con «cuenta»."""
    a = analizar_reporte(
        "Llamo x la cuenta de la familia. El home banking no anda, "
        "no saben x donde.")
    assert a["phishing"] is None or "angler_phishing" not in \
        a["phishing"]["tecnicas"]


# --- Reproducción de los 40 registros revisados por QA -------------------

def test_qa_presencial_legitimos_restaurados():
    """Los «se presentó en <lugar>» del corpus vuelven a detectarse."""
    a = analizar_reporte(
        "Ayer a la tarde se presentó en el local un hombre con una "
        "carta impresa, con membrete de la casa central, que lo "
        "presentaba como auditor.")
    assert "phishing_en_persona" in a["phishing"]["modalidades"]
    a2 = analizar_reporte(
        "Hoy se presentó en la sucursal norte una persona que dijo "
        "ser del proveedor de pagos.")
    assert "phishing_en_persona" in a2["phishing"]["modalidades"]


def test_qa_presencial_aviso_y_conexion_excluidos():
    """Aviso y conexión (sujetos no humanos) quedan fuera."""
    a = analizar_reporte(
        "En la red doméstica se presentó un aviso atribuido al banco "
        "solicitando ejecutar una actualización.")
    assert "phishing_en_persona" not in (a["phishing"] or {}).get(
        "modalidades", [])
    a2 = analizar_reporte(
        "En los equipos se presentó una conexión remota que "
        "solicitaba aceptar un servicio de soporte.")
    assert a2["phishing"] is None or "phishing_en_persona" not in         a2["phishing"]["modalidades"]

# --- DF-3: negacion contextual e incertidumbre ---------------------

_ENGANO = "Me llego un mensaje del banco pidiendo la clave. "


def test_df3_f2_sin_senial_malware():
    a = analizar_reporte(
        "El antivirus no detectó ningún virus, el equipo está bien.")
    assert "malware" not in a["seniales"]
    assert a["phishing"] is None


def test_df3_f8_no_pague_sin_r3():
    """F8: engaño afirmado se conserva; «no pagué» no es pago ni R3."""
    a = analizar_reporte(
        "Me llegó un mensaje del banco pidiendo la clave, no pagué "
        "nada y lo borré.")
    assert a["phishing"] is not None
    assert a["phishing"].get("estado", "firme") == "firme"
    assert "pago_realizado" not in a["phishing"]["resultado_observado"]
    assert "sin_interaccion" in a["phishing"]["resultado_observado"]
    assert "pago_fraude" not in a["seniales"]
    assert all(r["categoria"] != "R3"
               for r in a["categorias_relacionadas"])


def test_df3_resultado_negado():
    """Un resultado negado no se afirma (el engaño sí se conserva)."""
    for texto in (
            _ENGANO + "No lo descargué.",
            _ENGANO + "Nunca lo instalé.",
            _ENGANO + "No lo ejecuté.",
            _ENGANO + "No pagué.",
            _ENGANO + "Nadie pagó.",
            _ENGANO + "No pagamos.",
            _ENGANO + "No pagaron.",
            _ENGANO + "No completé nada.",
            _ENGANO + "No entregué mis datos."):
        ph = analizar_reporte(texto)["phishing"]
        assert ph is not None, texto
        assert ph["resultado_observado"] in (
            [], ["sin_interaccion"]), texto


def test_df3_resultado_incertidumbre():
    """«No sé si…» no afirma el resultado ni suprime las señales."""
    for texto in (
            _ENGANO + "No sé si pagué.",
            _ENGANO + "No recuerdo si pagué.",
            _ENGANO + "No sabemos si lo ejecuté.",
            _ENGANO + "No sé si descargué el archivo."):
        a = analizar_reporte(texto)
        assert a["phishing"] is not None, texto
        assert a["phishing"]["resultado_observado"] == [], texto
        assert "engano" in a["seniales"], texto


def test_df3_pago_afirmado():
    a = analizar_reporte(_ENGANO + "Pagué la transferencia.")
    assert "pago_realizado" in a["phishing"]["resultado_observado"]
    assert any(r["categoria"] == "R3"
               for r in a["categorias_relacionadas"])


def test_df3_solicitud_pago_sin_pago():
    """Pedido/exigencia de pago afirmado: señal conservada, resultado no."""
    for texto in (
            "Un mensaje del banco pedía la clave y me pidieron pagar "
            "la deuda.",
            "Un mensaje falso del banco me solicitaba realizar una "
            "transferencia."):
        a = analizar_reporte(texto)
        assert "pago_fraude" in a["seniales"], texto
        assert "pago_realizado" not in \
            a["phishing"]["resultado_observado"], texto


def test_df3_negacion_parcial_post_pero():
    """El «pero» corta la negación: lo afirmado después cuenta."""
    ph = analizar_reporte(
        _ENGANO + "No lo instalé, pero después lo ejecuté.")["phishing"]
    assert "descarga_ejecucion" in ph["resultado_observado"]


def test_df3_entrega_informacion_positiva():
    for texto in (
            _ENGANO + "Ingresé mis datos en la página.",
            _ENGANO + "Le di los datos."):
        ph = analizar_reporte(texto)["phishing"]
        assert "entrego_informacion" in \
            ph["resultado_observado"], texto


def test_df3_controles_definiciones_con_negacion():
    """«no responde» y «operaciones que no hicimos» son afirmaciones."""
    a = analizar_reporte("El servidor no responde desde ayer.")
    assert "indisponibilidad" in a["seniales"]
    a2 = analizar_reporte(
        "Detectamos operaciones que no hicimos en la cuenta.")
    assert "accion_tercero" in a2["seniales"]


def test_df3_negacion_no_cruza_coma():
    """«Sin un pedido claro,» no suprime el engaño ni el canal."""
    a = analizar_reporte(
        "Sin un pedido claro, la persona quedó engañada por el correo.")
    assert "engano" in a["seniales"]
    assert "email_phishing" in a["phishing"]["modalidades"]


def test_df3_canal_negado():
    """Los canales negados no son modalidad («no recibí ningún correo»)."""
    a = analizar_reporte(
        "No recibí ningún correo ni mensaje del banco.")
    assert a["phishing"] is None or \
        a["phishing"]["modalidades"] == []


def test_df3_malware_afirmado_con_negacion_ajena():
    """Una negación sin relación no suprime el malware afirmado."""
    a = analizar_reporte(
        "No instalé nada, pero el virus ya estaba en el equipo.")
    assert "malware" in a["seniales"]

# --- DF-3 O1/O2: ajustes de la reauditoria -------------------------

def test_df3_o1_adjetivo_desconocido_no_es_incertidumbre():
    """«Un número desconocido» no suprime el pago afirmado."""
    ph = analizar_reporte(
        _ENGANO + "Me escribió un número desconocido y le transferí "
        "la plata.")["phishing"]
    assert "pago_realizado" in ph["resultado_observado"]


def test_df3_o1_verbos_de_desconocer():
    """Las formas verbales de desconocer sí son incertidumbre."""
    for texto in (
            _ENGANO + "Desconocemos si pagó.",
            _ENGANO + "No sabemos si pagó.",
            _ENGANO + "No recuerdo si pagué.",
            _ENGANO + "No sé si se ejecutó el archivo."):
        ph = analizar_reporte(texto)["phishing"]
        assert ph is not None, texto
        assert ph["resultado_observado"] == [], texto


def test_df3_o2_sin_no_niega_verbos_conjugados():
    """«Sin querer»/«sin dudarlo» no niegan la acción afirmada."""
    ph = analizar_reporte(
        _ENGANO + "Sin querer instalé el programa malicioso."
        )["phishing"]
    assert "descarga_ejecucion" in ph["resultado_observado"]
    ph2 = analizar_reporte(
        _ENGANO + "Sin dudarlo pagué la transferencia.")["phishing"]
    assert "pago_realizado" in ph2["resultado_observado"]


def test_df3_o2_sin_expresa_ausencia():
    """«Sin <sustantivo>» sí niega el complemento gobernado."""
    a = analizar_reporte(
        _ENGANO + "El aviso quedó sin pago confirmado.")
    assert "pago_fraude" not in a["seniales"]
    a2 = analizar_reporte(
        _ENGANO + "Quedó sin depósito.")
    assert "pago_fraude" not in a2["seniales"]


def test_df3_o2_sin_aviso_no_niega_el_verbo():
    """«Sin aviso previo instalé…» afirma la instalación."""
    ph = analizar_reporte(
        _ENGANO + "Sin aviso previo instalé el programa.")["phishing"]
    assert "descarga_ejecucion" in ph["resultado_observado"]

# --- DF-3 O2 corregido: «sin» niega sustantivos, no verbos --------

def test_df3_o2_regresion_sin_aporte():
    """«Sin aporte de los socios»: «aporte» no es verbo — se niega."""
    a = analizar_reporte(
        _ENGANO + "El aviso quedó sin aporte de los socios.")
    assert "pago_fraude" not in a["seniales"]


def test_df3_o2_regresion_sin_mensaje():
    """«Sin mensaje de texto previo»: «mensaje» no es verbo."""
    a = analizar_reporte(
        "Un ransomware cifró todo, sin mensaje de texto previo.")
    assert a["phishing"] is None or "smishing" not in \
        a["phishing"]["modalidades"]


def test_df3_o2_negaciones_nominales():
    """«Sin <sustantivo>» niega el complemento en todas sus formas."""
    for frag in ("sin pago confirmado", "sin depósito",
                 "sin cuota pendiente",
                 "sin transferencia de por medio"):
        a = analizar_reporte(_ENGANO + f"El aviso quedó {frag}.")
        assert "pago_fraude" not in a["seniales"], frag


def test_df3_o2_palabras_funcionales_no_son_verbos():
    """«de»/«que»/«se»/«me» no habilitan la excepción de «sin»."""
    a = analizar_reporte(
        _ENGANO + "Quedó sin transferencia de los que debían.")
    assert "pago_fraude" not in a["seniales"]


# --- DN-1: vocabulario contextual de «engano» (P1′, P2, P3′, P4, P5) ---
# Marcas adjetivas de suplantación/fabricación siempre ligadas a un
# vector de comunicación o a un rol/entidad. P6 («simulaba ser») quedó
# excluido: enmascaramiento, no suplantación de emisor.

def test_dn1_p1_vector_falso():
    """P1′: «<vector> falso» — fabricación del canal de contacto."""
    for frag in ("un correo falso del banco",
                 "un SMS falso pidió la clave",
                 "una carta falsa del municipio"):
        a = analizar_reporte(f"Me llegó {frag}.")
        assert "engano" in a["seniales"], frag


def test_dn1_p1_excluye_no_vectores_y_ambiguos():
    """P1′: «falso» sin vector, y «aviso/tarjeta/cuenta falso»."""
    for frag in ("la denuncia resultó falsa",
                 "la firma del documento era falsa",
                 "un aviso falso del antivirus",
                 "una tarjeta falsa",
                 "una cuenta falsa de prueba"):
        a = analizar_reporte(f"Reporto que {frag}.")
        assert "engano" not in a["seniales"], frag


def test_dn1_p2_falso_rol():
    """P2: «falso <rol>» — suplantación de persona/entidad."""
    for frag in ("un falso técnico me pidió acceso",
                 "llamó un falso agente de la billetera"):
        a = analizar_reporte(f"Hola, {frag}.")
        assert "engano" in a["seniales"], frag


def test_dn1_p2_excluye_no_roles():
    """P2: sin rol del léxico no hay señal."""
    for frag in ("el técnico real arregló el equipo",
                 "un falso testigo del hecho",
                 "un falso amigo me escribió"):
        a = analizar_reporte(f"Reporto que {frag}.")
        assert "engano" not in a["seniales"], frag


def test_dn1_p3_apocrifo_contextual():
    """P3′: «apócrifo» con contexto de vector, entidad o instrumento."""
    for frag in ("un correo apócrifo de la dirección",
                 "un formulario con membrete apócrifo de RRHH"):
        a = analizar_reporte(f"Llegó {frag}.")
        assert "engano" in a["seniales"], frag


def test_dn1_p3_excluye_sin_contexto():
    """P3′: «apócrifo» sin contexto reconocible no dispara."""
    for frag in ("un documento oficial firmado",
                 "la teoría resultó apócrifa",
                 "un escrito apócrifo sin firma"):
        a = analizar_reporte(f"Presentaron {frag}.")
        assert "engano" not in a["seniales"], frag


def test_dn1_p4_vector_trucho():
    """P4: «<vector> trucho» — fabricación del canal."""
    for frag in ("un mail trucho del organismo",
                 "un SMS trucho pidió el CUIL"):
        a = analizar_reporte(f"Le llegó {frag}.")
        assert "engano" in a["seniales"], frag


def test_dn1_p4_excluye_software():
    """P4: «trucho» como piratería de software no es engaño."""
    for frag in ("una versión trucha de Windows",
                 "un software trucho"):
        a = analizar_reporte(f"Instaló {frag}.")
        assert "engano" not in a["seniales"], frag


def test_dn1_p5_supuesto_rol():
    """P5: «supuesto <rol>» — suplantación sospechada por el denunciante."""
    for frag in ("un supuesto proveedor pidió cambiar el CBU",
                 "llamó un supuesto técnico"):
        a = analizar_reporte(f"Reporto: {frag}.")
        assert "engano" in a["seniales"], frag


def test_dn1_p5_excluye_hipotetico_y_cosas():
    """P5: «supuesto» hipotético o aplicado a cosas no dispara."""
    for frag in ("en el supuesto de que falle el servidor",
                 "la supuesta deuda quedó saldada",
                 "el supuesto caso no se dio"):
        a = analizar_reporte(f"Verificar: {frag}.")
        assert "engano" not in a["seniales"], frag


def test_dn1_p6_excluido():
    """P6 quedó fuera del primer incremento: enmascaramiento de
    objetos («archivo que simulaba ser») no es suplantación de emisor."""
    a = analizar_reporte(
        "Ejecutó un archivo que simulaba ser un memo interno.")
    assert "engano" not in a["seniales"]


def test_dn1_corpus_real_suplantacion():
    """Texto real del corpus (SIN-000849): falso empleado + pedido."""
    a = analizar_reporte(
        "Un falso empleado del banco me pidió el PIN en el cajero.")
    assert "engano" in a["seniales"]
    assert a["phishing"] is not None


@pytest.mark.xfail(strict=True, reason=(
    "Limitación documentada DN-1: «engano» no pertenece a "
    "_SENIALES_NEGABLES — la negación del vector falso afirma la "
    "señal igual. A corregir en una etapa dedicada."))
def test_dn1_limite_negacion_engano():
    """Límite conocido: «no recibí ningún correo falso» no debería
    afirmar engaño. Documentado, no corregido en DN-1."""
    a = analizar_reporte("No recibí ningún correo falso del banco.")
    assert "engano" not in a["seniales"]


# --- DN-1: regresión sobre casos documentados del corpus ---------------
# Estas pruebas fijan el comportamiento APROBADO de DN-1/ALT-C: los
# bloques firmes delgados, los casos de causalidad discutible y las
# exclusiones quedan registrados como decisiones, no como defectos.
# NOTA: son casos SINTÉTICOS inspirados en los registros citados —
# fragmentos recortados, no reproducciones literales de los textos
# del corpus; la verificación integral de esos registros se hizo por
# medición sobre textos completos (docs/10, §7).

_DIMS_PHISHING = ("modalidades", "canal", "recurso",
                  "estrategia_segmentacion", "tecnicas", "suplantacion",
                  "objetivo", "accion_solicitada", "informacion_buscada",
                  "resultado_observado")


def test_dn1_reg_firmes_sin_dimensiones():
    """Los 6 registros none->firme sin dimensiones (limitación 1):
    engaño afirmado sin características extraíbles — comportamiento
    aceptado de la regla engano->firme."""
    textos = {
        "SIN-000137": ("anduvo un supuesto auditor por todas las "
                       "oficinas de la muni hablando con la gente"),
        "SIN-000183": ("un supuesto empleado del portal me había "
                       "pedido por teléfono que aceptara la "
                       "vinculación"),
        "SIN-000298": ("originado en una notebook de un falso auditor "
                       "y favorecido por carpetas compartidas abiertas"),
        "SIN-002148": ("le llegó una carta falsa del municipio"),
        "SIN-002171": ("Un falso empleado en el kiosco del municipio "
                       "usó una falla"),
        "SIN-003563": ("una nota en papel, firmada por un supuesto "
                       "estudio contable"),
    }
    for rid, frag in textos.items():
        a = analizar_reporte(frag)
        assert "engano" in a["seniales"], rid
        assert a["phishing"] is not None, rid
        assert a["phishing"].get("estado", "firme") == "firme", rid
        vacias = [d for d in _DIMS_PHISHING if a["phishing"].get(d)]
        assert vacias == [], (rid, vacias)


def test_dn1_reg_firmes_solo_suplantacion():
    """Los 18 registros none->firme solo con «suplantacion»
    (limitación 1): comportamiento aceptado. Casos sintéticos
    recortados: SIN-002050/002120/003151/003866 llevan «suplantacion»
    con el texto completo; aquí pueden quedar con dims vacías, por
    eso se acepta dims ⊆ {suplantacion} y no la igualdad."""
    textos = {
        "SIN-000090": "llamados de supuestos técnicos de informática",
        "SIN-000207": "un supuesto soporte nos pidio activar",
        "SIN-000258": "un falso técnico reinicié la cámara",
        "SIN-000970": "Un supuesto técnico usó la PC del aula",
        "SIN-001219": "un falso soporte",
        "SIN-001234": "un falso soporte activamos",
        "SIN-001235": "un falso soporte en el panel",
        "SIN-001437": "un falso técnico que fue a su casa",
        "SIN-001438": "un supuesto técnico de la provincia",
        "SIN-001667": "una aplicación web falsas de una aseguradora",
        "SIN-002043": "un supuesto técnico del proveedor vino",
        "SIN-002050": "Una falsa empleada de compras vino",
        "SIN-002120": "un supuesto asesor pidiendo aprobar",
        "SIN-002197": "Un falso proveedor de las pizarras",
        "SIN-002989": "el supuesto proveedor de la terminal",
        "SIN-003151": "Un supuesto empleado de compras",
        "SIN-003866": "un supuesto inspector estuvo en la sucursal",
        "SIN-004034": "Un supuesto técnico me quiso hacer correr",
    }
    for rid, frag in textos.items():
        a = analizar_reporte(frag)
        assert "engano" in a["seniales"], rid
        assert a["phishing"] is not None, rid
        assert a["phishing"].get("estado", "firme") == "firme", rid
        dims = {d for d in _DIMS_PHISHING if a["phishing"].get(d)}
        assert dims <= {"suplantacion"}, (rid, dims)


def test_dn1_reg_causalidad_discutible_es_firme():
    """Los 22 casos con suplantación sin inducción causal demostrada
    (limitación 4): la señal se afirma — firme — y la causalidad
    queda para revisión humana (relaciones solo coocurrencia).
    Casos sintéticos recortados: la verificación integral de los 22
    registros y sus relaciones se hizo por medición sobre textos
    completos (docs/10, §7), no por estas pruebas."""
    textos = {
        "SIN-000205": "un supuesto soporte nos pidio activar",
        "SIN-000293": "Un falso técnico, al que yo me negué a ayudar",
        "SIN-000297": "una notebook que un supuesto auditor conectó",
        "SIN-000298": "una notebook de un falso auditor",
        "SIN-000299": "la notebook de un supuesto auditor",
        "SIN-000301": "un falso técnico de impresoras que manipuló",
        "SIN-000302": "un supuesto tecnico de las impresoras",
        "SIN-000319": "un supuesto técnico de la empresa de internet",
        "SIN-000338": "Un falso viajante conectó él mismo un pendrive",
        "SIN-000380": "una notebook que conectó un supuesto técnico",
        "SIN-000381": "la notebook de un falso técnico",
        "SIN-001445": "Un falso asesor con claves filtradas",
        "SIN-002175": "Un falso proveedor se conectó remoto",
        "SIN-002197": "Un falso proveedor de las pizarras",
        "SIN-002199": "Un falso empleado intentó entrar",
        "SIN-002268": "Un falso técnico entró y dejó un sitio",
        "SIN-002269": "un falso tecnico del ministerio se metio",
        "SIN-002336": "Un supuesto encargado de la tienda me indicó",
        "SIN-002371": "un falso técnico conectó un aparato al cajero",
        "SIN-003433": "un pendrive de un supuesto proveedor",
        "SIN-003440": "Un falso técnico entró, porque no tiene llave",
        "SIN-000207": "un supuesto soporte nos pidio activar",
    }
    for rid, frag in textos.items():
        a = analizar_reporte(frag)
        assert "engano" in a["seniales"], rid
        # DF-4: ninguna relación automática afirma causalidad.
        for r in a["categorias_relacionadas"]:
            assert r["tipo"] == "coocurrencia", (rid, r["tipo"])


def test_dn1_reg_exclusiones_aprobadas():
    """Exclusiones del incremento (limitación 6): P6 y los tres
    «aviso falso» del corpus no producen señal."""
    textos = {
        "SIN-000281": ("un archivo que simulaba ser un memo interno "
                       "y que estaba en una carpeta de red"),
        "SIN-001881": "un aviso falso dentro de la app de turnos",
        "SIN-001958": "un aviso falso dentro de la app web de la tienda",
        "SIN-002531": "Aviso falso en la app web del colegio",
    }
    for rid, frag in textos.items():
        a = analizar_reporte(frag)
        assert "engano" not in a["seniales"], rid


def test_dn1_reg_terminos_ampliados():
    """Léxico ampliado con evidencia de corpus: «mutual»,
    «cooperativa» en roles y «membrete» como instrumento en P3′."""
    positivos = {
        "falsa_mutual": "SMS de una falsa mutual pidiendo instalar",
        "supuesta_mutual": "la app web de una supuesta mutual",
        "mutual_apocrifa": "llamadas de una mutual apócrifa",
        "supuesta_cooperativa": "el sitio de una supuesta cooperativa",
        "membrete_apocrifo": "un formulario con membrete apócrifo",
    }
    for nombre, frag in positivos.items():
        a = analizar_reporte(frag)
        assert "engano" in a["seniales"], nombre
