export type CategoriaCodigo = 'R1' | 'R2' | 'R3' | 'R4' | 'R5' | 'R6';

export type EstadoClasificacion =
  | 'clasificado'
  | 'derivada_baja_confianza'
  | 'pendiente_clasificador';

export interface PrioridadBackend {
  presentacion?: string | null;
  [key: string]: unknown;
}

export interface RelacionHumanaItem {
  categoria: CategoriaCodigo | string;
  relacion?: string | null;
  fecha?: string | null;
  [key: string]: unknown;
}

export interface ReporteCamposPrioridad {
  activo_critico?: string;
  servicio_afectado?: string;
  datos_o_dinero_comprometidos?: string;
  alcance?: string;
  en_curso?: string;
}

export interface ReporteCamposDescriptivos {
  canal?: string;
  sector?: string;
  sistema_afectado?: string;
  impacto?: string;
  usuarios_afectados?: string;
}

export interface ReporteIndividualPayload
  extends ReporteCamposDescriptivos {
  texto: string;
  campos?: ReporteCamposPrioridad;
}

export interface LoteJsonPayload {
  reportes: ReporteIndividualPayload[];
}

export interface RechazoLoteItem {
  linea?: number | null;
  indice?: number | null;
  motivo?: string | null;
  detalle?: string | null;
  mensaje?: string | null;
  [key: string]: unknown;
}

export interface LoteRespuesta {
  creados?: number | null;
  cantidad_creados?: number | null;
  duplicados?: number | null;
  cantidad_duplicados?: number | null;
  rechazados?: number | RechazoLoteItem[] | null;
  cantidad_rechazados?: number | null;
  fichas?: Array<string | number> | null;
  ids_creados?: Array<string | number> | null;
  fichas_creadas?: Array<string | number> | null;
  rechazos?: RechazoLoteItem[] | null;
  detalle_rechazos?: RechazoLoteItem[] | null;
  [key: string]: unknown;
}

export interface RevisionHumanaPayload {
  observaciones_analista?: string;
  agregar_relacion_humana?: {
    categoria: CategoriaCodigo;
    relacion?: string;
  };
}

export interface FichaIncidente {
  id: string | number;
  texto?: string | null;
  texto_original?: string | null;
  fecha_ingreso?: string | null;
  fecha?: string | null;
  created_at?: string | null;
  estado_clasificacion?: EstadoClasificacion | string | null;
  estado_revision?: string | null;
  revision_humana?: string | null;
  requiere_revision_humana?: boolean | null;
  categoria?: string | null;
  categoria_codigo?: string | null;
  categoria_nombre?: string | null;
  nombre_categoria?: string | null;
  confianza?: number | null;
  motivo?: string | null;
  motivo_clasificacion?: string | null;
  motivo_clasificador?: string | null;
  motivo_derivacion?: string | null;
  motivo_no_disponible?: string | null;
  alternativas?: unknown;
  prioridad?: PrioridadBackend | null;
  resumen?: string | null;
  indicadores?: unknown;
  seniales?: unknown;
  senales?: unknown;
  phishing?: unknown;
  categorias_relacionadas?: unknown;
  avisos?: unknown;
  observaciones_analista?: string | null;
  relaciones_humanas?: RelacionHumanaItem[] | null;
  lote_id?: string | number | null;
  origen?: string | null;
  // Campos descriptivos / prioridad del reporte si el backend los incluye en la ficha
  activo_critico?: string | null;
  servicio_afectado?: string | null;
  datos_o_dinero_comprometidos?: string | null;
  alcance?: string | null;
  en_curso?: string | null;
  canal?: string | null;
  sector?: string | null;
  sistema_afectado?: string | null;
  impacto?: string | null;
  usuarios_afectados?: string | null;
  campos_entrada?: Record<string, unknown> | null;
  datos_reporte?: Record<string, unknown> | null;
  clasificacion?: Record<string, unknown> | null;
  [key: string]: unknown;
}

export interface ApiErrorParsed {
  status: number | null;
  code:
    | 'BAD_REQUEST'
    | 'UNAUTHORIZED'
    | 'RATE_LIMITED'
    | 'CONFLICT'
    | 'PAYLOAD_TOO_LARGE'
    | 'UNSUPPORTED_MEDIA_TYPE'
    | 'VALIDATION_ERROR'
    | 'SERVER_ERROR'
    | 'NETWORK_ERROR'
    | 'CONFIG_ERROR'
    | 'UNKNOWN';
  title: string;
  message: string;
  details: string[];
}
