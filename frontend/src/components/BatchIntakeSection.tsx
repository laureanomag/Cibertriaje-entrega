import { useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { FileCode2, FileText, Loader2, Upload, X } from 'lucide-react';
import {
  MAX_LOTE_REPORTES,
  MAX_LOTE_TXT_BYTES,
  MAX_TEXTO_CARACTERES,
} from '../config/triageOptions';
import {
  CibertriajeApiError,
  enviarLoteJson,
  enviarLoteTxt,
  type ApiClientConfig,
} from '../services/api';
import type { ApiErrorParsed, LoteRespuesta } from '../types/cibertriaje';
import {
  capitalizeFirst,
  extractLoteResumen,
  validateJsonBatchText,
  validateTxtBatchFile,
} from '../utils/formatters';
import { ErrorAlert } from './ErrorAlert';

type BatchMode = 'txt' | 'json';

interface BatchIntakeSectionProps {
  apiConfig: ApiClientConfig;
  demoMode: boolean;
  onUnauthorized: () => void;
  onOpenAuth: () => void;
  onBatchSuccess: (result?: LoteRespuesta) => Promise<void>;
  onClose?: () => void;
}

export function BatchIntakeSection({
  apiConfig,
  demoMode,
  onUnauthorized,
  onOpenAuth,
  onBatchSuccess,
  onClose,
}: BatchIntakeSectionProps) {
  const [mode, setMode] = useState<BatchMode>('txt');
  const [jsonInput, setJsonInput] = useState('');
  const [jsonFileInfo, setJsonFileInfo] = useState<{
    name: string;
    sizeKB: string;
  } | null>(null);
  const [selectedTxtFile, setSelectedTxtFile] = useState<File | null>(null);
  const [txtLineCount, setTxtLineCount] = useState<number | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<ApiErrorParsed | string | null>(null);
  const [result, setResult] = useState<LoteRespuesta | null>(null);

  const txtInputRef = useRef<HTMLInputElement | null>(null);
  const jsonFileInputRef = useRef<HTMLInputElement | null>(null);

  const handleTxtFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    setError(null);
    setResult(null);
    const file = e.target.files?.[0] ?? null;
    if (!file) {
      setSelectedTxtFile(null);
      setTxtLineCount(null);
      return;
    }

    const validation = await validateTxtBatchFile(file);
    if (!validation.valid) {
      setSelectedTxtFile(null);
      setTxtLineCount(null);
      setError(validation.error || 'Archivo inválido.');
      if (txtInputRef.current) txtInputRef.current.value = '';
      return;
    }

    setSelectedTxtFile(file);
    setTxtLineCount(validation.lineCount ?? null);
  };

  const handleJsonFileLoad = async (e: ChangeEvent<HTMLInputElement>) => {
    setError(null);
    setResult(null);
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.json')) {
      setJsonFileInfo(null);
      setError(
        'Formato no admitido. Cibertriaje solo admite archivos .txt y .json.'
      );
      if (jsonFileInputRef.current) jsonFileInputRef.current.value = '';
      return;
    }
    try {
      const content = await file.text();
      setJsonInput(content);
      setJsonFileInfo({
        name: file.name,
        sizeKB: (file.size / 1024).toFixed(1),
      });
    } catch {
      setJsonFileInfo(null);
      setError('No se pudo leer el archivo JSON seleccionado.');
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return;

    setError(null);
    setResult(null);

    if (demoMode) {
      setError(
        'La carga múltiple requiere conexión activa con la API FastAPI. Salí del modo demostración desde "Conexión y token" para enviar un lote real.'
      );
      return;
    }

    if (mode === 'json') {
      const check = validateJsonBatchText(jsonInput);
      if (!check.valid || !check.payload) {
        setError(check.error || 'JSON inválido.');
        return;
      }

      setIsSubmitting(true);
      try {
        const res = await enviarLoteJson(apiConfig, check.payload);
        setResult(res);
        // Evita el reenvío accidental del mismo contenido (E4): la
        // carga queda consumida y el usuario elige el siguiente archivo.
        setJsonInput('');
        setJsonFileInfo(null);
        if (jsonFileInputRef.current) jsonFileInputRef.current.value = '';
        await onBatchSuccess(res);
      } catch (err) {
        if (err instanceof CibertriajeApiError) {
          setError(err.parsed);
          if (err.parsed.code === 'UNAUTHORIZED') {
            onUnauthorized();
          }
        } else {
          setError('Ocurrió un error inesperado al enviar el lote JSON.');
        }
      } finally {
        setIsSubmitting(false);
      }
    } else {
      if (!selectedTxtFile) {
        setError('Seleccioná un archivo .txt en codificación UTF-8 antes de enviar.');
        return;
      }

      const check = await validateTxtBatchFile(selectedTxtFile);
      if (!check.valid) {
        setError(check.error || 'El archivo .txt no es válido.');
        return;
      }

      setIsSubmitting(true);
      try {
        const res = await enviarLoteTxt(apiConfig, selectedTxtFile);
        setResult(res);
        setSelectedTxtFile(null);
        setTxtLineCount(null);
        if (txtInputRef.current) txtInputRef.current.value = '';
        await onBatchSuccess(res);
      } catch (err) {
        if (err instanceof CibertriajeApiError) {
          setError(err.parsed);
          if (err.parsed.code === 'UNAUTHORIZED') {
            onUnauthorized();
          }
        } else {
          setError('Ocurrió un error inesperado al enviar el archivo TXT.');
        }
      } finally {
        setIsSubmitting(false);
      }
    }
  };

  const resumen = result ? extractLoteResumen(result) : null;

  return (
    <div className="cyber-card rounded-xl p-4 sm:p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-blue-500/15 pb-3">
        <div className="space-y-0.5">
          <h3 className="font-display text-sm font-semibold text-slate-100">
            Carga múltiple por lote (exclusivo TXT / JSON)
          </h3>
          <p className="text-xs text-slate-400 tabular-nums">
            Hasta {MAX_LOTE_REPORTES} reportes · Máximo{' '}
            {MAX_TEXTO_CARACTERES.toLocaleString('es-AR')} caracteres por reporte · TXT hasta{' '}
            {MAX_LOTE_TXT_BYTES / 1024} KB (UTF-8)
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div
            role="tablist"
            aria-label="Modalidad de carga múltiple"
            className="inline-flex rounded-lg border border-blue-400/20 bg-[#050B16]/90 p-0.5"
          >
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'txt'}
              onClick={() => {
                setMode('txt');
                setError(null);
              }}
              className={`inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                mode === 'txt'
                  ? 'bg-[#162338] text-slate-100'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <FileText className="h-3.5 w-3.5" aria-hidden="true" />
              <span>TXT</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'json'}
              onClick={() => {
                setMode('json');
                setError(null);
              }}
              className={`inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                mode === 'json'
                  ? 'bg-[#162338] text-slate-100'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <FileCode2 className="h-3.5 w-3.5" aria-hidden="true" />
              <span>JSON</span>
            </button>
          </div>

          {onClose && (
            <button
              type="button"
              onClick={onClose}
              aria-label="Ocultar carga múltiple"
              className="rounded-md p-1.5 text-slate-400 hover:bg-[#111B2B] hover:text-slate-200"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === 'txt' ? (
          <div className="space-y-2">
            <label
              htmlFor="lote-txt-file"
              className="block text-xs font-medium text-slate-200"
            >
              Archivo TXT en codificación UTF-8 (un reporte por línea)
            </label>
            <div className="rounded-lg border border-dashed border-blue-400/30 bg-[#050B16]/90 p-3.5">
              <input
                ref={txtInputRef}
                id="lote-txt-file"
                type="file"
                accept=".txt,text/plain"
                onChange={handleTxtFileChange}
                className="block w-full text-xs text-slate-300 file:mr-3 file:rounded-md file:border file:border-[#1E2C42] file:bg-[#111B2B] file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-slate-200 hover:file:bg-[#18263D]"
              />
              {selectedTxtFile && (
                <p className="mt-2 text-xs text-slate-400 tabular-nums">
                  Seleccionado:{' '}
                  <span className="text-slate-200">{selectedTxtFile.name}</span> ·{' '}
                  {(selectedTxtFile.size / 1024).toFixed(1)} KB
                  {txtLineCount !== null
                    ? ` · ${txtLineCount} líneas con reporte`
                    : ''}
                </p>
              )}
            </div>
          </div>
        ) : (
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label
                htmlFor="lote-json-textarea"
                className="block text-xs font-medium text-slate-200"
              >
                Carga en formato JSON
              </label>
              <div>
                <input
                  ref={jsonFileInputRef}
                  type="file"
                  accept=".json,application/json"
                  onChange={handleJsonFileLoad}
                  className="hidden"
                  id="lote-json-file"
                />
                <label
                  htmlFor="lote-json-file"
                  className="cursor-pointer text-xs font-medium text-blue-400 underline-offset-4 hover:text-blue-300 hover:underline"
                >
                  Cargar archivo .json
                </label>
                {jsonFileInfo && (
                  <p className="mt-1 text-[11px] text-slate-400 tabular-nums">
                    Archivo cargado:{' '}
                    <span className="text-slate-200">{jsonFileInfo.name}</span> ·{' '}
                    {jsonFileInfo.sizeKB} KB
                  </p>
                )}
              </div>
            </div>

            <textarea
              id="lote-json-textarea"
              rows={5}
              value={jsonInput}
              onChange={(e) => setJsonInput(e.target.value)}
              placeholder={'{\n  "reportes": [\n    { "texto": "Reporte 1" },\n    { "texto": "Reporte 2" }\n  ]\n}'}
              spellCheck={false}
              className="w-full rounded-lg border border-blue-400/20 bg-[#050B16]/90 p-3 font-mono text-xs leading-relaxed text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
            />
            <p className="text-[11px] text-slate-400">
              Estructura:{' '}
              <code className="font-mono text-slate-300">
                {'{"reportes":[{"texto":"Reporte 1"},{"texto":"Reporte 2"}]}'}
              </code>
            </p>
          </div>
        )}

        <ErrorAlert
          error={error}
          onOpenAuth={onOpenAuth}
          onDismiss={() => setError(null)}
        />

        <div className="flex items-center justify-end">
          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 rounded-lg border border-[#253652] bg-[#111B2B] px-4 py-2 text-xs font-medium text-slate-100 transition-colors hover:bg-[#18253B] disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                <span>Procesando lote...</span>
              </>
            ) : (
              <>
                <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Procesar lote</span>
              </>
            )}
          </button>
        </div>
      </form>

      {resumen && (
        <div className="space-y-3 border-t border-blue-500/15 pt-3">
          <p className="text-xs font-semibold text-slate-200">
            Resumen de carga múltiple (bandeja actualizada desde el servidor)
          </p>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-lg border border-blue-400/20 bg-[#050B16]/90 px-3.5 py-2.5">
              <p className="text-[11px] text-slate-400">Reportes creados</p>
              <p className="mt-0.5 font-mono text-lg font-semibold text-emerald-400 tabular-nums">
                {resumen.creados}
              </p>
            </div>
            <div className="rounded-lg border border-blue-400/20 bg-[#050B16]/90 px-3.5 py-2.5">
              <p className="text-[11px] text-slate-400">Duplicados</p>
              <p className="mt-0.5 font-mono text-lg font-semibold text-slate-200 tabular-nums">
                {resumen.duplicados}
              </p>
            </div>
            <div className="rounded-lg border border-blue-400/20 bg-[#050B16]/90 px-3.5 py-2.5">
              <p className="text-[11px] text-slate-400">Rechazados</p>
              <p className="mt-0.5 font-mono text-lg font-semibold text-amber-300 tabular-nums">
                {resumen.rechazados}
              </p>
            </div>
          </div>

          {resumen.idsCreados.length > 0 && (
            <p className="text-xs text-slate-400">
              Identificadores creados:{' '}
              <span className="font-mono text-slate-200 tabular-nums">
                {resumen.idsCreados.map(String).join(', ')}
              </span>
            </p>
          )}

          {resumen.rechazos.length > 0 && (
            <ul className="divide-y divide-blue-500/15 rounded-lg border border-blue-400/20 bg-[#050B16]/90">
              {resumen.rechazos.map((item, idx) => {
                const linea = item.linea ?? item.indice;
                const motivo = capitalizeFirst(
                  item.motivo ||
                    item.detalle ||
                    item.mensaje ||
                    'Rechazado por validación.'
                );
                return (
                  <li
                    key={idx}
                    className="flex flex-wrap items-baseline justify-between gap-2 px-3 py-2 text-xs"
                  >
                    <span className="font-mono text-amber-300 tabular-nums">
                      {linea !== undefined && linea !== null
                        ? `Línea ${linea}`
                        : `Elemento ${idx + 1}`}
                    </span>
                    <span className="flex-1 text-slate-300">{motivo}</span>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
