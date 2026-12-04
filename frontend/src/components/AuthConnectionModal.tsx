import { useEffect, useState, type FormEvent } from 'react';
import { Eye, EyeOff, KeyRound, X } from 'lucide-react';
import { normalizeBaseUrl, validateApiBaseUrl } from '../services/api';

interface AuthConnectionModalProps {
  isOpen: boolean;
  onClose: () => void;
  apiBaseUrl: string;
  envBaseUrl: string;
  token: string;
  authPromptReason: string | null;
  demoMode: boolean;
  onSaveConnection: (nextBaseUrl: string, nextToken: string) => void;
  onToggleDemoMode: (enable: boolean) => void;
}

export function AuthConnectionModal({
  isOpen,
  onClose,
  apiBaseUrl,
  envBaseUrl,
  token,
  authPromptReason,
  demoMode,
  onSaveConnection,
  onToggleDemoMode,
}: AuthConnectionModalProps) {
  const [urlInput, setUrlInput] = useState(apiBaseUrl);
  const [tokenInput, setTokenInput] = useState(token);
  const [showToken, setShowToken] = useState(false);
  const [urlError, setUrlError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      setUrlInput(apiBaseUrl);
      setTokenInput(token);
      setShowToken(false);
      setUrlError(null);
    }
  }, [isOpen, apiBaseUrl, token]);

  if (!isOpen) return null;

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const cleanedUrl = normalizeBaseUrl(urlInput);
    const validationError = envBaseUrl ? null : validateApiBaseUrl(cleanedUrl);
    if (validationError) {
      setUrlError(validationError);
      return;
    }
    setUrlError(null);
    onSaveConnection(cleanedUrl, tokenInput.trim());
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="auth-modal-title"
    >
      <div className="w-full max-w-lg rounded-xl border border-[#1A2639] bg-[#0C1320] shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#1A2639] px-5 py-4">
          <div className="flex items-center gap-2.5">
            <KeyRound className="h-4 w-4 text-blue-400" aria-hidden="true" />
            <h2
              id="auth-modal-title"
              className="font-display text-base font-semibold text-slate-100"
            >
              Conexión con la API y autenticación
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar ventana"
            className="rounded-md p-1.5 text-slate-400 transition-colors hover:bg-[#111B2B] hover:text-slate-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 px-5 py-5">
          {authPromptReason && (
            <div className="rounded-lg border border-amber-500/35 bg-amber-950/30 px-3.5 py-2.5 text-xs text-amber-200">
              {authPromptReason}
            </div>
          )}

          <div className="space-y-1.5">
            <label
              htmlFor="api-base-url"
              className="block text-sm font-medium text-slate-200"
            >
              Dirección base de la API (FastAPI)
            </label>
            <input
              id="api-base-url"
              type="text"
              inputMode="url"
              value={urlInput}
              onChange={(e) => {
                setUrlInput(e.target.value);
                if (urlError) setUrlError(null);
              }}
              placeholder="Ej. http://127.0.0.1:8000"
              disabled={Boolean(envBaseUrl)}
              className="w-full rounded-lg border border-[#1E2C42] bg-[#060B13] px-3.5 py-2.5 font-mono text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:cursor-not-allowed disabled:opacity-65"
            />
            {urlError ? (
              <p className="text-xs text-red-300">{urlError}</p>
            ) : (
              <p className="text-xs text-slate-400">
                {envBaseUrl
                  ? 'Configurada mediante la variable de entorno VITE_API_BASE_URL.'
                  : 'Se toma de VITE_API_BASE_URL cuando está definida; si no, podés indicarla para esta sesión.'}
              </p>
            )}
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="demo-token-input"
              className="block text-sm font-medium text-slate-200"
            >
              Token de acceso (encabezado X-Demo-Token)
            </label>
            <div className="relative">
              <input
                id="demo-token-input"
                type={showToken ? 'text' : 'password'}
                value={tokenInput}
                onChange={(e) => setTokenInput(e.target.value)}
                placeholder="Ingresá el token requerido por el servidor"
                autoComplete="off"
                className="w-full rounded-lg border border-[#1E2C42] bg-[#060B13] py-2.5 pr-10 pl-3.5 font-mono text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
              <button
                type="button"
                onClick={() => setShowToken((prev) => !prev)}
                aria-label={showToken ? 'Ocultar token' : 'Mostrar token'}
                className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-200 focus-visible:outline-none"
              >
                {showToken ? (
                  <EyeOff className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <Eye className="h-4 w-4" aria-hidden="true" />
                )}
              </button>
            </div>
            <p className="text-xs text-slate-400">
              El token se conserva únicamente en esta pestaña del navegador mientras dure la sesión (se borra al cerrarla) y se envía en el encabezado X-Demo-Token.
            </p>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#1A2639] pt-4">
            <button
              type="button"
              onClick={() => {
                onToggleDemoMode(!demoMode);
                onClose();
              }}
              className="text-xs font-medium text-slate-300 underline-offset-4 hover:text-slate-100 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            >
              {demoMode
                ? 'Salir del modo demostración'
                : 'Explorar vista de demostración (sin servidor)'}
            </button>

            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={onClose}
                className="rounded-lg border border-[#1E2C42] px-4 py-2 text-sm font-medium text-slate-300 transition-colors hover:bg-[#111B2B] hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              >
                Cancelar
              </button>
              <button
                type="submit"
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
              >
                Guardar y usar API
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
