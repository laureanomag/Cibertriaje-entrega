import { API_ENDPOINTS } from '../config/triageOptions';
import type {
  ApiErrorParsed,
  FichaIncidente,
  LoteJsonPayload,
  LoteRespuesta,
  ReporteIndividualPayload,
  RevisionHumanaPayload,
} from '../types/cibertriaje';

export class CibertriajeApiError extends Error {
  public readonly parsed: ApiErrorParsed;

  constructor(parsed: ApiErrorParsed) {
    super(parsed.message);
    this.name = 'CibertriajeApiError';
    this.parsed = parsed;
  }
}

export interface ApiClientConfig {
  baseUrl: string;
  token: string;
}

export function getEnvApiBaseUrl(): string {
  const raw = import.meta.env?.VITE_API_BASE_URL;
  return typeof raw === 'string' ? raw.trim().replace(/\/+$/, '') : '';
}

export function normalizeBaseUrl(baseUrl: string): string {
  return baseUrl.trim().replace(/\/+$/, '');
}

export function validateApiBaseUrl(baseUrl: string): string | null {
  const normalized = normalizeBaseUrl(baseUrl);
  if (!normalized) return null;

  if (normalized.startsWith('/')) {
    return normalized.startsWith('//')
      ? 'La ruta relativa de la API no es válida.'
      : null;
  }

  try {
    const parsed = new URL(normalized);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
      return 'La dirección de la API debe comenzar con http:// o https://.';
    }
    return null;
  } catch {
    return 'Ingresá una URL válida (por ejemplo, http://127.0.0.1:8000) o una ruta relativa (/api).';
  }
}

function parseFastApiDetail(detail: unknown): string[] {
  if (typeof detail === 'string') {
    const trimmed = detail.trim();
    return trimmed ? [trimmed] : [];
  }
  if (Array.isArray(detail)) {
    const messages: string[] = [];
    for (const item of detail) {
      if (typeof item === 'string') {
        if (item.trim()) messages.push(item.trim());
      } else if (item && typeof item === 'object') {
        const obj = item as Record<string, unknown>;
        const msg =
          typeof obj.msg === 'string'
            ? obj.msg
            : typeof obj.message === 'string'
              ? obj.message
              : typeof obj.detail === 'string'
                ? obj.detail
                : null;
        const loc = Array.isArray(obj.loc)
          ? obj.loc
              .filter((part) => part !== 'body')
              .map((part) => String(part))
              .join('.')
          : null;
        if (msg && loc) {
          messages.push(`${loc}: ${msg}`);
        } else if (msg) {
          messages.push(msg);
        } else {
          messages.push(JSON.stringify(obj));
        }
      }
    }
    return messages;
  }
  if (detail && typeof detail === 'object') {
    const obj = detail as Record<string, unknown>;
    if (typeof obj.message === 'string') return [obj.message];
    if (typeof obj.error === 'string') return [obj.error];
    return [JSON.stringify(obj)];
  }
  return [];
}

function buildErrorForStatus(status: number, body: unknown): ApiErrorParsed {
  const detailRaw =
    body && typeof body === 'object' && 'detail' in body
      ? (body as Record<string, unknown>).detail
      : body;
  const details = parseFastApiDetail(detailRaw);

  switch (status) {
    case 400:
      return {
        status,
        code: 'BAD_REQUEST',
        title: 'Solicitud o archivo inválido',
        message:
          details[0] ||
          'La solicitud enviada no cumple con el formato esperado por el servidor.',
        details,
      };
    case 401:
      return {
        status,
        code: 'UNAUTHORIZED',
        title: 'Autenticación requerida',
        message:
          details[0] ||
          'El token de acceso (X-Demo-Token) es inválido o está ausente. Ingresá un token válido para continuar.',
        details,
      };
    case 429:
      return {
        status,
        code: 'RATE_LIMITED',
        title: 'Demasiados intentos de acceso',
        message:
          details[0] ||
          'Se superó la cantidad de intentos con token incorrecto permitidos por minuto. Esperá un minuto y volvé a intentar con el token correcto.',
        details,
      };
    case 403:
      return {
        status,
        code: 'UNAUTHORIZED',
        title: 'Acceso denegado',
        message:
          details[0] ||
          'El token provisto no tiene permisos para ejecutar esta operación.',
        details,
      };
    case 404:
      return {
        status,
        code: 'UNKNOWN',
        title: 'Recurso no encontrado',
        message:
          details[0] ||
          'El servidor no encontró la ficha o el endpoint solicitado.',
        details,
      };
    case 409:
      return {
        status,
        code: 'CONFLICT',
        title: 'Conflicto con un registro existente',
        message:
          details[0] ||
          'El servidor rechazó la operación por duplicidad o conflicto con los datos existentes.',
        details,
      };
    case 413:
      return {
        status,
        code: 'PAYLOAD_TOO_LARGE',
        title: 'Contenido demasiado grande',
        message:
          details[0] ||
          'El envío excede el tamaño o la cantidad máxima permitida por el servidor.',
        details,
      };
    case 415:
      return {
        status,
        code: 'UNSUPPORTED_MEDIA_TYPE',
        title: 'Tipo de contenido no admitido',
        message:
          details[0] ||
          'El formato del archivo o del contenido enviado no es compatible con este endpoint.',
        details,
      };
    case 422:
      return {
        status,
        code: 'VALIDATION_ERROR',
        title: 'Error de validación en los datos',
        message:
          details[0] ||
          'Uno o más campos enviados no superaron la validación del servidor.',
        details,
      };
    default:
      if (status >= 500) {
        return {
          status,
          code: 'SERVER_ERROR',
          title: 'Error interno del servidor',
          message:
            details[0] ||
            'El servidor encontró un problema al procesar la solicitud. No se pudo completar la operación.',
          details,
        };
      }
      return {
        status,
        code: 'UNKNOWN',
        title: `Error de comunicación (${status})`,
        message: details[0] || 'No se pudo completar la operación solicitada.',
        details,
      };
  }
}

function unwrapFichaResponse(
  data: unknown,
  fallbackId?: string | number
): FichaIncidente {
  if (data && typeof data === 'object' && !Array.isArray(data)) {
    const rec = data as Record<string, unknown>;
    if (
      rec.ficha &&
      typeof rec.ficha === 'object' &&
      !Array.isArray(rec.ficha)
    ) {
      const inner = rec.ficha as FichaIncidente;
      return inner.id !== undefined || fallbackId === undefined
        ? inner
        : { ...inner, id: fallbackId };
    }
    const direct = data as FichaIncidente;
    if (direct.id === undefined && fallbackId !== undefined) {
      return { ...direct, id: fallbackId };
    }
    return direct;
  }
  return { id: fallbackId ?? '' };
}

async function requestJson<T>(
  config: ApiClientConfig,
  path: string,
  init: RequestInit
): Promise<T> {
  const baseUrl = normalizeBaseUrl(config.baseUrl);
  if (!baseUrl) {
    throw new CibertriajeApiError({
      status: null,
      code: 'CONFIG_ERROR',
      title: 'Conexión con la API no configurada',
      message:
        'Configurá la URL base de la API FastAPI (mediante VITE_API_BASE_URL o desde Configuración) para comunicarte con el backend.',
      details: [],
    });
  }

  const urlError = validateApiBaseUrl(baseUrl);
  if (urlError) {
    throw new CibertriajeApiError({
      status: null,
      code: 'CONFIG_ERROR',
      title: 'Dirección de API inválida',
      message: urlError,
      details: [],
    });
  }

  const headers = new Headers(init.headers);
  if (config.token.trim().length > 0) {
    headers.set('X-Demo-Token', config.token.trim());
  }

  let response: Response;
  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...init,
      headers,
    });
  } catch {
    throw new CibertriajeApiError({
      status: null,
      code: 'NETWORK_ERROR',
      title: 'No se pudo conectar con el servidor',
      message:
        'El servicio de Cibertriaje no responde. Verificá que esté encendido y usá el botón de actualizar para reintentar.',
      details: [],
    });
  }

  const contentType = response.headers.get('content-type') || '';
  let parsedBody: unknown = null;
  if (contentType.includes('application/json')) {
    try {
      parsedBody = await response.json();
    } catch {
      parsedBody = null;
    }
  } else {
    try {
      const txt = await response.text();
      if (txt) {
        try {
          parsedBody = JSON.parse(txt);
        } catch {
          parsedBody = { detail: txt };
        }
      }
    } catch {
      parsedBody = null;
    }
  }

  if (!response.ok) {
    throw new CibertriajeApiError(buildErrorForStatus(response.status, parsedBody));
  }

  return parsedBody as T;
}

export async function enviarReporteIndividual(
  config: ApiClientConfig,
  payload: ReporteIndividualPayload
): Promise<FichaIncidente> {
  const data = await requestJson<unknown>(config, API_ENDPOINTS.REPORTES, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  return unwrapFichaResponse(data);
}

export async function enviarLoteJson(
  config: ApiClientConfig,
  payload: LoteJsonPayload
): Promise<LoteRespuesta> {
  return requestJson<LoteRespuesta>(config, API_ENDPOINTS.LOTE_JSON, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
}

export async function enviarLoteTxt(
  config: ApiClientConfig,
  archivo: File
): Promise<LoteRespuesta> {
  const formData = new FormData();
  formData.append('archivo', archivo);

  return requestJson<LoteRespuesta>(config, API_ENDPOINTS.LOTE_TXT, {
    method: 'POST',
    body: formData,
  });
}

export interface SaludRespuesta {
  estado: string;
  modelo?: string;
  db?: boolean;
  /** true si la API exige X-Demo-Token en los endpoints protegidos. */
  auth_requerida?: boolean;
}

/** Endpoint público (exento de token): permite a la interfaz saber si
 * debe pedir la credencial ANTES de cualquier consulta protegida. */
export async function obtenerSalud(
  config: ApiClientConfig
): Promise<SaludRespuesta> {
  const data = await requestJson<unknown>(config, API_ENDPOINTS.SALUD, {
    method: 'GET',
  });
  return (data ?? {}) as SaludRespuesta;
}

export async function obtenerBandeja(
  config: ApiClientConfig
): Promise<FichaIncidente[]> {
  const data = await requestJson<unknown>(config, API_ENDPOINTS.BANDEJA, {
    method: 'GET',
  });

  if (Array.isArray(data)) {
    return data as FichaIncidente[];
  }
  if (
    data &&
    typeof data === 'object' &&
    Array.isArray((data as Record<string, unknown>).fichas)
  ) {
    return (data as Record<string, unknown>).fichas as FichaIncidente[];
  }
  if (
    data &&
    typeof data === 'object' &&
    Array.isArray((data as Record<string, unknown>).items)
  ) {
    return (data as Record<string, unknown>).items as FichaIncidente[];
  }
  return [];
}

export async function guardarRevisionHumana(
  config: ApiClientConfig,
  fichaId: string | number,
  payload: RevisionHumanaPayload
): Promise<FichaIncidente> {
  const data = await requestJson<unknown>(
    config,
    API_ENDPOINTS.REVISION(fichaId),
    {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    }
  );
  return unwrapFichaResponse(data, fichaId);
}
