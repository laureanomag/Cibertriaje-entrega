import type { CategoriaCodigo } from '../types/cibertriaje';

export const MAX_TEXTO_CARACTERES = 5000;
export const MAX_LOTE_REPORTES = 100;
export const MAX_LOTE_TXT_BYTES = 100 * 1024; // 100 KB

export const CATEGORIAS_ADMITIDAS: CategoriaCodigo[] = [
  'R1',
  'R2',
  'R3',
  'R4',
  'R5',
  'R6',
];

// Denominaciones oficiales de la taxonomía del proyecto
// (docs/02_taxonomia_y_reglas_de_etiquetado.md §4, regla R,
// columna «Resultado»). No inventar ni traducir: usar tal cual.
export const NOMBRES_CATEGORIAS: Record<CategoriaCodigo, string> = {
  R1: 'Malware y ransomware',
  R2: 'Accesos no autorizados',
  R3: 'Fraude y estafa en línea',
  R4: 'Phishing',
  R5: 'Indisponibilidad del servicio',
  R6: 'Actividad anómala sin clasificar',
};

export interface OpcionCampo {
  value: string;
  label: string;
}

export interface CampoPrioridadConfig {
  key:
    | 'activo_critico'
    | 'servicio_afectado'
    | 'datos_o_dinero_comprometidos'
    | 'alcance'
    | 'en_curso';
  label: string;
  help: string;
  options: OpcionCampo[];
}

export const CAMPOS_PRIORIDAD_CONFIG: CampoPrioridadConfig[] = [
  {
    key: 'activo_critico',
    label: 'Activo crítico involucrado',
    help: '¿Afecta equipos, servidores o cuentas esenciales para la operación?',
    options: [
      { value: 'sí', label: 'Sí' },
      { value: 'no', label: 'No' },
      { value: 'desconocido', label: 'Desconocido' },
    ],
  },
  {
    key: 'servicio_afectado',
    label: 'Servicio afectado',
    help: '¿Existe interrupción o degradación en algún servicio?',
    options: [
      { value: 'sí', label: 'Sí' },
      { value: 'no', label: 'No' },
      { value: 'desconocido', label: 'Desconocido' },
    ],
  },
  {
    key: 'datos_o_dinero_comprometidos',
    label: 'Datos o dinero comprometidos',
    help: '¿Hay indicios de exposición de información sensible o pérdida financiera?',
    options: [
      { value: 'sí', label: 'Sí' },
      { value: 'no', label: 'No' },
      { value: 'desconocido', label: 'Desconocido' },
    ],
  },
  {
    key: 'alcance',
    label: 'Alcance estimado',
    help: 'Extensión aparente del evento reportado.',
    options: [
      { value: 'individual', label: 'Individual' },
      { value: 'varios', label: 'Múltiple / Área' },
      { value: 'organización', label: 'Organización' },
      { value: 'desconocido', label: 'Desconocido' },
    ],
  },
  {
    key: 'en_curso',
    label: 'Incidente en curso',
    help: '¿La situación sigue ocurriendo al momento del reporte?',
    options: [
      { value: 'sí', label: 'Sí' },
      { value: 'no', label: 'No' },
      { value: 'desconocido', label: 'Desconocido' },
    ],
  },
];

export interface CampoDescriptivoConfig {
  key:
    | 'canal'
    | 'sector'
    | 'sistema_afectado'
    | 'impacto'
    | 'usuarios_afectados';
  label: string;
  placeholder: string;
}

export const CAMPOS_DESCRIPTIVOS_CONFIG: CampoDescriptivoConfig[] = [
  {
    key: 'canal',
    label: 'Canal de ingreso',
    placeholder: 'Ej. Correo electrónico, mensajería, llamada, web',
  },
  {
    key: 'sector',
    label: 'Sector o área',
    placeholder: 'Ej. Finanzas, atención al público, administración',
  },
  {
    key: 'sistema_afectado',
    label: 'Sistema afectado',
    placeholder: 'Ej. Correo institucional, portal de trámites, puesto de trabajo',
  },
  {
    key: 'impacto',
    label: 'Impacto observado',
    placeholder: 'Ej. Demora en atención, bloqueo de sesión, mensaje sospechoso',
  },
  {
    key: 'usuarios_afectados',
    label: 'Usuarios afectados',
    placeholder: 'Ej. Un usuario, equipo contable, sin confirmar',
  },
];

export const API_ENDPOINTS = {
  REPORTES: import.meta.env?.VITE_ENDPOINT_REPORTES || '/reportes',
  LOTE_JSON: import.meta.env?.VITE_ENDPOINT_LOTE_JSON || '/reportes/lote',
  LOTE_TXT: import.meta.env?.VITE_ENDPOINT_LOTE_TXT || '/reportes/lote',
  BANDEJA: '/bandeja',
  SALUD: '/salud',
  REVISION: (id: string | number) =>
    `/fichas/${encodeURIComponent(String(id))}/revision`,
};

// ------------------------------------------------------------------
// Presentación: denominaciones legibles de claves técnicas
// ------------------------------------------------------------------
// Capa exclusiva de presentación: el backend sigue entregando y
// persistiendo las claves originales (`mencion_canales`,
// `email_phishing`, …). Cada mapa traduce la clave interna a una
// denominación comprensible para el analista. Cuando una clave no
// figura aquí, los formateadores aplican una conversión conservadora
// (guiones bajos → espacios, mayúscula inicial): jamás inventan una
// traducción semántica.

// Tipos de indicadores estructurados extraídos del texto
// (relaciones.py PATRONES_INDICADORES — menciones, no inferencias).
export const ETIQUETAS_TIPO_INDICADOR: Record<string, string> = {
  url: 'Enlace web (URL) detectado',
  correo: 'Dirección de correo detectada',
  telefono: 'Número de teléfono detectado',
  mencion_qr: 'Mención de código QR',
  mencion_canales: 'Mención de canales de contacto',
  mencion_dinero: 'Mención de dinero o pagos',
  mencion_credenciales: 'Mención de credenciales',
  mencion_malware: 'Mención de software malicioso',
};

// Claves del dict `seniales` (dimensiones del análisis textual).
export const ETIQUETAS_SENIAL: Record<string, string> = {
  engano: 'Engaño o suplantación',
  accion_tercero: 'Acciones del tercero',
  pago_fraude: 'Pago o fraude',
  malware: 'Software malicioso',
  indisponibilidad: 'Indisponibilidad o degradación',
  datos_expuestos: 'Datos expuestos',
};

// Canales de contacto/ingreso (`canal` del reporte y del análisis
// de phishing: relaciones.py PATRONES_CANAL_PHISHING).
export const ETIQUETAS_CANAL: Record<string, string> = {
  correo: 'Correo electrónico',
  sms: 'SMS / mensaje de texto',
  llamada_voz: 'Llamada de voz',
  mensajeria: 'Mensajería instantánea',
  redes_sociales: 'Redes sociales',
  qr: 'Código QR',
  presencial: 'Contacto presencial',
};

// Modalidades del vector de engaño (PATRONES_CANAL_PHISHING).
export const ETIQUETAS_MODALIDAD_PHISHING: Record<string, string> = {
  email_phishing: 'Phishing por correo electrónico',
  smishing: 'Smishing (engaño por SMS)',
  vishing: 'Vishing (engaño por llamada de voz)',
  llamada_automatizada: 'Llamada automatizada',
  mensajeria: 'Engaño por mensajería',
  redes_sociales: 'Engaño por redes sociales',
  quishing: 'Quishing (engaño por código QR)',
  phishing_en_persona: 'Engaño presencial',
};

// Técnicas (PATRONES_TECNICAS_PHISHING + BEC / malware_como_carga).
export const ETIQUETAS_TECNICA_PHISHING: Record<string, string> = {
  enlace_fraudulento: 'Enlace fraudulento',
  adjunto_malicioso: 'Adjunto malicioso',
  clone_phishing: 'Correo clonado (clone phishing)',
  pharming: 'Pharming (redirección del sitio)',
  angler_phishing: 'Soporte falso en redes sociales (angler phishing)',
  consent_phishing: 'Solicitud engañosa de permisos (consent phishing)',
  aitm: 'Intercepción de sesión (adversary-in-the-middle)',
  bec: 'Compromiso de correo empresarial (BEC)',
  malware_como_carga: 'Malware como carga útil',
};

// Entidad suplantada (PATRONES_SUPLANTACION).
export const ETIQUETAS_SUPLANTACION: Record<string, string> = {
  entidad_financiera: 'Entidad financiera',
  proveedor_servicio: 'Proveedor de servicios',
  soporte_interno: 'Soporte interno',
  superior_jerarquico: 'Superior jerárquico',
  institucion_publica: 'Institución pública',
  plataforma_marca: 'Plataforma o marca conocida',
  contacto_conocido: 'Contacto conocido',
};

// Objetivo del engaño (PATRONES_OBJETIVO).
export const ETIQUETAS_OBJETIVO_PHISHING: Record<string, string> = {
  revelar_credenciales: 'Obtener credenciales',
  revelar_datos: 'Obtener datos',
  ejecutar_pago: 'Ejecutar un pago',
  ejecutar_accion: 'Ejecutar una acción',
};

// Acción solicitada a la víctima (PATRONES_ACCION).
export const ETIQUETAS_ACCION_SOLICITADA: Record<string, string> = {
  seguir_enlace: 'Seguir un enlace',
  verificar_datos: 'Verificar o actualizar datos',
  descargar_archivo: 'Descargar un archivo',
  responder_info: 'Responder con información',
  escanear_qr: 'Escanear un código QR',
  realizar_pago: 'Realizar un pago',
  otorgar_permisos: 'Otorgar permisos',
};

// Resultado observado declarado en el texto (PATRONES_RESULTADO).
export const ETIQUETAS_RESULTADO_OBSERVADO: Record<string, string> = {
  entrego_informacion: 'Entregó información',
  pago_realizado: 'Pago realizado',
  descarga_ejecucion: 'Descarga o ejecución realizada',
  acceso_tercero: 'Acceso del tercero logrado',
  sin_interaccion: 'Sin interacción',
};

// Recurso de destino del engaño (PATRONES_RECURSO).
export const ETIQUETAS_RECURSO_PHISHING: Record<string, string> = {
  sitio_falso: 'Sitio web falso',
  app_falsa: 'Aplicación falsa',
  cuenta_perfil_falso: 'Cuenta o perfil falso',
  qr: 'Código QR',
};

// Estrategia de segmentación (PATRONES_ESTRATEGIA).
export const ETIQUETAS_ESTRATEGIA_PHISHING: Record<string, string> = {
  whaling: 'Whaling (dirigido a directivos)',
  spear_phishing: 'Spear phishing (dirigido y personalizado)',
  phishing_masivo: 'Phishing masivo',
};

// Información buscada por el atacante (PATRONES_INFO_BUSCADA).
export const ETIQUETAS_INFORMACION_BUSCADA: Record<string, string> = {
  credenciales: 'Credenciales',
  codigo_verificacion: 'Código de verificación',
  datos_financieros: 'Datos financieros',
  datos_personales: 'Datos personales',
  acceso_sesion: 'Acceso a la sesión',
  dinero_pago: 'Dinero o pago',
};

// Tipos de indicios (señales débiles, no confirmadas).
export const ETIQUETAS_TIPO_INDICIO: Record<string, string> = {
  llamada_mencionada: 'Llamada mencionada',
  adjunto_mencionado: 'Adjunto mencionado',
  url_sospechosa: 'URL sospechosa',
  transferencia_mencionada: 'Transferencia mencionada',
};

// Origen de relaciones entre categorías.
export const ETIQUETAS_ORIGEN_RELACION: Record<string, string> = {
  revision_humana: 'Revisión humana',
  analisis_textual: 'Análisis textual',
  coocurrencia: 'Coocurrencia en el texto',
};

// Tipo de vínculo en categorías relacionadas:
// «confirmada» = revisión humana; «coocurrencia» = análisis textual.
export const ETIQUETAS_TIPO_RELACION: Record<string, string> = {
  confirmada: 'Confirmada por el analista',
  coocurrencia: 'Coocurrencia textual',
};
