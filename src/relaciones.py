"""Análisis textual determinista del reporte — relaciones, modalidad de
phishing e indicadores para la ficha de triaje.

Esta capa **no es una predicción del modelo**: aplica patrones léxicos
documentados sobre el texto crudo para detectar señales de las
condiciones de cada categoría (``docs/02``) y explicar posibles
vínculos entre ellas. Todo resultado lleva ``origen:
"analisis_textual"`` — la ficha lo distingue claramente de la
predicción del clasificador y de las relaciones confirmadas durante la
revisión humana (``origen: "revision_humana"``).

Reglas honestas:

- Solo se afirma lo que el texto evidencia: cada señal conserva el
  fragmento que la justificó (``evidencia``).
- Campos sin evidencia quedan ``"no_determinado"`` — nunca se infiere
  ni se rellena.
- Se respetan las reglas de categorías secundarias de ``docs/02``
  §6.2: la degradación que coocurre con malware NO se registra
  como categoría relacionada R5 (posible efecto — vínculo causal
  a confirmar en revisión —, no una condición aparte); el engaño
  usado solo para obtener acceso no justifica R3 (el pago no se
  presume).
- Las relaciones automáticas se declaran ``coocurrencia``: la
  causalidad (``mecanismo``/``consecuencia``/``efecto``) solo la
  confirma la revisión humana.
- Nada de esto alimenta la clasificación del modelo ni la prioridad:
  es información derivada solo para la comprensión del analista.

Taxonomía de phishing (ampliación 01/12 — definiciones en
``docs/09_taxonomia_phishing.md``, con fuentes MITRE ATT&CK T1566,
T1557, CISA, ENISA y Disposición 3/2023 [G]): no todas las formas son
equivalentes — se separan en dimensiones:

- ``modalidades``: forma del vector (email, smishing, vishing,
  llamada automatizada, quishing, mensajería, redes sociales,
  presencial).
- ``estrategia_segmentacion``: phishing_masivo / spear_phishing /
  whaling — SOLO con evidencia de segmentación (whaling exige
  objetivo jerárquico explícito; spear exige personalización).
- ``tecnicas``: enlace_fraudulento, adjunto_malicioso,
  malware_como_carga, clone_phishing, pharming (redirección sin clic —
  nunca por URL sospechosa), angler_phishing, bec (suplantación
  organizacional + pedido económico — nunca por sola transferencia),
  consent_phishing (otorgamiento de permisos OAuth/app), aitm
  (intercepción de sesión/cookies a pesar del MFA).
- ``indicios``: señales débiles que NO alcanzan para identificar —
  se muestran diferenciadas (adjunto mencionado, llamada mencionada,
  URL sospechosa, transferencia mencionada).
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Vocabularios de señales (evidencia textual, en español del dominio)
# ---------------------------------------------------------------------------

#: Vectores de comunicación y roles/entidades suplantables (DN-1).
#: Compartidos por los patrones contextuales de ``engano``: toda
#: marca adjetiva de suplantación/fabricación exige contexto de
#: vector o de rol — «falso» y «supuesto» desnudos nunca habilitan
#: la señal.
_LEX_VEC_ENGANO = (
    r"correo|mail|e-?mail|mensaje|sms|whatsapp|llamada|llamado|"
    r"notificaci[oó]n|comunicaci[oó]n|nota|carta|folleto|factura|"
    r"sitio|web|p[aá]gina|aplicaci[oó]n|app|perfil|remitente")
#: «aviso», «tarjeta» y «cuenta» quedan fuera de «vector falso» por
#: sus otros sentidos (falsa alarma, tarjeta clonada, cuenta de
#: prueba); sí son contexto válido de «apócrifo», que solo significa
#: falsificado.
_LEX_VEC_AMBIG = r"aviso|tarjeta|cuenta"
_LEX_VEC_TRUCHO = (
    r"correo|mail|mensaje|sms|whatsapp|sitio|p[aá]gina|perfil|"
    r"cuenta|llamada")
_LEX_ROL_ENGANO = (
    r"agente|emplead[oa]s?|t[eé]cnico[a-z]*|tutor|proveedor[a-z]*|"
    r"soporte|asesor[a-z]*|vendedor[a-z]*|comprador[a-z]*|"
    r"funcionario[a-z]*|inspector[a-z]*|auditor[a-z]*|representante|"
    r"ejecutivo[a-z]*|cobrador|gestor|operario|encargado|gerente|"
    r"jef[ea]s?|director[a-z]*|mesa de ayuda|cl[ií]nica|banco|"
    r"cooperadora|tesorer[ií]a|contador[a-z]*|viajante|fot[oó]grafo|"
    r"cliente|compañero|familiar|rrhh|empresa|distribuidora|organismo|"
    r"ministerio|estudio|editorial|financiera|municipio|"
    r"inform[aá]tica|tienda|gremio|[aá]rea|entidad|mutual|cooperativa")

#: Marcadores de texto: ``regex → fragmento de evidencia``.
PATRONES_SENIAL = {
    # Engaño / suplantación / canal fraudulento — condición R4.
    "engano": [
        r"phishing", r"suplantaci[oó]n", r"como si fuera", r"sitio (?:falso|trucho|falso igual)",
        r"p[aá]gina igual", r"p[aá]gina (?:falsa|trucha)", r"logo del banco",
        r"logo de", r"cartel.*p[aá]gina", r"engañ[ao]", r"engañ[aoó]nos",
        r"mensaje.*del banco", r"correo.*del banco", r"whatsapp.*del banco",
        r"mail.*del proveedor", r"correo.*del proveedor", r"whatsapp.*del proveedor",
        r"carta con el logo", r"folleto.*cooperadora", r"anuncio",
        r"verificar (?:el |la |tu )?(?:turno|cuenta|identidad|datos)",
        r"enlace.*(?:verificar|confirmar|actualizar)",
        r"ped[ií](?:a|a|eron)?.*(?:credencial|contraseñ|clave|c[oó]digo|datos)",
        r"pidieron.*(?:credencial|contraseñ|clave|datos)",
        r"(?:link|enlace) (?:sospechoso|falso|trucho)",
        r"(?:sms|mensaje).*(?:enlace|link)",
        # Formas impersonativas frecuentes del corpus (fase 1, obj. C.8):
        # "se hacía pasar por", "diciendo ser", "se presentó como",
        # sitios que copian/imitan el legítimo.
        r"se hac[ií]a pasar", r"haci[eé]ndose pasar", r"se hizo pasar",
        r"pas[áa]ndose (?:por|de)", r"diciendo ser", r"dec[ií]a[n]? ser",
        r"se present[oó] como", r"fingiendo ser",
        r"sitio (?:que )?(?:copia|imita)", r"p[aá]gina (?:que )?(?:copia|imita)",
        r"p[aá]gina parecida", r"sitio parecido", r"igual a la real",
        r"imita(?:ba|do|r)? (?:al|a la|el) ",
        # DN-1: marcas adjetivas de suplantación/fabricación —
        # siempre ligadas a un vector de comunicación o a un
        # rol/entidad; sin P6 («simulaba ser» = enmascaramiento, no
        # suplantación) ni «aviso/tarjeta/cuenta falso» en P1′
        # (sentidos ajenos al engaño comunicativo).
        rf"\b(?:{_LEX_VEC_ENGANO})s?\s+fals[oa]s?\b",
        rf"\bfals[oa]s?\s+(?:{_LEX_ROL_ENGANO})\b",
        rf"\b(?:{_LEX_VEC_ENGANO}|{_LEX_VEC_AMBIG}|"
        rf"{_LEX_ROL_ENGANO}|membrete|memor[aá]ndum|formulario|"
        rf"documento)s?(?:\s+\w+){{0,2}}?\s+ap[oó]crif[oa]s?\b",
        rf"\b(?:{_LEX_VEC_TRUCHO})s?\s+truch[oa]s?\b",
        rf"\bsupuest[oa]s?\s+(?:{_LEX_ROL_ENGANO})\b",
    ],
    # Acciones de un tercero sobre la cuenta/equipo — condición R2.
    "accion_tercero": [
        r"entr[oó](?: ?[^ ]*){0,4} (?:cuenta|sistema|equipo|navegador|administrador)",
        r"accedi[oó]", r"acceso remoto", r"control remoto", r"sesi[oó]n remota",
        r"inici[oó] sesi[oó]n", r"inicio de sesi[oó]n",
        r"operaciones? (?:que )?(?:no |sin )?(?:hicimos?|pedimos?|autorizamos?)?",
        r"compras? (?:que )?no (?:hice|hicimos)", r"transferencias? (?:que )?no",
        r"cargos? (?:que )?no", r"cobr[oó] (?:sesiones|duplicad|todo)",
        r"us[oó] (?:el|la|mi|su)? ?(?:acceso|cuenta|usuario|credencial)",
        r"tercero.*(?:accedi|entr|us|movi|explot)",
        r"explot[oó].*(?:sistema|error|acceso)",
        r"alguien (?:entr|accedi|movi|retir|cobr|us)",
        r"un usuario interno.*(?:abusando|abus)",
        r"movi[oó] (?:dinero|plata|fondos)",
        r"cambi[oó].*(?:contraseñ|clave|datos|configuraci)",
        r"intentos? de (?:acceso|inicio de sesi[oó]n|autenticaci)",
        r"credenciales (?:filtradas|robadas|obtenidas)",
        r"robo de (?:sesi[oó]n|cookies|credenciales)",
    ],
    # Engaño orientado al pago/entrega — condición R3.
    "pago_fraude": [
        # \b por la izquierda: «apagó»/«propagó» no son pagos (DF-5)
        r"\bpagu[eé]", r"\bpag[oó]", r"transfer[ií]", r"transfiri[oó]",
        r"transferencia", r"dep[oó]sito", r"cuota", r"aporte",
        r"premio", r"beneficio", r"devoluci[oó]n", r"reembolso",
        r"cobraron", r"cobr[oó]", r"facturaci[oó]n duplicada",
        r"sesiones duplicadas", r"perdi[oó] plata", r"perd[ií] plata",
        r"robaron (?:dinero|plata)", r"estafa", r"fraude",
        r"pedir.*(?:pagar|pago|transferencia|plata|dinero)",
        r"pidieron.*(?:pagar|pago|aporte|cuota)",
        r"(?:compra|cargo|d[eé]bito).*(?:no )?(?:reconocid|hice)?",
    ],
    # Código malicioso — condición R1.
    "malware": [
        # \b: «antivirus» no afirma la presencia de malware (DF-3)
        r"malware", r"ransomware", r"troyano", r"\bvirus\b",
        r"archivo malicioso", r"adjunto malicioso", r"software malicioso",
        r"malicioso", r"infectad", r"encryptad|encriptad",
        r"descarg[oó] (?:un )?(?:archivo|programa|adjunto)",
        r"instal[oó].*(?:malicioso|virus|programa raro)",
        r"ejecut[oó].*(?:malicioso|script|c[oó]digo)",
    ],
    # Degradación / caída del servicio — condición R5.
    "indisponibilidad": [
        r"se cay[oó]", r"ca[ií]da", r"fuera de servicio",
        r"no responde", r"indisponible", r"degradaci[oó]n",
        # \b: «violento»/«fraudulento» no son indisponibilidad (DF-5)
        r"degradad", r"servicio afectado", r"\blent[oa]s?\b|lentitud",
        r"cortes? (?:de energ[ií]a|del servicio)", r"no funciona",
        r"qued[oó] (?:ca[ií]do|fuera)", r"propag[oó].*(?:red|equipos)",
    ],
    # Revelación de datos — evidencia de objetivo del engaño.
    "datos_expuestos": [
        r"datos.*(?:expuestos|abiertos|accesibles|filtrad)",
        r"(?:credenciales|contraseñ|clave|c[oó]digo|n[uú]mero de tarjeta|datos)",
        r"token", r"2fa|mfa|verificaci[oó]n en dos pasos",
    ],
}

#: Medio de entrega del engaño → (canal, modalidad). La modalidad es
#: la forma reconocida del vector (ATT&CK T1566 describe «vishing»,
#: «via service», etc.); el canal es el medio genérico.
PATRONES_CANAL_PHISHING = [
    # (canal, modalidad, patrones)
    ("correo",        "email_phishing",
     [r"correo", r"mail", r"e-?mail", r"bandeja de entrada"]),
    ("sms",           "smishing",
     [r"\bsms\b", r"mensajes? de texto", r"mensajito"]),
    # Vishing: la llamada debe ser el vector del engaño, no cualquier
    # mención telefónica (regla de evidencia §3). Se reconocen las
    # construcciones entrantes frecuentes del corpus («me llamó un
    # hombre diciendo ser…», «una llamada de alguien que se
    # presentaba», «llamó a la línea interna»). No se matchea la
    # llamada saliente de la víctima («llamé al banco»).
    ("llamada_voz",   "vishing",
     [r"llamaron? (?:como si|del|de|diciendo|haci[eé]ndose)",
      r"llamada.*(?:banco|soporte|empresa|verificar|ped[ií]|clav|c[oó]digo|dato|cuenta|urgente)",
      r"por tel[eé]fono.*(?:ped[ií]|solicit|pidieron|clav|c[oó]digo|verificar|dato|transfer)",
      r"me llamaron(?! la atenci[oó]n)",
      r"voz.*(?:ped[ií]a|solicitaba|haci[eé]ndose)",
      # (?! la atención): «le llamó la atención» no es una llamada (DF-5)
      r"\b(?:me|le|lo|la|nos|les) llam[oó](?! la atenci[oó]n)",
      r"llam[oó] (?:un|una|alguien|una persona|un hombre|una mujer|un tipo)",
      r"llam[oó] a (?:la l[ií]nea|el interno|mi (?:n[uú]mero|celular|tel[eé]fono))",
      r"(?:recib[ií]|recibieron|atend[ií]) una llamada",
      r"llamada (?:telef[oó]nica )?(?:de|de parte de) (?:alguien|una persona|un )",
      r"una llamada de alguien", r"llamada telef[oó]nica a"]),
    # Llamadas automatizadas / mensajes de voz (robocalls).
    ("llamada_voz",   "llamada_automatizada",
     [r"llamada (?:grabada|autom[aá]tica|robotizada|pregrabada)",
      r"mensaje de voz", r"voz (?:automatizada|grabada|rob[oó]tica)",
      r"contestador", r"robocall", r"marcador autom[aá]tico"]),
    ("mensajeria",    "mensajeria",
     [r"whatsapp", r"telegram", r"mensajer[ií]a",
      r"mensaje (?:de|por) (?:whatsapp|telegram|messenger)",
      r"messenger", r"chat"]),
    ("redes_sociales", "redes_sociales",
     [r"instagram", r"facebook", r"redes sociales",
      r"tiktok", r"twitter", r"linkedin", r"red social"]),
    ("qr",            "quishing",
     [r"\bqr\b", r"c[oó]digo qr", r"escane[ao]"]),
    # Presencial: contacto cara a cara — carta, folleto, visita, o la
    # aproximación física frecuente del corpus («se acercó una mujer
    # con chaleco y credencial», «apareció un tipo con tarjeta
    # colgada», «nota impresa debajo de la puerta»).
    ("presencial",    "phishing_en_persona",
     [r"carta (?:con|en) el buz[oó]n", r"folleto", r"volante",
      # DF-5 (corregido): «se presentó» general, con exclusión de
      # SUJETOS NO HUMANOS (error, aviso, conexión…) — lista nega-
      # tiva, no lista de personas: así se conservan «se presentó
      # en <lugar> <alguien>», «presencialmente», «físicamente» y
      # «se presentó pidiéndome…», sin forzar listas de roles.
      r"cadete", r"en persona",
      r"se present[oó](?! (?:un|una|el|la|otr[oa]) (?:error|falla|"
      r"problema|aviso|pedido|conexi[oó]n|inconveniente|mensaje|"
      r"alerta|pantalla|ventana|reclamo|ca[ií]da|corte|demora|"
      r"solicitud|notificaci[oó]n))",
      r"vinieron? a", r"en la oficina",
      r"se acerc[oó]", r"se acercaron", r"apareci[oó] (?:un|una|alguien)",
      r"chaleco", r"credencial (?:del|de la|de un|de una|de)",
      r"mostr[oó] (?:una |su )?credencial", r"tarjeta colgada",
      r"uniforme",
      r"nota impresa", r"papel impreso", r"debajo de la puerta"]),
      # «en la fila/ventanilla/mostrador» ubicaban al DENUNCIANTE,
      # no al atacante — no son evidencia de presencia (DF-5)
]

#: Estrategia de segmentación — requiere evidencia explícita de
#: focalización; nunca se infiere del canal ni del contenido genérico.
#: NOTA whaling/spear: el cargo o nombre debe pertenecer a la
#: **víctima objetivo**, no al emisor suplantado («correo firmado por
#: el rector» es `suplantacion.superior_jerarquico`, no whaling —
#: corrección C.1/C.2 de fase 2). Las construcciones exigen que el
#: cargo aparezca como destinatario del mensaje/llamada.
PATRONES_ESTRATEGIA = [
    ("whaling",          # objetivo de alto perfil o jerárquico
     [r"(?:al|a la) (?:director|directora|gerente|presidente|presidenta|"
      r"rector|rectora|intendente|dueñ[oa]|contador general)"
      r"[^.]{0,30}(?:le |les )?(?:lleg[oó]|enviaron|escribieron|"
      r"mandaron|contactaron)",
      r"(?:le |les )?(?:lleg[oó]|enviaron|escribieron|mandaron|contactaron)"
      r"[^.]{0,30}(?:al|a la|para el|para la) (?:director|directora|"
      r"gerente|presidente|presidenta|rector|rectora|intendente|"
      r"dueñ[oa]|alta direcci[oó]n)",
      r"(?:v[ií]ctima|objetivo)[^.]{0,25}(?:director|gerente|ejecutiv|"
      r"alta direcci[oó]n|jerarqu)",
      r"apuntad[ao] a (?:la |el )?(?:direcci[oó]n|gerencia|alta direcci[oó]n)"]),
    ("spear_phishing",   # personalización dirigida a la VÍCTIMA —
                         # el nombre de la entidad suplantada no basta
     # DF-2: «dirigido a» un colectivo (toda la organización, la
     # gerencia, el equipo) no es personalización sobre la víctima
     [r"dirigid[ao] (?:espec[ií]fic|personalmente)",
      r"dirigid[ao] a (?!tod[oa]s?\b|vari[oa]s?\b|much[oa]s?\b|"
      r"nuestr[ao]s?\b|la (?:organizaci[oó]n|empresa|oficina|"
      r"gerencia|direcci[oó]n|cooperadora|cl[ií]nica|escuela|"
      r"municipalidad)|el (?:equipo|sector|personal|[aá]rea|"
      r"departamento)|l[oa]s (?:empleados|usuarios|clientes|socios|"
      r"docentes|proveedores|afiliados|pacientes|alumnos)|"
      r"(?:clientes|proveedores|empleados|usuarios|socios|docentes|"
      r"pacientes|alumnos|afiliados)\b)",
      r"apuntad[ao] a", r"personalizad",
      r"con (?:mi|su|tu) nombre", r"a (?:mi|su|tu) nombre",
      r"por (?:mi|su|tu) nombre",
      r"(?:sab[ií]a(?:n)?|mencionaba(?:n)?|conoc[ií]a(?:n)?) "
      r"(?:mi|su|tu|los) (?:nombre|datos|legajo|n[uú]mero|dni|cargo)",
      r"con (?:mis|sus|tus) datos",
      r"con datos (?:de la empresa|internos|del sector|personales|del organismo)"]),
    ("phishing_masivo",  # distribución indiscriminada declarada
     # DF-2: «campaña» (de vacunación, etc.) no demuestra envío
     # masivo — se exige distribución amplia o múltiples destinatarios
     [r"correo masivo", r"mensaje masivo",
      r"campaña (?:masiva )?de (?:correos|mails|mensajes|sms|"
      r"whatsapp|phishing|suplantaci[oó]n|estafas?)",
      r"a todos los (?:clientes|usuarios|empleados|socios)",
      r"enviaron a (?:muchos|varios)", r"gen[eé]rico",
      r"sin (?:ning[uú]n )?nombre", r"cadena de (?:correos|mensajes)"]),
]

#: Técnicas y variantes del engaño — no son modalidades ni canales:
#: describen el mecanismo técnico o la maniobra empleada.
PATRONES_TECNICAS_PHISHING = [
    ("enlace_fraudulento",
     [r"(?:link|enlace|url) (?:falso|trucho|sospechoso|malicioso)",
      r"tra[ií]a un (?:link|enlace)", r"con un (?:link|enlace)",
      r"enlace.*(?:verificar|confirmar|actualizar|entrar|pagar)",
      r"(?:link|enlace) (?:para|a) (?:entrar|ingresar|verificar|pagar)",
      r"puls[oó] (?:el|un) (?:link|enlace)"]),
    ("adjunto_malicioso",  # adjunto + evidencia de malicia/ejecución
     [r"adjunto.*(?:malicioso|virus|infectad|raro|extrañ)",
      r"(?:archivo|documento|factura) adjunt[ao].*(?:malici|virus|infect)",
      r"abr[ií](?:o|eron)? el adjunto.*(?:infect|virus|malici|apareci)",
      r"descarg[oó] (?:el |un )?adjunto.*(?:infect|virus|malici)",
      r"adjunto.*(?:ejecut|macros?|habilitar contenido)"]),
    ("clone_phishing",     # réplica de mensaje legítimo previo — NO un
                           # sitio/portal parecido («idéntico al portal»
                           # es typosquat, no clone; corrección C.4)
     [r"mismo (?:correo|mensaje|mail) (?:de|que) (?:siempre|antes|ayer)",
      r"id[eé]ntic[oa]s? (?:correo|mensaje|mail)",
      r"copia (?:exacta )?del (?:correo|mensaje|mail)",
      r"reenv[ií][aáo][^.]{0,25}(?:id[eé]ntic|mismo|igual|corregid)",
      r"(?:correo|mensaje|mail) de siempre pero",
      r"otro (?:link|enlace|adjunto) (?:distinto|cambiado)",
      r"(?:corrigiendo|correcci[oó]n de)[^.]{0,25}(?:enlace|link|adjunto)",
      r"versi[oó]n corregida", r"(?:link|enlace) corregido"]),
    ("pharming",           # redirección sin clic de la víctima
     [r"redireccion", r"me llev[oó] a (?:otra|una|la) p[aá]gina",
      r"escrib[ií] la (?:direcci[oó]n|p[aá]gina|web) (?:correcta|bien|de siempre)",
      r"apareci[oó] (?:otra|una) p[aá]gina", r"se abri[oó] otra p[aá]gina",
      r"entr[eé] a la p[aá]gina (?:oficial|correcta) y",
      # DF-2: la mención de DNS no basta — pharming exige envene-
      # namiento del DNS (en cualquier orden); una modificación
      # planificada del registro no es manipulación del destino
      r"envenen\w*.{0,25}dns",
      r"dns.{0,25}envenen\w*"]),
    ("angler_phishing",    # soporte falso por redes sociales
     # DF-2: la «x» informal (abreviatura de «por») no es la red
     # social — X solo con evidencia contextual de la plataforma
     [r"(?:soporte|atenci[oó]n|cuenta|perfil|ayuda).*(?:en|por|de) (?:twitter|instagram|facebook|x\.com|tiktok)\b",
      r"(?:soporte|atenci[oó]n|cuenta|perfil|ayuda|contacto|escribi[oó]).*(?:la )?(?:red social|plataforma) x\b",
      r"\bx\b.{0,15}(?:la )?red social",
      r"red social x\b",
      r"(?:twitter|instagram|facebook|tiktok|linkedin).*(?:soporte|atenci[oó]n|ayuda|me contact[oó]|me escribi[oó]|me respondi[oó])",
      r"perfil falso", r"cuenta (?:falsa|de soporte) en (?:redes|instagram|twitter|facebook)",
      r"comentario.*(?:respondieron|contactaron)"]),
    ("consent_phishing",   # otorgamiento de permisos a app/OAuth —
                           # exige el pedido de PERMISOS explícito; el
                           # acceso a una app no basta (corrección C.3:
                           # «app igual a la real… el acceso a» era FP)
     [r"permisos? (?:de|a|para) (?:la |una )?(?:aplicaci[oó]n|app)",
      r"acept[eé] (?:los )?permisos", r"autoriz[eé] (?:la |una )?app",
      r"conced[ií](?:o|eron)? (?:permisos|acceso)",
      r"otorg[eéu](?:aron)? (?:permisos|acceso)",
      r"(?:aplicaci[oó]n|app).{0,30}(?:pidi[oó]|solicit[oó]|ped[ií]a) permisos",
      r"(?:pidi[oó]|solicit[oó]|ped[ií]a) permisos",
      r"\boauth\b"]),
    ("aitm",               # intercepción de sesión a pesar de MFA
     [r"pidi[oó] el c[oó]digo (?:en|dentro de) (?:el mismo|la misma|la) (?:sitio|p[aá]gina|pantalla)",
      r"c[oó]digo de verificaci[oó]n.*en (?:el|la) (?:sitio|p[aá]gina)",
      r"a pesar (?:de|del) (?:2fa|mfa|doble factor|verificaci[oó]n en dos pasos)",
      # DF-2: la sola mención de MFA/2FA no demuestra AiTM — se
      # exige intercepción o acceso a pesar del segundo factor
      r"sesi[oó]n (?:robada|secuestrada|interceptada)",
      r"cookies? (?:de sesi[oó]n|robada)", r"token de sesi[oó]n",
      r"sin que (?:llegara|llegara) (?:el|ning[uú]n) aviso"]),
]

#: BEC: suplantación organizacional + pedido económico/administrativo.
#: Exige AMBOS lados — una mención a transferencias no basta.
PATRONES_BEC_ROL = [
    r"jefe", r"gerente", r"director", r"proveedor", r"tesorer[ií]a",
    r"administraci[oó]n", r"contador", r"presidente", r"recursos humanos",
    r"rrhh", r"compras", r"el directorio",
]
PATRONES_BEC_PEDIDO = [
    r"transferencia", r"pago", r"cbu", r"alias", r"factura",
    r"cambio de (?:cuenta|cbu|datos bancarios)", r"dep[oó]sito",
    r"adelanto", r"honorarios", r"urgente.*pagar", r"pagar.*urgente",
]

#: Suplantación (a quién o a qué imitó el engaño).
PATRONES_SUPLANTACION = [
    ("entidad_financiera", [r"banco", r"tarjeta", r"cuenta bancaria", r"cajero",
                            r"cr[eé]dito", r"d[eé]bito", r"visa|mastercard",
                            r"billetera", r"mercado ?pago"]),
    ("proveedor_servicio", [r"proveedor", r"cooperadora", r"empresa de",
                            r"servicio (?:de|del)"]),
    ("soporte_interno",    [r"soporte", r"t[eé]cnico", r"mesa de ayuda",
                            r"help ?desk", r"administraci[oó]n"]),
    ("superior_jerarquico",[r"jefe", r"gerente", r"director", r"tesorer[ií]a",
                            r"contador", r"presidente", r"recursos humanos",
                            r"rrhh", r"rector", r"intendente", r"dueñ[oa]"]),
    ("institucion_publica",[r"organismo", r"municipal", r"hospital",
                            r"colegio", r"escuela", r"instituto",
                            r"gobierno", r"entes? p[úu]blicos?"]),
    ("plataforma_marca",   [r"mercado ?libre", r"netflix", r"amazon", r"google",
                            r"microsoft", r"paypal", r"tienda online",
                            r"aplicaci[oó]n", r"plataforma"]),
    ("contacto_conocido",  [r"contacto", r"familiar", r"amig[oa]", r"cliente",
                            r"compañ[ei]r[oa]", r"docente", r"colega"]),
]

#: Objetivo del engaño (qué busca provocar el atacante).
PATRONES_OBJETIVO = [
    ("revelar_credenciales", [r"credencial", r"contraseñ", r"clave",
                              r"usuario y (?:la )?clave", r"pin", r"token",
                              r"c[oó]digo (?:de|del) (?:token|verificaci)"]),
    ("revelar_datos",        [r"datos (?:personales|bancarios|de tarjeta)",
                              r"n[uú]mero de tarjeta", r"datos de la tarjeta",
                              r"documento|dni"]),
    ("ejecutar_pago",        [r"pagar", r"pago", r"cuota", r"aporte",
                              r"transferencia", r"dep[oó]sito", r"premio",
                              r"beneficio", r"cobro"]),
    ("ejecutar_accion",      [r"instalar", r"descargar", r"reinstalar",
                              r"abrir el enlace", r"entrar a", r"verificar",
                              r"actualizar", r"confirmar", r"permisos"]),
]

#: Acción solicitada concretamente a la víctima.
PATRONES_ACCION = [
    ("seguir_enlace",     [r"enlace", r"link", r"url", r"http", r"clic",
                           r"entrar a", r"ingresar a"]),
    ("verificar_datos",   [r"verificar", r"confirmar", r"actualizar",
                           r"validar", r"revisar"]),
    ("descargar_archivo", [r"descargar", r"adjunto", r"archivo",
                           r"instalar", r"reinstalar"]),
    ("responder_info",    [r"responder", r"contestar", r"enviar (?:los |los )?datos",
                           r"decir (?:el |la )?(?:c[oó]digo|clave|token)",
                           r"dictar", r"revelar"]),
    ("escanear_qr",       [r"\bqr\b", r"escane[ao]"]),
    ("realizar_pago",     [r"pagar", r"transferir", r"depositar",
                           r"aporte", r"cuota"]),
    ("otorgar_permisos",  [r"permisos", r"autorizar", r"aceptar.*acceso",
                           r"conceder"]),
]

#: Información o activo concreto que busca el engaño.
PATRONES_INFO_BUSCADA = [
    ("credenciales",          [r"credencial", r"usuario", r"contraseñ",
                               r"clave", r"pin"]),
    ("codigo_verificacion",   [r"c[oó]digo (?:de|del|num[eé]rico|de seguridad)",
                               r"token", r"2fa", r"mfa",
                               r"verificaci[oó]n en dos pasos"]),
    ("datos_financieros",     [r"tarjeta", r"\bcbu\b", r"alias", r"cvv",
                               r"cuenta bancaria", r"n[uú]mero de cuenta",
                               r"vencimiento"]),
    ("datos_personales",      [r"\bdni\b", r"documento", r"datos personales",
                               r"direcci[oó]n", r"fecha de nacimiento"]),
    ("acceso_sesion",         [r"sesi[oó]n", r"cookies?", r"token de acceso",
                               r"permisos", r"acceso a la (?:cuenta|app)"]),
    ("dinero_pago",           [r"pago", r"transferencia", r"dep[oó]sito",
                               r"plata|dinero", r"cuota", r"aporte",
                               r"premio", r"beneficio"]),
]

#: Resultado observado sobre la víctima — solo lo que el texto afirma.
PATRONES_RESULTADO = [
    ("entrego_informacion",   [r"ingres[eé] (?:los |mis |sus )?datos",
                               r"puse (?:la|mi|su) (?:contraseñ|clave|usuario)",
                               r"le (?:di|pas[eé]) (?:el|la|mis|los|su)",
                               r"respond[ií] con", r"cargu[eé] (?:los|mis|sus)",
                               r"complet[eé]", r"dict[eé]", r"revel[eé]"]),
    ("pago_realizado",        # (?<!no ): la negación no es pago realizado
                              # (?<!se ): «que se pague» es solicitud,
                              # no pago realizado (DF-5)
                              [r"(?<!no )(?<!se )pagu[eé]\b", r"pagamos\b", r"pagaron\b",
                               # \b: «transferir» (solicitud) no es
                               # pago realizado («transferí», «transfirió»)
                               r"(?<!no )transfer[ií]\b", r"(?<!no )transfiri[oó]\b",
                               r"(?<!no )deposit[eé]\b", r"(?<!no )abon[eé]\b",
                               r"abonamos\b",
                               r"gir[eé]", r"mand[eé] (?:plata|dinero)",
                               r"envi[eé] (?:plata|dinero|el pago|la transferencia)",
                               r"realiz[oó] (?:una |la |el )?(?:transferencia|pago|dep[oó]sito|operaci[oó]n)",
                               r"hice (?:el|la|una) (?:pago|dep[oó]sito|transferencia|giro)"]),
    ("descarga_ejecucion",    [r"descarg[uúeé]", r"instal[eé]",
                               r"abr[ií] el (?:archivo|adjunto)",
                               r"ejecut[eé]", r"escane[eé]"]),
    ("acceso_tercero",        [r"entr[oó] (?:a|en) (?:la|mi|su|el) (?:cuenta|sistema)",
                               r"tercero.*entr", r"sesiones? (?:desconocidas?|abiertas?)",
                               r"operaciones? (?:que )?no", r"cobr[oó]"]),
    ("sin_interaccion",       [r"no (?:abr[ií]|entré|respond[ií]|pagué|di|cargué)",
                               r"lo (?:borr[eé]|elimin[eé]|denunci[eé]|reporté)",
                               r"no di (?:el|la|los|mis)", r"no ca[ií]"]),
]

#: Señales débiles que no alcanzan para identificar — se informan como
#: indicio, nunca como modalidad/técnica (regla de evidencia §3).
PATRONES_INDICIOS = [
    ("llamada_mencionada",
     "llamada o teléfono mencionado sin evidencia de que sea el vector del engaño",
     [r"llamada", r"llamaron", r"tel[eé]fono", r"celular"]),
    ("adjunto_mencionado",
     "archivo adjunto mencionado sin evidencia de malicia",
     [r"adjunto", r"archivo", r"pdf", r"documento"]),
    ("url_sospechosa",
     "URL/enlace presente sin evidencia suficiente de fraude o redirección",
     [r"https?://", r"www\.", r"link", r"enlace", r"url"]),
    ("transferencia_mencionada",
     "referencia a pago/transferencia sin contexto BEC completo",
     [r"transferencia", r"cbu", r"pago", r"dep[oó]sito", r"factura"]),
]

#: Recurso o destino al que se dirige a la víctima — dimensión separada
#: del canal de contacto (fase 2, decisión B): «sitio web falso» o
#: «app que imita la real» son el DESTINO del engaño, no el medio de
#: entrega. El QR puede ser ambos: canal de entrega y recurso — se
#: registra en ambas dimensiones según corresponda.
PATRONES_RECURSO = [
    ("sitio_falso",
     [r"sitio (?:falso|trucho|que copia|que imita|parecido|clon)",
      r"p[aá]gina (?:falsa|trucha|que copia|que imita|parecida)",
      r"sitio.{0,15}(?:copia|imita)", r"p[aá]gina.{0,15}(?:copia|imita)",
      r"p[aá]gina igual", r"portal (?:falso|copiado|suplantado|que copia)",
      r"igual a la real", r"sale (?:arriba|primero) en (?:el )?buscador",
      r"aparece primero en (?:los |el )?buscadores"]),
    ("app_falsa",
     [r"app (?:falsa|trucha|igual a la real|que copia|que imita)",
      r"aplicaci[oó]n (?:falsa|trucha|que copia|que imita|igual)",
      r"una app igual a la real"]),
    ("cuenta_perfil_falso",
     [r"cuenta falsa", r"perfil falso", r"casilla (?:falsa|rara)",
      r"cuenta que se hac[ií]a pasar", r"desde una direcci[oó]n que no"]),
    ("qr",
     [r"\bqr\b", r"c[oó]digo qr"]),
]

#: Indicadores estructurados (extraídos del texto, no inferidos).
PATRONES_INDICADORES = [
    ("url",          [r"https?://[^\s)\]]+", r"www\.[^\s)\]]+"]),
    ("correo",       [r"[\w.+-]+@[\w-]+\.[\w.]+"]),
    ("telefono",     [r"(?:\+?\d{2,3}[ -]?)?\(?\d{2,4}\)?[ -]?\d{3,4}[ -]?\d{3,4}"]),
    ("mencion_qr",   [r"\bqr\b", r"c[oó]digo qr"]),
    ("mencion_canales", [r"whatsapp", r"telegram", r"sms", r"correo", r"mail",
                         r"llamada", r"llamo", r"instagram", r"facebook"]),
    ("mencion_dinero",  [r"\bpagu[eé]", r"\bpag[oó]", r"transferencia", r"dep[oó]sito",
                         r"plata|dinero|plataforma de pago", r"cobr",
                         r"premio|beneficio", r"cuota|aporte"]),
    ("mencion_credenciales", [r"credencial", r"contraseñ", r"clave", r"pin",
                              r"token", r"usuario", r"sesi[oó]n"]),
    ("mencion_malware", [r"malware", r"ransomware", r"virus", r"troyano",
                         r"malicioso", r"adjunto", r"archivo"]),
]


# ---------------------------------------------------------------------------
# Utilidades de detección
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Negación contextual (DF-3)
# ---------------------------------------------------------------------------
#
# Un resultado/observación solo se afirma si el texto lo declara
# (docs/02 §6.3, docs/09 §3): una mención negada no es evidencia y
# la incertidumbre no equivale a negación ni a afirmación. La
# negación tiene alcance de cláusula: no se extiende a toda la
# oración ni al reporte.

#: Negadores que convierten la mención en declarada como no
#: ocurrida («no pagué», «ningún correo», «sin aviso», «nunca lo
#: instalé», «nadie pagó», «ni mensaje», «jamás», «tampoco»).
# O2: los negadores sentenciales niegan la afirmación en su
# cláusula; «sin» solo niega su complemento (sustantivo o infini-
# tivo: «sin pago confirmado», «sin ejecutar el archivo») — nunca
# un verbo conjugado posterior («sin querer instalé», «sin du-
# darlo pagué», «sin permiso entró» afirman el hecho).
_PATRON_NEGADOR = re.compile(
    r"\b(?:no|ni|ning[uú]n[oa]?|nunca|nadie|tampoco|jam[aá]s)\b",
    re.IGNORECASE)
_PATRON_SIN = re.compile(r"\bsin\b", re.IGNORECASE)

#: Desinencias verbales inequívocas (pretérito tónico é/í/ó,
#: -aste/-iste/-amos/-imos/-aron/-ieron/-eran/-aran/-aban/-ían
#: e irregulares frecuentes): un fragmento que contiene un
#: verbo conjugado afirma el hecho y no puede ser complemento
#: de «sin». Palabras funcionales («de», «que», «se», «me») y
#: sustantivos («aporte», «mensaje», «clave») no cuentan — la
#: «e»/«i»/«o» sin tilde no es marca de conjugación (O2).
_PATRON_VERBO_CONJUGADO = re.compile(
    r"\w*(?:[éíó]|aste|iste|amos|imos|aron|ieron|eran|aran|"
    r"aban|íamos|ías|ían)|puse|hice|dije|tuve|supe|estuve|"
    r"estuvo|hizo|dio|traje|fui|vi|di",
    re.IGNORECASE)

#: Expresiones de incertidumbre: el texto declara no saber/no
#: recordar — el hecho queda indeterminado, no afirmado ni negado.
_PATRON_INCERTIDUMBRE = re.compile(
    r"\b(?:no s[eé] si|no sab\w+|no recuerd\w+|no me acuerdo|"
    r"no estoy segur\w+|no estamos segur\w+|no tenemos certeza|"
    # O1: «desconocido» es adjetivo («un número desconocido»),
    # no incertidumbre — solo las formas verbales de desconocer
    # («desconocemos si el pago se realizó»).
    r"no consta|no queda claro|desconoc(?!id[oa]s?\b|imiento\b)\w+)\b",
    re.IGNORECASE)

#: Límites de cláusula: la negación no cruza puntuación fuerte ni
#: los contrastes «pero», «aunque», «sino» — «no lo instalé, pero…»
#: no niega lo afirmado después del «pero».
_PATRON_LIMITE_CLAUSULA = re.compile(
    r"[.;:,!?\n]|\b(?:pero|aunque|sino|y despu[eé]s|luego)\b",
    re.IGNORECASE)

#: Señales a las que se aplica la guarda de negación: la mención
#: negada («no detectó ningún virus», «no pagué») no es evidencia.
#: Excluidas a propósito ``indisponibilidad`` y ``accion_tercero``:
#: «no responde» / «operaciones que no hicimos» son afirmaciones.
_SENIALES_NEGABLES = frozenset({"malware", "pago_fraude"})

#: Resultados observados que exigen afirmación: se descartan ante
#: negación y ante incertidumbre (§6.3 — solo lo declarado).
_RESULTADOS_NEGABLES = frozenset(
    {"pago_realizado", "descarga_ejecucion", "entrego_informacion"})


def _contexto_negacion(texto: str, inicio: int,
                       fragmento: str = "", ventana: int = 3) -> str | None:
    """Contexto de negación de la cláusula previa a ``inicio``.

    - ``"negado"``: hay un negador dentro de las ``ventana``
      palabras previas de la misma cláusula («no hubo ningún…»).
    - ``"incertidumbre"``: la cláusula declara no saber o no
      recordar («no recuerdo si…») — indeterminado, no negado.
    - ``None``: contexto afirmativo.

    La incertidumbre se evalúa antes porque un «no sé si» no debe
    tratarse como «no» (la incertidumbre no es una negación).
    """
    clausula = texto[max((m.end() for m in _PATRON_LIMITE_CLAUSULA
                          .finditer(texto[:inicio])), default=0):inicio]
    if _PATRON_INCERTIDUMBRE.search(clausula):
        return "incertidumbre"
    tramo = " ".join(re.findall(r"\w+", clausula)[-ventana:])
    if _PATRON_NEGADOR.search(tramo):
        return "negado"
    if not _PATRON_SIN.search(tramo):
        return None
    # «sin» niega su complemento; si el fragmento contiene un verbo
    # conjugado el hecho está afirmado y no es complemento (O2).
    if any(_PATRON_VERBO_CONJUGADO.fullmatch(w)
           for w in re.findall(r"\w+", fragmento)):
        return None
    return "negado"


def _coincidencias(texto: str, patrones: list[str],
                   excluir: str | None = None) -> list[str]:
    """Devuelve los fragmentos de ``texto`` que matchean ``patrones``.

    Ordenados por posición de aparición; cada fragmento es la evidencia
    textual que justificó la señal (trazabilidad hacia el analista).

    ``excluir`` (DF-3): ``"negadas"`` descarta coincidencias en
    contexto negado; ``"negadas_o_inciertas"`` descarta además las
    de contexto de incertidumbre — para campos que solo afirman lo
    declarado (``resultado_observado``).
    """
    hallazgos = []
    for patron in patrones:
        for m in re.finditer(patron, texto, flags=re.IGNORECASE):
            if excluir:
                ctx = _contexto_negacion(texto, m.start(), m.group(0))
                if ctx == "negado" or (
                        ctx == "incertidumbre" and
                        excluir == "negadas_o_inciertas"):
                    continue
            fragmento = m.group(0).strip()
            if fragmento and fragmento.lower() not in (
                    h.lower() for h in hallazgos):
                hallazgos.append(fragmento)
    return hallazgos


def _seniales(texto: str) -> dict[str, list[str]]:
    """Señales por clase de condición: nombre → fragmentos de evidencia.

    ``malware`` y ``pago_fraude`` descartan menciones negadas (DF-3);
    el resto no — su definición contiene negaciones afirmativas.
    """
    return {nombre: _coincidencias(
                texto, patrones,
                "negadas" if nombre in _SENIALES_NEGABLES else None)
            for nombre, patrones in PATRONES_SENIAL.items()}


def _primero(patrones_valor, texto: str, campo: str = "no_determinado") -> str:
    """Primera coincidencia de una lista ``(valor, [patrones])``.

    Devuelve ``no_determinado`` si nada coincide — el campo no se
    rellena con inferencia, se deja explícitamente desconocido.
    """
    mejor_pos, mejor_val = len(texto) + 1, campo
    for valor, patrones in patrones_valor:
        for patron in patrones:
            m = re.search(patron, texto, flags=re.IGNORECASE)
            if m and m.start() < mejor_pos:
                mejor_pos, mejor_val = m.start(), valor
                break
    return mejor_val


def _todos(patrones_valor, texto: str) -> list[str]:
    """Todos los valores con al menos una coincidencia en el texto."""
    return [valor for valor, patrones in patrones_valor
            if any(re.search(p, texto, flags=re.IGNORECASE)
                   for p in patrones)]


def _todos_ev(patrones_valor, texto: str,
              excluir_negados: frozenset = frozenset()
              ) -> tuple[list[str], dict[str, list[str]]]:
    """Como ``_todos`` pero además guarda evidencia por valor.

    ``excluir_negados``: valores cuyas coincidencias se descartan
    en contexto negado o de incertidumbre (DF-3, §6.3).
    """
    valores, evidencia = [], {}
    for valor, patrones in patrones_valor:
        frags = _coincidencias(
            texto, patrones,
            "negadas_o_inciertas" if valor in excluir_negados else None)
        if frags:
            valores.append(valor)
            evidencia[valor] = frags[:2]
    return valores, evidencia


# ---------------------------------------------------------------------------
# Análisis principal
# ---------------------------------------------------------------------------

def analizar_reporte(texto: str) -> dict:
    """Deriva señales, relaciones de categoría, modalidad de phishing e
    indicadores desde el texto del reporte.

    Devuelve un dict JSON-serializable:

    - ``seniales``: condición → fragmentos de evidencia textual.
    - ``categorias_relacionadas``: lista de ``{categoria, relacion,
      origen: "analisis_textual", evidencia: [...]}`` — solo vínculos
      con justificación textual (alineado a ``docs/02`` §6.2).
    - ``phishing``: ``None`` si no hay señal de engaño; si la hay, un
      dict con dimensiones **multivaluadas** — ``modalidades``,
      ``canal``, ``recurso`` (destino del engaño: sitio/app falso,
      QR — distinto del canal de contacto), ``estrategia_segmentacion``,
      ``tecnicas``, ``suplantacion``, ``objetivo``, ``accion_solicitada``,
      ``informacion_buscada``, ``resultado_observado`` — más
      ``indicios`` (señales débiles que no alcanzan para identificar),
      ``evidencia`` (fragmentos por dimensión) y ``estado``:
      ``"orientativo"`` cuando solo se detectó modalidad o recurso
      sin demás evidencia — posible caso para revisión, no phishing
      confirmado. Lista vacía = ``no_determinado``.
    - ``indicadores``: ``{tipo, valores}`` extraídos del texto.
    """
    if not isinstance(texto, str) or not texto.strip():
        return {"seniales": {}, "categorias_relacionadas": [],
                "phishing": None, "indicadores": []}

    sen = _seniales(texto)
    tiene = {k: bool(v) for k, v in sen.items()}

    relaciones = _relaciones(sen, tiene)
    indicadores = _indicadores(texto)

    # El bloque phishing se habilita en firme por señal de engaño
    # directa, por un vector o recurso + alguna dimensión del engaño
    # (objetivo, información buscada, acción o resultado), o por una
    # técnica/estrategia detectable por sí sola (BEC, consent,
    # clone…). Con solo modalidad o recurso aislado queda en estado
    # ``orientativo`` — análisis orientativo, no confirmación.
    ph = _analisis_phishing(texto, sen, tiene)
    dims_fuertes = any(
        ph[c] for c in ("objetivo", "informacion_buscada",
                        "accion_solicitada", "resultado_observado"))
    firme = (tiene["engano"]
             or (ph["modalidades"] and dims_fuertes)
             or (ph["recurso"] and dims_fuertes)
             or ph["tecnicas"] or ph["estrategia_segmentacion"])
    if firme:
        phishing = ph
    elif ph["modalidades"] or ph["recurso"]:
        # Decisión A (fase 2): la modalidad/recurso aislado habilita
        # un análisis ORIENTATIVO — no confirma phishing. El estado
        # queda explícito para que la ficha lo presente como «posible
        # caso para revisión», sin afirmar el engaño.
        ph["estado"] = "orientativo"
        phishing = ph
    else:
        phishing = None

    return {
        "seniales": {k: v for k, v in sen.items() if v},
        "categorias_relacionadas": relaciones,
        "phishing": phishing,
        "indicadores": indicadores,
    }


def _relaciones(sen: dict, tiene: dict) -> list[dict]:
    """Vínculos entre condiciones, justificados por evidencia textual.

    Alineado a ``docs/02`` §6.2: no se afirma categoría secundaria
    donde la regla la prohíbe (malware→indisponibilidad); solo se
    describe la coocurrencia identificada con su evidencia.

    DF-4: el análisis textual NO afirma causalidad — toda relación
    automática se declara ``coocurrencia``. Los tipos ``mecanismo``,
    ``consecuencia`` y ``efecto`` quedan reservados a vínculos
    confirmados en revisión humana (``origen: revision_humana``).
    """
    out = []

    def agregar(categoria, relacion, evidencia):
        ev = list(dict.fromkeys(evidencia))[:4]
        out.append({
            "categoria": categoria,
            # DF-4: el análisis textual solo declara coocurrencia;
            # mecanismo/consecuencia/efecto exigen revisión humana.
            "tipo": "coocurrencia",
            "relacion": relacion,
            "origen": "analisis_textual",
            "evidencia": ev,
        })

    eng, acc, pago, mal, indisp = (tiene["engano"], tiene["accion_tercero"],
                                  tiene["pago_fraude"], tiene["malware"],
                                  tiene["indisponibilidad"])

    # Engaño + acciones del tercero: coocurrencia compatible con un
    # acceso facilitado por phishing (vínculo causal a confirmar
    # en revisión).
    if eng and acc:
        agregar(
            "R4",
            "el engaño/suplantación coocurre con acciones del tercero — "
            "posible mecanismo de acceso (vínculo causal a confirmar "
            "en revisión)",
            sen["engano"][:2] + sen["accion_tercero"][:2])
        agregar(
            "R2",
            "las acciones del tercero coocurren con el engaño — "
            "posible consecuencia (acceso consumado o intento documentado; "
            "vínculo causal a confirmar en revisión)",
            sen["accion_tercero"][:2] + sen["engano"][:2])

    # Engaño + pago: coocurrencia compatible con phishing orientado
    # a fraude (la condición de R3 exige engaño → pago; el vínculo
    # causal se confirma en revisión humana).
    if eng and pago:
        agregar(
            "R3",
            "el engaño coocurre con el pedido o hecho de que la "
            "víctima pague o entregue bienes — posible consecuencia "
            "(vínculo causal a confirmar en revisión)",
            sen["engano"][:2] + sen["pago_fraude"][:2])

    # Malware + acciones del tercero: posible habilitación del acceso.
    # Relación declarada solo si ambas señales conviven en el texto
    # (evidencia compartida — no se presume causalidad).
    if mal and acc:
        agregar(
            "R1",
            "código malicioso presente junto a acciones del tercero — "
            "posible habilitador del acceso (vínculo a confirmar)",
            sen["malware"][:2] + sen["accion_tercero"][:2])

    # Malware + caída: §6.2 — NO va como categoría relacionada R5;
    # la degradación coocurre con el malware (posible efecto, causalidad
    # a confirmar en revisión) y se comunica en el resumen.
    if mal and indisp:
        agregar(
            "R5",
            "la degradación/indisponibilidad coocurre con el código "
            "malicioso — posible efecto, no constituye categoría "
            "aparte (docs/02 §6.2; vínculo causal a confirmar en "
            "revisión)",
            sen["indisponibilidad"][:2] + sen["malware"][:2])

    return out[:5]


def _analisis_phishing(texto: str, sen: dict, tiene: dict) -> dict:
    """Análisis tipado del engaño por dimensiones independientes.

    Cada dimensión es una **lista** de valores con evidencia propia —
    lista vacía equivale a ``no_determinado``. Las reglas de
    evidencia (§3) se aplican con rigor: whaling solo con objetivo
    jerárquico, spear solo con personalización, pharming solo con
    redirección sin clic, BEC solo con suplantación organizacional
    + pedido económico, vishing solo si la llamada es el vector,
    adjunto/malware solo con malicia evidenciada.

    Las señales que no alcanzan quedan en ``indicios`` — diferenciadas
    de lo identificado, nunca promovidas silenciosamente.
    """
    evidencia: dict[str, dict[str, list[str]]] = {}

    # Canal → modalidad (la forma del vector).
    canales, modalidades = [], []
    for canal, modalidad, patrones in PATRONES_CANAL_PHISHING:
        # DF-3: un canal negado («no hubo ningún correo») no es vector.
        frags = _coincidencias(texto, patrones, "negadas")
        if frags:
            if canal not in canales:
                canales.append(canal)
            if modalidad and modalidad not in modalidades:
                modalidades.append(modalidad)
            evidencia.setdefault("modalidades", {})[modalidad] = frags[:2]

    estrategia, ev_e = _todos_ev(PATRONES_ESTRATEGIA, texto)
    tecnicas, ev_t = _todos_ev(PATRONES_TECNICAS_PHISHING, texto)
    suplantacion, ev_s = _todos_ev(PATRONES_SUPLANTACION, texto)
    objetivo, ev_o = _todos_ev(PATRONES_OBJETIVO, texto)
    accion, ev_a = _todos_ev(PATRONES_ACCION, texto)
    info, ev_i = _todos_ev(PATRONES_INFO_BUSCADA, texto)
    resultado, ev_r = _todos_ev(PATRONES_RESULTADO, texto,
                                _RESULTADOS_NEGABLES)
    recurso, ev_rec = _todos_ev(PATRONES_RECURSO, texto)
    evidencia.update({"estrategia_segmentacion": ev_e,
                      "tecnicas": ev_t, "suplantacion": ev_s,
                      "objetivo": ev_o, "accion_solicitada": ev_a,
                      "informacion_buscada": ev_i,
                      "resultado_observado": ev_r,
                      "recurso": ev_rec})

    # BEC exige los DOS lados: rol organizacional suplantado + pedido
    # económico. Una transferencia mencionada sola no es BEC.
    rol_bec = _coincidencias(texto, PATRONES_BEC_ROL)
    ped_bec = _coincidencias(texto, PATRONES_BEC_PEDIDO)
    if rol_bec and ped_bec:
        tecnicas.append("bec")
        evidencia["tecnicas"]["bec"] = (rol_bec[:1] + ped_bec[:1])

    # Phishing basado en malware (docs/09): señal de engaño + señal
    # de código malicioso — la sola mención de malware no alcanza.
    # Un adjunto ya identificado como malicioso equivale a la carga.
    if (tiene["engano"] and tiene["malware"]) or \
            "adjunto_malicioso" in tecnicas:
        tecnicas.append("malware_como_carga")
        ev = sen.get("malware", [])[:1] or (
            evidencia["tecnicas"].get("adjunto_malicioso", [])[:1])
        evidencia["tecnicas"]["malware_como_carga"] = (
            sen["engano"][:1] + ev)

    # Indicios: señales débiles sin evidencia suficiente para afirmar.
    indicios = []
    for tipo, detalle, patrones in PATRONES_INDICIOS:
        frags = _coincidencias(texto, patrones)
        if not frags:
            continue
        # Suprime indicios ya cubiertos por una identificación firme.
        if tipo == "llamada_mencionada" and any(
                m in modalidades for m in ("vishing",
                                           "llamada_automatizada")):
            continue
        if tipo == "adjunto_mencionado" and (
                "adjunto_malicioso" in tecnicas
                or "malware_como_carga" in tecnicas):
            continue
        if tipo == "url_sospechosa" and (
                "enlace_fraudulento" in tecnicas
                or "pharming" in tecnicas):
            continue
        if tipo == "transferencia_mencionada" and "bec" in tecnicas:
            continue
        indicios.append({"tipo": tipo, "detalle": detalle,
                         "evidencia": frags[:2]})

    return {
        "modalidades": modalidades,
        "canal": canales,
        "recurso": recurso,
        "estrategia_segmentacion": estrategia,
        "tecnicas": tecnicas,
        "suplantacion": suplantacion,
        "objetivo": objetivo,
        "accion_solicitada": accion,
        "informacion_buscada": info,
        "resultado_observado": resultado,
        "indicios": indicios,
        "evidencia": {d: v for d, v in evidencia.items() if v},
    }


def _indicadores(texto: str) -> list[dict]:
    """Indicadores estructurados extraídos del texto (no inferidos)."""
    out = []
    for tipo, patrones in PATRONES_INDICADORES:
        vals = _coincidencias(texto, patrones)[:4]
        if vals:
            out.append({"tipo": tipo, "valores": vals})
    return out


# ---------------------------------------------------------------------------
# Resumen derivado (solo lo afirmado; sin prosa inventada)
# ---------------------------------------------------------------------------

def resumen_incidente(categoria: str | None, estado: str,
                      sistema_afectado: str | None,
                      canal: str | None) -> str:
    """Línea compacta de contexto derivada de campos — sin inferencia."""
    partes = []
    partes.append(categoria if categoria else
                  {"clasificado": "Sin categoría",
                   "derivada_baja_confianza": "Derivada (baja confianza)",
                   "pendiente_clasificador": "Clasificador no disponible"
                   }.get(estado, estado))
    if sistema_afectado:
        partes.append(sistema_afectado)
    if canal:
        partes.append(f"vía {canal}")
    return " · ".join(partes)
