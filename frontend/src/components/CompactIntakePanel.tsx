import { useState, type FormEvent } from 'react';
import {
  ChevronDown,
  ChevronUp,
  FileSpreadsheet,
  Loader2,
  Send,
} from 'lucide-react';
import {
  CAMPOS_DESCRIPTIVOS_CONFIG,
  CAMPOS_PRIORIDAD_CONFIG,
  MAX_TEXTO_CARACTERES,
} from '../config/triageOptions';
import {
  CibertriajeApiError,
  enviarReporteIndividual,
  type ApiClientConfig,
} from '../services/api';
import type {
  ApiErrorParsed,
  FichaIncidente,
  LoteRespuesta,
  ReporteIndividualPayload,
} from '../types/cibertriaje';
import { BatchIntakeSection } from './BatchIntakeSection';
import { ErrorAlert } from './ErrorAlert';

interface CompactIntakePanelProps {
  apiConfig: ApiClientConfig;
  demoMode: boolean;
  onUnauthorized: () => void;
  onOpenAuth: () => void;
  onReportCreated: (ficha: FichaIncidente) => Promise<void>;
  onBatchSuccess: (result?: LoteRespuesta) => Promise<void>;
}

const INITIAL_OPTIONAL_STATE: Record<string, string> = {
  activo_critico: '',
  servicio_afectado: '',
  datos_o_dinero_comprometidos: '',
  alcance: '',
  en_curso: '',
  canal: '',
  sector: '',
  sistema_afectado: '',
  impacto: '',
  usuarios_afectados: '',
};

export function CompactIntakePanel({
  apiConfig,
  demoMode,
  onUnauthorized,
  onOpenAuth,
  onReportCreated,
  onBatchSuccess,
}: CompactIntakePanelProps) {
  const [texto, setTexto] = useState('');
  const [showOptional, setShowOptional] = useState(false);
  const [showBatch, setShowBatch] = useState(false);
  const [optionalFields, setOptionalFields] = useState<Record<string, string>>(
    INITIAL_OPTIONAL_STATE
  );
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<ApiErrorParsed | string | null>(null);

  const trimmedLength = texto.trim().length;
  const currentLength = texto.length;
  const isTooLong = currentLength > MAX_TEXTO_CARACTERES;

  const updateOptionalField = (key: string, value: string) => {
    setOptionalFields((prev) => ({ ...prev, [key]: value }));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return;

    setError(null);

    if (trimmedLength === 0) {
      setError('Ingresá o pegá el contenido del reporte antes de procesarlo.');
      return;
    }

    if (isTooLong) {
      setError(
        `El texto supera el límite máximo de ${MAX_TEXTO_CARACTERES.toLocaleString('es-AR')} caracteres.`
      );
      return;
    }

    if (demoMode) {
      setError(
        'Estás en modo demostración sin conexión real al servidor. Configurá la URL de la API FastAPI y tu token desde "Configuración" para procesar reportes reales.'
      );
      return;
    }

    const payload: ReporteIndividualPayload = {
      texto: texto.trim(),
    };

    const clavesPrioridad = new Set<string>(
      CAMPOS_PRIORIDAD_CONFIG.map((c) => c.key)
    );
    const campos: Record<string, string> = {};
    for (const [key, val] of Object.entries(optionalFields)) {
      const cleaned = val.trim();
      if (cleaned.length === 0) continue;
      if (clavesPrioridad.has(key)) {
        campos[key] = cleaned;
      } else {
        (payload as unknown as Record<string, string>)[key] = cleaned;
      }
    }
    if (Object.keys(campos).length > 0) {
      payload.campos = campos;
    }

    setIsSubmitting(true);
    try {
      const created = await enviarReporteIndividual(apiConfig, payload);
      setTexto('');
      setOptionalFields(INITIAL_OPTIONAL_STATE);
      await onReportCreated(created);
    } catch (err) {
      if (err instanceof CibertriajeApiError) {
        setError(err.parsed);
        if (err.parsed.code === 'UNAUTHORIZED') {
          onUnauthorized();
        }
      } else {
        setError('No se pudo procesar el reporte por un error inesperado.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section aria-labelledby="recepcion-titulo" className="space-y-3">
      <form
        onSubmit={handleSubmit}
        noValidate
        className="cyber-card rounded-xl p-4 sm:p-5 space-y-3.5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-0.5">
            <h2
              id="recepcion-titulo"
              className="font-display text-base font-semibold text-white"
            >
              Recepción de reporte
            </h2>
            <p className="text-xs text-slate-300/85">
              Pegá o redactá el texto recibido para obtener una clasificación y orientación inicial de prioridad.
            </p>
          </div>

          <div className="flex items-center gap-4">
            <span
              className={`font-mono text-xs tabular-nums ${
                isTooLong
                  ? 'font-medium text-red-400'
                  : currentLength > MAX_TEXTO_CARACTERES * 0.9
                    ? 'text-amber-300'
                    : 'text-slate-400'
              }`}
            >
              {currentLength.toLocaleString('es-AR')} /{' '}
              {MAX_TEXTO_CARACTERES.toLocaleString('es-AR')} caracteres
            </span>

            <button
              type="button"
              onClick={() => setShowBatch((prev) => !prev)}
              aria-expanded={showBatch}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md border border-blue-400/25 bg-[#060F20] px-2.5 py-1 text-xs font-medium text-cyan-300 transition-colors hover:border-blue-400/50 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
            >
              <FileSpreadsheet className="h-3.5 w-3.5 text-blue-400" aria-hidden="true" />
              <span>{showBatch ? 'Ocultar carga múltiple' : 'Carga múltiple'}</span>
            </button>
          </div>
        </div>

        <div className="flex flex-col gap-3 lg:flex-row lg:items-end">
          <div className="flex-1">
            <label htmlFor="reporte-texto" className="sr-only">
              Texto del reporte de incidente
            </label>
            <textarea
              id="reporte-texto"
              rows={3}
              value={texto}
              onChange={(e) => {
                setTexto(e.target.value);
                if (error) setError(null);
              }}
              placeholder="Ejemplo: Se recibió un correo electrónico que solicita validar credenciales en un enlace externo y varios usuarios hicieron clic..."
              disabled={isSubmitting}
              className="w-full resize-y rounded-lg border border-blue-400/25 bg-[#040A16]/95 px-3.5 py-2.5 text-sm leading-relaxed text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400 disabled:opacity-60"
            />
          </div>

          <div className="flex items-center justify-end shrink-0">
            <button
              type="submit"
              disabled={isSubmitting || isTooLong}
              className="inline-flex items-center justify-center gap-2 whitespace-nowrap shrink-0 rounded-lg border border-blue-400/50 bg-gradient-to-r from-blue-600 to-blue-500 px-5 py-2.5 text-sm font-medium text-white shadow-[0_0_20px_rgba(37,99,235,0.3)] transition-all hover:from-blue-500 hover:to-cyan-500 disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  <span>Procesando...</span>
                </>
              ) : (
                <>
                  <Send className="h-4 w-4" aria-hidden="true" />
                  <span>Procesar reporte</span>
                </>
              )}
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <button
            type="button"
            onClick={() => setShowOptional((prev) => !prev)}
            aria-expanded={showOptional}
            aria-controls="datos-adicionales-panel"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-300 transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400 rounded-sm"
          >
            {showOptional ? (
              <ChevronUp className="h-3.5 w-3.5 text-blue-400" aria-hidden="true" />
            ) : (
              <ChevronDown className="h-3.5 w-3.5 text-blue-400" aria-hidden="true" />
            )}
            <span>Datos adicionales (opcional)</span>
          </button>

          <span className="text-[11px] text-slate-400">
            Solo el texto es obligatorio · No es necesario completar campos adicionales para enviar
          </span>
        </div>

        {showOptional && (
          <div
            id="datos-adicionales-panel"
            className="space-y-4 rounded-lg border border-blue-500/20 bg-[#040A16]/90 p-4"
          >
            <div className="space-y-2.5">
              <p className="text-xs font-semibold text-slate-200">
                Campos de contexto para prioridad
              </p>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
                {CAMPOS_PRIORIDAD_CONFIG.map((campo) => (
                  <div key={campo.key} className="space-y-1">
                    <label
                      htmlFor={`campo-${campo.key}`}
                      className="block text-[11px] font-medium text-slate-300"
                    >
                      {campo.label}
                    </label>
                    <select
                      id={`campo-${campo.key}`}
                      value={optionalFields[campo.key]}
                      onChange={(e) =>
                        updateOptionalField(campo.key, e.target.value)
                      }
                      disabled={isSubmitting}
                      className="w-full rounded-md border border-blue-400/20 bg-[#081326] px-2.5 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                    >
                      <option value="">Sin especificar</option>
                      {campo.options.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2.5 border-t border-blue-500/15 pt-3">
              <p className="text-xs font-semibold text-slate-200">
                Campos descriptivos (texto libre)
              </p>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
                {CAMPOS_DESCRIPTIVOS_CONFIG.map((campo) => (
                  <div key={campo.key} className="space-y-1">
                    <label
                      htmlFor={`campo-${campo.key}`}
                      className="block text-[11px] font-medium text-slate-300"
                    >
                      {campo.label}
                    </label>
                    <input
                      id={`campo-${campo.key}`}
                      type="text"
                      value={optionalFields[campo.key]}
                      onChange={(e) =>
                        updateOptionalField(campo.key, e.target.value)
                      }
                      onKeyDown={(e) => {
                        // Enter / «Ir» del teclado móvil no debe enviar
                        // el formulario: el envío es solo por el botón.
                        if (e.key === 'Enter') e.preventDefault();
                      }}
                      placeholder={campo.placeholder}
                      disabled={isSubmitting}
                      className="w-full rounded-md border border-blue-400/20 bg-[#081326] px-2.5 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                    />
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        <ErrorAlert
          error={error}
          onOpenAuth={onOpenAuth}
          onDismiss={() => setError(null)}
        />
      </form>

      {showBatch && (
        <BatchIntakeSection
          apiConfig={apiConfig}
          demoMode={demoMode}
          onUnauthorized={onUnauthorized}
          onOpenAuth={onOpenAuth}
          onBatchSuccess={async (res) => {
            setError(null);
            await onBatchSuccess(res);
          }}
          onClose={() => setShowBatch(false)}
        />
      )}
    </section>
  );
}
