import { AlertCircle, KeyRound } from 'lucide-react';
import type { ApiErrorParsed } from '../types/cibertriaje';

interface ErrorAlertProps {
  error: ApiErrorParsed | string | null;
  onOpenAuth?: () => void;
  onDismiss?: () => void;
}

export function ErrorAlert({ error, onOpenAuth, onDismiss }: ErrorAlertProps) {
  if (!error) return null;

  const isString = typeof error === 'string';
  const title = isString ? 'No se pudo completar la acción' : error.title;
  const message = isString ? error : error.message;
  const details = isString ? [] : error.details;
  const showAuthButton =
    !isString &&
    (error.code === 'UNAUTHORIZED' ||
      error.code === 'RATE_LIMITED' ||
      error.code === 'CONFIG_ERROR') &&
    Boolean(onOpenAuth);

  return (
    <div
      role="alert"
      className="rounded-lg border border-red-500/35 bg-red-950/35 px-4 py-3.5 text-sm text-red-100"
    >
      <div className="flex items-start gap-3">
        <AlertCircle
          className="mt-0.5 h-4 w-4 shrink-0 text-red-400"
          aria-hidden="true"
        />
        <div className="min-w-0 flex-1 space-y-1.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-medium text-red-200">{title}</p>
            {!isString && error.status !== null && (
              <span className="font-mono text-xs text-red-300/80 tabular-nums">
                HTTP {error.status}
              </span>
            )}
          </div>
          <p className="text-red-100/90 leading-relaxed">{message}</p>

          {details.length > 1 && (
            <ul className="list-disc space-y-0.5 pl-4 text-xs text-red-200/85">
              {details.slice(1).map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          )}

          {(showAuthButton || onDismiss) && (
            <div className="flex flex-wrap items-center gap-3 pt-1.5">
              {showAuthButton && onOpenAuth && (
                <button
                  type="button"
                  onClick={onOpenAuth}
                  className="inline-flex items-center gap-1.5 rounded-md border border-red-400/40 bg-red-500/15 px-3 py-1.5 text-xs font-medium text-red-100 transition-colors hover:bg-red-500/25 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400"
                >
                  <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>
                    {error.code === 'UNAUTHORIZED' ||
                    error.code === 'RATE_LIMITED'
                      ? 'Ingresar token válido'
                      : 'Configurar conexión'}
                  </span>
                </button>
              )}
              {onDismiss && (
                <button
                  type="button"
                  onClick={onDismiss}
                  className="text-xs font-medium text-red-200/80 underline-offset-4 hover:text-red-100 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400"
                >
                  Cerrar aviso
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
