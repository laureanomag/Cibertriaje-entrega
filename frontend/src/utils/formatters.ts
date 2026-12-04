import type {
  CategoriaCodigo,
  EstadoClasificacion,
  FichaIncidente,
  LoteJsonPayload,
  LoteRespuesta,
  RechazoLoteItem,
  RelacionHumanaItem,
} from '../types/cibertriaje';
import {
  CAMPOS_PRIORIDAD_CONFIG,
  CATEGORIAS_ADMITIDAS,
  ETIQUETAS_ACCION_SOLICITADA,
  ETIQUETAS_CANAL,
  ETIQUETAS_ESTRATEGIA_PHISHING,
  ETIQUETAS_INFORMACION_BUSCADA,
  ETIQUETAS_MODALIDAD_PHISHING,
  ETIQUETAS_OBJETIVO_PHISHING,
  ETIQUETAS_ORIGEN_RELACION,
  ETIQUETAS_RECURSO_PHISHING,
  ETIQUETAS_RESULTADO_OBSERVADO,
  ETIQUETAS_SENIAL,
  ETIQUETAS_SUPLANTACION,
  ETIQUETAS_TECNICA_PHISHING,
  ETIQUETAS_TIPO_INDICADOR,
  ETIQUETAS_TIPO_INDICIO,
  ETIQUETAS_TIPO_RELACION,
  MAX_LOTE_REPORTES,
  MAX_LOTE_TXT_BYTES,
  MAX_TEXTO_CARACTERES,
  NOMBRES_CATEGORIAS,
} from '../config/triageOptions';

export function capitalizeFirst(texto: string): string {
  const t = texto.trim();
  return t ? t.charAt(0).toUpperCase() + t.slice(1) : t;
}

export function nombreCategoria(
  codigo: string | null | undefined
): string | null {
  if (!codigo) return null;
  const key = codigo.trim();
  return (NOMBRES_CATEGORIAS as Record<string, string>)[key] ?? null;
}

export function getFichaFecha(ficha: FichaIncidente): string | null {
  const raw = ficha.fecha_ingreso ?? ficha.fecha ?? ficha.created_at ?? null;
  if (typeof raw === 'string' && raw.trim().length > 0) {
    return raw;
  }
  return null;
}

export function formatFecha(raw: string | null | undefined): string {
  if (!raw || typeof raw !== 'string') return 'Fecha no disponible';
  const parsed = new Date(raw);
  if (Number.isNaN(parsed.getTime())) {
    return raw;
  }
  return new Intl.DateTimeFormat('es-AR', {
    dateStyle: 'short',
    timeStyle: 'short',
  }).format(parsed);
}

export function getFichaTextoOriginal(ficha: FichaIncidente): string {
  const txt = ficha.texto_original ?? ficha.texto;
  if (typeof txt === 'string' && txt.trim().length > 0) {
    return txt;
  }
  return 'Texto original no informado por el servidor.';
}

export function normalizeEstadoClasificacion(
  raw: unknown
): EstadoClasificacion | string {
  if (typeof raw !== 'string') return 'pendiente_clasificador';
  const cleaned = raw.trim();
  if (
    cleaned === 'clasificado' ||
    cleaned === 'derivada_baja_confianza' ||
    cleaned === 'pendiente_clasificador'
  ) {
    return cleaned;
  }
  return cleaned || 'pendiente_clasificador';
}

export function getFichaEstadoClasificacion(
  ficha: FichaIncidente
): EstadoClasificacion | string {
  const direct = ficha.estado_clasificacion;
  if (typeof direct === 'string' && direct.trim().length > 0) {
    return normalizeEstadoClasificacion(direct);
  }
  if (
    ficha.clasificacion &&
    typeof ficha.clasificacion === 'object' &&
    typeof ficha.clasificacion.estado === 'string'
  ) {
    return normalizeEstadoClasificacion(ficha.clasificacion.estado);
  }
  if (
    typeof ficha.estado === 'string' &&
    (ficha.estado.trim() === 'clasificado' ||
      ficha.estado.trim() === 'derivada_baja_confianza' ||
      ficha.estado.trim() === 'pendiente_clasificador')
  ) {
    return ficha.estado.trim();
  }
  // Si trae categoría explícita sin estado, considerar clasificado
  if (typeof ficha.categoria === 'string' && ficha.categoria.trim().length > 0) {
    return 'clasificado';
  }
  return 'pendiente_clasificador';
}

export function getFichaConfianza(ficha: FichaIncidente): number | null {
  const direct = ficha.confianza;
  if (typeof direct === 'number' && Number.isFinite(direct)) {
    return direct;
  }
  if (
    ficha.clasificacion &&
    typeof ficha.clasificacion === 'object' &&
    typeof ficha.clasificacion.confianza === 'number' &&
    Number.isFinite(ficha.clasificacion.confianza)
  ) {
    return ficha.clasificacion.confianza;
  }
  return null;
}

export function formatConfianza(confianza: number | null): string | null {
  if (typeof confianza !== 'number' || !Number.isFinite(confianza)) {
    return null;
  }
  const pct = confianza <= 1 && confianza >= 0 ? confianza * 100 : confianza;
  return `${pct.toFixed(1)}%`;
}

export function getFichaCategoriaCodigo(ficha: FichaIncidente): string | null {
  const estado = getFichaEstadoClasificacion(ficha);
  // Regla estricta: no mostrar categoría asignada cuando categoria sea null o no esté clasificado
  if (estado !== 'clasificado') {
    return null;
  }
  const direct = ficha.categoria_codigo ?? ficha.categoria;
  if (typeof direct === 'string' && direct.trim().length > 0) {
    return direct.trim();
  }
  if (
    ficha.clasificacion &&
    typeof ficha.clasificacion === 'object' &&
    typeof ficha.clasificacion.categoria === 'string' &&
    ficha.clasificacion.categoria.trim().length > 0
  ) {
    return ficha.clasificacion.categoria.trim();
  }
  return null;
}

export function getFichaCategoriaNombre(ficha: FichaIncidente): string | null {
  const estado = getFichaEstadoClasificacion(ficha);
  if (estado !== 'clasificado') {
    return null;
  }
  const nombre =
    ficha.categoria_nombre ??
    ficha.nombre_categoria ??
    (typeof ficha.categoria_denominacion === 'string'
      ? ficha.categoria_denominacion
      : null) ??
    (typeof ficha.denominacion === 'string' ? ficha.denominacion : null);
  if (typeof nombre === 'string' && nombre.trim().length > 0) {
    return nombre.trim();
  }
  if (
    ficha.clasificacion &&
    typeof ficha.clasificacion === 'object' &&
    typeof ficha.clasificacion.categoria_nombre === 'string' &&
    ficha.clasificacion.categoria_nombre.trim().length > 0
  ) {
    return ficha.clasificacion.categoria_nombre.trim();
  }
  // El backend solo envía el código: la denominación oficial se
  // resuelve desde la taxonomía del proyecto (NOMBRES_CATEGORIAS).
  return nombreCategoria(getFichaCategoriaCodigo(ficha));
}

function getFichaMotivoClasificadorRaw(
  ficha: FichaIncidente
): string | null {
  const motivo =
    ficha.motivo_clasificacion ??
    ficha.motivo_derivacion ??
    ficha.motivo_clasificador ??
    ficha.motivo_no_disponible ??
    ficha.motivo ??
    (ficha.clasificacion &&
    typeof ficha.clasificacion === 'object' &&
    typeof ficha.clasificacion.motivo === 'string'
      ? ficha.clasificacion.motivo
      : null) ??
    (ficha.clasificacion &&
    typeof ficha.clasificacion === 'object' &&
    typeof ficha.clasificacion.motivo_derivacion === 'string'
      ? ficha.clasificacion.motivo_derivacion
      : null);
  return typeof motivo === 'string' && motivo.trim().length > 0
    ? motivo.trim()
    : null;
}

export function getFichaMotivoClasificador(
  ficha: FichaIncidente
): string | null {
  const raw = getFichaMotivoClasificadorRaw(ficha);
  return raw ? textoMotivoLegible(raw) : null;
}

// Presentación del motivo de clasificación: el texto del backend
// nombra el identificador del modelo («por svm_lineal (baseline_v3)»)
// y usa la notación interna. Se reescribe en lenguaje de analista
// conservando los valores (confianza, umbral τ*); el nombre del
// modelo queda en «Procedencia y trazabilidad». Patrones conocidos:
//   «categoría estimada por <id> (<ver>) con confianza calibrada
//    <p> ≥ τ* <t> — estimación sujeta a revisión humana»
//   «[categoría no asignada: ]confianza calibrada máxima <p> < τ*
//    <t>: el sistema no afirma una categoría y deriva el reporte…»
export function textoMotivoLegible(raw: string): string {
  let t = raw.trim();

  // Prefijo de aviso duplicado del motivo
  t = t.replace(/^categor[ií]a no asignada:\s*/i, '');

  const mClas = t.match(
    /con confianza calibrada\s*([\d.,]+)\s*≥\s*τ\*\s*([\d.,]+)\s*[—-]\s*(.*)$/i
  );
  if (mClas) {
    const cola = mClas[3].trim();
    return (
      `Categoría estimada por el modelo con confianza calibrada ${mClas[1]}, ` +
      `por encima del umbral de aceptación τ* = ${mClas[2]}.` +
      (cola ? ` ${capitalizeFirst(cola)}` : '')
    );
  }

  const mDer = t.match(
    /confianza calibrada m[aá]xima\s*([\d.,]+)\s*<\s*τ\*\s*([\d.,]+)\s*[:—-]\s*(.*)$/i
  );
  if (mDer) {
    const cola = mDer[3].trim();
    return (
      `La confianza máxima del modelo (${mDer[1]}) quedó por debajo del ` +
      `umbral de aceptación τ* = ${mDer[2]}; ${cola || 'el reporte se deriva a revisión humana.'}`
    );
  }

  // Fallback conservador: retira «por <identificador> (<versión>)»
  // del medio de la oración, sin tocar el resto del texto.
  t = t.replace(/\bpor\s+\S+\s+\([^)]*\)/i, 'por el modelo');
  return capitalizeFirst(t);
}

export function getFichaAlternativasClasificacion(
  ficha: FichaIncidente
): unknown {
  if (ficha.alternativas !== undefined && ficha.alternativas !== null) {
    return ficha.alternativas;
  }
  if (ficha.clasificacion && typeof ficha.clasificacion === 'object') {
    if (ficha.clasificacion.alternativas !== undefined) {
      return ficha.clasificacion.alternativas;
    }
    if (ficha.clasificacion.top_k !== undefined) {
      return ficha.clasificacion.top_k;
    }
  }
  return null;
}

export function getFichaPrioridadPresentacion(ficha: FichaIncidente): string {
  if (
    ficha.prioridad &&
    typeof ficha.prioridad === 'object' &&
    typeof ficha.prioridad.presentacion === 'string' &&
    ficha.prioridad.presentacion.trim().length > 0
  ) {
    return ficha.prioridad.presentacion.trim();
  }
  if (
    typeof ficha.prioridad_presentacion === 'string' &&
    ficha.prioridad_presentacion.trim().length > 0
  ) {
    return ficha.prioridad_presentacion.trim();
  }
  return 'Prioridad no informada';
}

export interface FichaPrioridadInfo {
  min: string | null;
  max: string | null;
  determinada: boolean;
  camposFaltantes: string[];
}

export function getFichaPrioridadInfo(ficha: FichaIncidente): FichaPrioridadInfo {
  const p =
    ficha.prioridad && typeof ficha.prioridad === 'object'
      ? (ficha.prioridad as Record<string, unknown>)
      : null;
  const str = (v: unknown): string | null =>
    typeof v === 'string' && v.trim().length > 0 ? v.trim() : null;
  const faltantesRaw = Array.isArray(p?.campos_faltantes)
    ? (p!.campos_faltantes as unknown[])
    : [];
  // Las claves internas (activo_critico, …) se muestran con sus
  // etiquetas legibles declaradas en CAMPOS_PRIORIDAD_CONFIG.
  const etiqueta = (clave: string): string =>
    CAMPOS_PRIORIDAD_CONFIG.find((c) => c.key === clave)?.label ?? clave;
  return {
    min: str(p?.min),
    max: str(p?.max),
    determinada: p?.determinada === true,
    camposFaltantes: faltantesRaw
      .filter((c): c is string => typeof c === 'string' && c.trim() !== '')
      .map((c) => etiqueta(c.trim())),
  };
}

// Resumen compacto para la tabla: un nivel solo cuando está
// determinada; un rango honesto cuando no. Nunca presenta un rango
// como prioridad definitiva.
export function getFichaPrioridadResumen(ficha: FichaIncidente): string {
  const info = getFichaPrioridadInfo(ficha);
  if (!info.min && !info.max) return 'Prioridad no informada';
  if (info.determinada || !info.max || info.min === info.max) {
    return info.min ?? info.max ?? 'Prioridad no informada';
  }
  return `Entre ${info.min} y ${info.max} (orientativa)`;
}

// Alternativas del modelo con denominación oficial:
// "R1 — Malware y ransomware · 90,3%".
export function getFichaAlternativasTexto(ficha: FichaIncidente): string[] {
  const raw = getFichaAlternativasClasificacion(ficha);
  if (!Array.isArray(raw)) return [];
  const out: string[] = [];
  for (const item of raw) {
    if (item && typeof item === 'object') {
      const rec = item as Record<string, unknown>;
      const cat = typeof rec.categoria === 'string' ? rec.categoria.trim() : null;
      if (cat) {
        const nom = nombreCategoria(cat);
        const p =
          typeof rec.probabilidad === 'number' && Number.isFinite(rec.probabilidad)
            ? ` (${(rec.probabilidad * 100).toFixed(1)}%)`
            : '';
        out.push(`${cat} — ${nom ?? 'categoría'}${p}`);
        continue;
      }
    }
    if (typeof item === 'string' && item.trim()) out.push(capitalizeFirst(item));
  }
  return out;
}

// Avisos depurados: se descartan los que repiten información ya
// presentada en otras secciones (motivo de clasificación y campos
// faltantes de prioridad) y se normaliza la capitalización.
export function getFichaAvisos(ficha: FichaIncidente): string[] {
  const motivo = getFichaMotivoClasificadorRaw(ficha);
  const raw = Array.isArray(ficha.avisos) ? ficha.avisos : [];
  const out: string[] = [];
  for (const item of raw) {
    if (typeof item !== 'string' || !item.trim()) continue;
    const t = item.trim();
    if (motivo && t.toLowerCase().includes(motivo.toLowerCase())) continue;
    if (t.toLowerCase().startsWith('campos de prioridad sin información')) {
      continue; // ya se informa como "Información faltante" en prioridad
    }
    out.push(textoMotivoLegible(t));
  }
  return out;
}

export function getFichaEstadoRevisionTexto(ficha: FichaIncidente): string {
  const raw = ficha.estado_revision ?? ficha.revision_humana;
  if (typeof raw === 'string' && raw.trim().length > 0) {
    const cleaned = capitalizeFirst(raw.trim());
    if (cleaned.toLowerCase() === 'pendiente' || cleaned.toLowerCase() === 'pendiente_revision') {
      return 'Pendiente de revisión humana';
    }
    return cleaned;
  }
  if (ficha.requiere_revision_humana === true) {
    return 'Requiere revisión humana';
  }
  return 'Pendiente de revisión humana';
}

export function getFichaRelacionesHumanas(
  ficha: FichaIncidente
): RelacionHumanaItem[] {
  const out: RelacionHumanaItem[] = [];
  const vistos = new Set<string>();

  // El backend sirve las relaciones humanas dentro de
  // ``categorias_relacionadas`` con ``origen === 'revision_humana'``
  // (junto a los vínculos automáticos ``analisis_textual``, que NO
  // cuentan). ``relaciones_humanas`` queda como formato legado/demo.
  const tomar = (raw: unknown) => {
    if (!raw || typeof raw !== 'object') return;
    const item = raw as Record<string, unknown>;
    const origen =
      typeof item.origen === 'string' ? item.origen.trim() : null;
    if (origen && origen !== 'revision_humana') return;
    const cat =
      typeof item.categoria === 'string'
        ? item.categoria
        : typeof item.categoria_relacionada === 'string'
          ? item.categoria_relacionada
          : typeof item.codigo === 'string'
            ? item.codigo
            : null;
    if (!cat || !cat.trim()) return;
    const clave = cat.trim().toUpperCase();
    if (vistos.has(clave)) return;
    vistos.add(clave);
    const relNota =
      typeof item.relacion === 'string'
        ? item.relacion
        : typeof item.descripcion === 'string'
          ? item.descripcion
          : typeof item.nota === 'string'
            ? item.nota
            : null;
    out.push({
      ...item,
      categoria: cat.trim(),
      relacion: relNota,
    });
  };

  if (Array.isArray(ficha.relaciones_humanas)) {
    for (const raw of ficha.relaciones_humanas) tomar(raw);
  }
  if (Array.isArray(ficha.categorias_relacionadas)) {
    for (const raw of ficha.categorias_relacionadas) tomar(raw);
  }
  return out;
}

export function getCategoriasDisponiblesParaRelacion(
  ficha: FichaIncidente
): CategoriaCodigo[] {
  const existentes = new Set(
    getFichaRelacionesHumanas(ficha).map((r) => r.categoria.toUpperCase())
  );
  return CATEGORIAS_ADMITIDAS.filter((cat) => !existentes.has(cat));
}

export function getFichaLoteId(ficha: FichaIncidente): string | null {
  if (
    ficha.lote_id !== undefined &&
    ficha.lote_id !== null &&
    String(ficha.lote_id).trim() !== ''
  ) {
    return String(ficha.lote_id).trim();
  }
  return null;
}

// Procedencia en lenguaje del analista: el backend informa
// "ingreso api" / "ingreso por lote" — la UI los traduce.
export function getFichaOrigenEtiqueta(ficha: FichaIncidente): string {
  const lote = getFichaLoteId(ficha);
  if (lote) return 'Carga por lote';
  const origen = typeof ficha.origen === 'string' ? ficha.origen.trim() : '';
  if (origen.toLowerCase().includes('lote')) return 'Carga por lote';
  return 'Ingreso individual';
}

// Etiqueta compacta con trazabilidad del lote, para la tabla y filtros.
export function getFichaOrigenLote(ficha: FichaIncidente): string | null {
  const lote = getFichaLoteId(ficha);
  if (lote) return `Carga por lote (${lote})`;
  return getFichaOrigenEtiqueta(ficha);
}

export function extractLoteResumen(res: LoteRespuesta): {
  creados: number;
  duplicados: number;
  rechazados: number;
  idsCreados: Array<string | number>;
  rechazos: RechazoLoteItem[];
} {
  const ids = Array.isArray(res.fichas)
    ? res.fichas
    : Array.isArray(res.ids_creados)
      ? res.ids_creados
      : Array.isArray(res.fichas_creadas)
        ? res.fichas_creadas
        : [];

  const creados =
    typeof res.creados === 'number'
      ? res.creados
      : typeof res.cantidad_creados === 'number'
        ? res.cantidad_creados
        : ids.length;

  const duplicados =
    typeof res.duplicados === 'number'
      ? res.duplicados
      : typeof res.cantidad_duplicados === 'number'
        ? res.cantidad_duplicados
        : 0;

  const rechazosRaw = Array.isArray(res.rechazados)
    ? res.rechazados
    : Array.isArray(res.rechazos)
      ? res.rechazos
      : Array.isArray(res.detalle_rechazos)
        ? res.detalle_rechazos
        : [];

  const rechazados =
    typeof res.rechazados === 'number'
      ? res.rechazados
      : typeof res.cantidad_rechazados === 'number'
        ? res.cantidad_rechazados
        : rechazosRaw.length;

  return {
    creados,
    duplicados,
    rechazados,
    idsCreados: ids,
    rechazos: rechazosRaw,
  };
}

export function validateJsonBatchText(rawJson: string): {
  valid: boolean;
  payload?: LoteJsonPayload;
  error?: string;
} {
  if (!rawJson.trim()) {
    return { valid: false, error: 'Ingresá el contenido JSON con los reportes.' };
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(rawJson);
  } catch {
    return { valid: false, error: 'El texto ingresado no tiene un formato JSON válido.' };
  }

  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    return {
      valid: false,
      error: 'El JSON debe ser un objeto con la propiedad "reportes".',
    };
  }

  const obj = parsed as Record<string, unknown>;
  if (!Array.isArray(obj.reportes)) {
    return {
      valid: false,
      error: 'Falta el arreglo "reportes" dentro del objeto JSON.',
    };
  }

  if (obj.reportes.length === 0) {
    return {
      valid: false,
      error: 'El arreglo "reportes" debe contener al menos un reporte.',
    };
  }

  if (obj.reportes.length > MAX_LOTE_REPORTES) {
    return {
      valid: false,
      error: `El lote supera el límite máximo de ${MAX_LOTE_REPORTES} reportes (encontrados: ${obj.reportes.length}).`,
    };
  }

  for (let i = 0; i < obj.reportes.length; i += 1) {
    const item = obj.reportes[i];
    if (!item || typeof item !== 'object' || Array.isArray(item)) {
      return {
        valid: false,
        error: `El elemento #${i + 1} de "reportes" debe ser un objeto.`,
      };
    }
    const texto = (item as Record<string, unknown>).texto;
    if (typeof texto !== 'string' || texto.trim().length === 0) {
      return {
        valid: false,
        error: `El reporte #${i + 1} no contiene un campo "texto" válido y no vacío.`,
      };
    }
    if (texto.length > MAX_TEXTO_CARACTERES) {
      return {
        valid: false,
        error: `El reporte #${i + 1} excede el límite de ${MAX_TEXTO_CARACTERES} caracteres.`,
      };
    }
  }

  return { valid: true, payload: parsed as LoteJsonPayload };
}

export async function validateTxtBatchFile(file: File): Promise<{
  valid: boolean;
  lineCount?: number;
  error?: string;
}> {
  const lower = file.name.toLowerCase();
  if (!lower.endsWith('.txt')) {
    return {
      valid: false,
      error: 'Formato no admitido. Solo se permiten archivos con extensión .txt en codificación UTF-8.',
    };
  }

  if (file.size === 0) {
    return { valid: false, error: 'El archivo seleccionado está vacío.' };
  }

  if (file.size > MAX_LOTE_TXT_BYTES) {
    return {
      valid: false,
      error: `El archivo supera el límite máximo de 100 KB (${Math.ceil(file.size / 1024)} KB).`,
    };
  }

  let content: string;
  try {
    const buffer = await file.arrayBuffer();
    const decoder = new TextDecoder('utf-8', { fatal: true });
    content = decoder.decode(buffer);
  } catch {
    return {
      valid: false,
      error: 'El archivo no está codificado en UTF-8 válido.',
    };
  }

  const lines = content
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l.length > 0);

  if (lines.length === 0) {
    return {
      valid: false,
      error: 'El archivo no contiene líneas de texto con reportes.',
    };
  }

  if (lines.length > MAX_LOTE_REPORTES) {
    return {
      valid: false,
      error: `El archivo contiene ${lines.length} líneas con texto y el máximo permitido es ${MAX_LOTE_REPORTES}.`,
    };
  }

  for (let i = 0; i < lines.length; i += 1) {
    if (lines[i].length > MAX_TEXTO_CARACTERES) {
      return {
        valid: false,
        error: `La línea ${i + 1} excede el máximo de ${MAX_TEXTO_CARACTERES} caracteres.`,
      };
    }
  }

  return { valid: true, lineCount: lines.length };
}

// ------------------------------------------------------------------
// Presentación de claves técnicas (indicadores, señales, phishing)
// ------------------------------------------------------------------

// Etiqueta legible de una clave técnica: primero el mapa oficial de
// presentación; si la clave no está catalogada, conversión
// conservadora (guiones bajos → espacios + mayúscula inicial). Nunca
// inventa una traducción semántica.
export function etiquetaClave(
  clave: string,
  mapa?: Record<string, string>
): string {
  const k = clave.trim();
  if (!k) return '';
  const etiqueta = mapa?.[k];
  if (etiqueta) return etiqueta;
  return capitalizeFirst(k.replace(/_/g, ' '));
}

// Normaliza una clave para comparación: minúsculas y sin tildes, de
// modo que «sí»/«si» y «organización»/«organizacion» coincidan con
// las opciones declaradas en la configuración de campos.
export function normalizarClave(texto: string): string {
  return texto
    .trim()
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '');
}

// Valor legible para una lista de fragmentos/valores crudos:
// resuelve cada elemento en el mapa (si existe) o lo capitaliza.
function valoresLegibles(
  valores: unknown,
  mapa?: Record<string, string>
): string {
  if (!Array.isArray(valores)) return '';
  const partes = valores
    .filter((v): v is string => typeof v === 'string' && v.trim() !== '')
    .map((v) =>
      mapa ? (mapa[v.trim()] ?? capitalizeFirst(v.trim())) : capitalizeFirst(v.trim())
    );
  return partes.join(', ');
}

// Indicadores estructurados: [{tipo: "mencion_canales", valores: ["correo"]}]
// → "Mención de canales de contacto: Correo".
export function getFichaIndicadoresTexto(ficha: FichaIncidente): string[] {
  const raw = ficha.indicadores;
  if (!Array.isArray(raw)) return [];
  const out: string[] = [];
  for (const item of raw) {
    if (!item || typeof item !== 'object') continue;
    const rec = item as Record<string, unknown>;
    const tipo = typeof rec.tipo === 'string' ? rec.tipo : '';
    const etiqueta = etiquetaClave(tipo, ETIQUETAS_TIPO_INDICADOR);
    const vals = valoresLegibles(rec.valores);
    out.push(vals ? `${etiqueta}: ${vals}` : etiqueta);
  }
  return out;
}

// Señales: {engano: ["phishing"], datos_expuestos: ["credenciales"]}
// → "Engaño o suplantación: Phishing". Las listas son fragmentos
// afirmados del texto — se capitalizan sin alterar su contenido.
export function getFichaSenialesTexto(ficha: FichaIncidente): string[] {
  const raw = ficha.seniales ?? ficha.senales;
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return [];
  const out: string[] = [];
  for (const [clave, valores] of Object.entries(
    raw as Record<string, unknown>
  )) {
    const vals = valoresLegibles(valores);
    const etiqueta = etiquetaClave(clave, ETIQUETAS_SENIAL);
    if (vals) {
      out.push(`${etiqueta}: ${vals}`);
    } else if (typeof valores === 'string' && valores.trim()) {
      out.push(`${etiqueta}: ${capitalizeFirst(valores.trim())}`);
    }
  }
  return out;
}

// Fragmentos de evidencia citados del texto: «frag1», «frag2».
function evidenciaTexto(frags: unknown): string {
  if (!Array.isArray(frags)) return '';
  const citas = frags
    .filter((f): f is string => typeof f === 'string' && f.trim() !== '')
    .slice(0, 2)
    .map((f) => `«${f.trim()}»`);
  return citas.length ? ` (evidencia: ${citas.join(', ')})` : '';
}

// Análisis de phishing: estructura multivaluada del backend
// (relaciones.py _analisis_phishing) → líneas legibles por dimensión.
export function getFichaPhishingTexto(ficha: FichaIncidente): string[] {
  const ph = ficha.phishing;
  if (!ph || typeof ph !== 'object' || Array.isArray(ph)) return [];
  const rec = ph as Record<string, unknown>;
  const ev =
    rec.evidencia &&
    typeof rec.evidencia === 'object' &&
    !Array.isArray(rec.evidencia)
      ? (rec.evidencia as Record<string, unknown>)
      : {};
  const evDe = (dim: string, clave: string): string => {
    const sub = ev[dim];
    if (sub && typeof sub === 'object' && !Array.isArray(sub)) {
      return evidenciaTexto((sub as Record<string, unknown>)[clave]);
    }
    return '';
  };

  const lineas: string[] = [];
  const agregarLista = (
    dim: string,
    titulo: string,
    mapa: Record<string, string>
  ) => {
    const valores = rec[dim];
    if (!Array.isArray(valores)) return;
    const partes = valores
      .filter((v): v is string => typeof v === 'string' && v.trim() !== '')
      .map(
        (v) =>
          `${mapa[v.trim()] ?? capitalizeFirst(v.trim().replace(/_/g, ' '))}${evDe(dim, v.trim())}`
      );
    if (partes.length) lineas.push(`${titulo}: ${partes.join('; ')}`);
  };

  if (typeof rec.estado === 'string' && rec.estado.trim()) {
    lineas.push(`Estado del análisis: ${capitalizeFirst(rec.estado.trim())}`);
  }
  agregarLista('modalidades', 'Modalidad del engaño', ETIQUETAS_MODALIDAD_PHISHING);
  agregarLista('canal', 'Canal de contacto', ETIQUETAS_CANAL);
  agregarLista('recurso', 'Recurso del engaño', ETIQUETAS_RECURSO_PHISHING);
  agregarLista('suplantacion', 'Entidad suplantada', ETIQUETAS_SUPLANTACION);
  agregarLista('objetivo', 'Objetivo del engaño', ETIQUETAS_OBJETIVO_PHISHING);
  agregarLista(
    'accion_solicitada',
    'Acción solicitada a la víctima',
    ETIQUETAS_ACCION_SOLICITADA
  );
  agregarLista(
    'informacion_buscada',
    'Información solicitada',
    ETIQUETAS_INFORMACION_BUSCADA
  );
  agregarLista(
    'resultado_observado',
    'Resultado observado',
    ETIQUETAS_RESULTADO_OBSERVADO
  );
  agregarLista('tecnicas', 'Técnicas identificadas', ETIQUETAS_TECNICA_PHISHING);
  agregarLista(
    'estrategia_segmentacion',
    'Estrategia de segmentación',
    ETIQUETAS_ESTRATEGIA_PHISHING
  );

  // Indicios: señales débiles explícitamente no confirmadas.
  const indicios = rec.indicios;
  if (Array.isArray(indicios)) {
    const partes = indicios
      .filter((i) => i && typeof i === 'object')
      .map((i) => {
        const r = i as Record<string, unknown>;
        const tipo = typeof r.tipo === 'string' ? r.tipo : '';
        const detalle =
          typeof r.detalle === 'string' && r.detalle.trim()
            ? ` — ${capitalizeFirst(r.detalle.trim())}`
            : '';
        return `${etiquetaClave(tipo, ETIQUETAS_TIPO_INDICIO)}${detalle}${evidenciaTexto(r.evidencia)}`;
      });
    if (partes.length) {
      lineas.push(`Indicios no confirmados: ${partes.join('; ')}`);
    }
  }
  return lineas;
}

// Categorías relacionadas: [{categoria: "R5", relacion: "…",
// origen: "revision_humana"}] → línea con denominación oficial y
// origen legible.
export function getFichaCategoriasRelacionadasTexto(
  ficha: FichaIncidente
): string[] {
  const raw = ficha.categorias_relacionadas;
  if (!Array.isArray(raw)) return [];
  const out: string[] = [];
  for (const item of raw) {
    if (!item || typeof item !== 'object') continue;
    const rec = item as Record<string, unknown>;
    const cat =
      typeof rec.categoria === 'string' ? rec.categoria.trim() : '';
    const encabezado = cat
      ? `${cat} — ${nombreCategoria(cat) ?? 'categoría'}`
      : 'Categoría relacionada';
    const partes: string[] = [];
    if (typeof rec.relacion === 'string' && rec.relacion.trim()) {
      partes.push(capitalizeFirst(rec.relacion.trim()));
    }
    if (typeof rec.tipo === 'string' && rec.tipo.trim()) {
      partes.push(
        `Tipo de vínculo: ${etiquetaClave(rec.tipo, ETIQUETAS_TIPO_RELACION)}`
      );
    }
    if (typeof rec.origen === 'string' && rec.origen.trim()) {
      partes.push(
        `Origen: ${etiquetaClave(rec.origen, ETIQUETAS_ORIGEN_RELACION)}`
      );
    }
    out.push(
      partes.length ? `${encabezado}: ${partes.join(' · ')}` : encabezado
    );
  }
  return out;
}

// Resumen del reporte: el backend a veces guarda el código crudo
// («R4», «R6 · vía portal interno»). Se expande el código con su
// denominación oficial; el resto del texto no se altera.
export function getFichaResumenTexto(ficha: FichaIncidente): string | null {
  const raw = typeof ficha.resumen === 'string' ? ficha.resumen.trim() : '';
  if (!raw) return null;
  // El backend a veces persiste el código de categoría («R4»,
  // «R6 · vía portal interno») o el estado («Derivada (baja
  // confianza)») como resumen — son identificadores, no un resumen
  // narrativo, y su información ya aparece en otras secciones
  // (categoría asignada, procedencia, estado). Se omite la sección
  // en lugar de presentarlos como prosa. El dato no se modifica.
  if (/^R[1-6]\b/i.test(raw)) return null;
  if (/^derivada\b/i.test(raw)) return null;
  return capitalizeFirst(raw);
}
