import { useEffect } from 'react';
import { X } from 'lucide-react';
import type { ApiClientConfig } from '../services/api';
import type { FichaIncidente } from '../types/cibertriaje';
import { FichaDetailContent } from './FichaDetailContent';

interface FichaDetailDrawerProps {
  ficha: FichaIncidente | null;
  onClose: () => void;
  apiConfig: ApiClientConfig;
  demoMode: boolean;
  onUnauthorized: () => void;
  onOpenAuth: () => void;
  onFichaUpdated: (updated: FichaIncidente) => void;
}

export function FichaDetailDrawer({
  ficha,
  onClose,
  apiConfig,
  demoMode,
  onUnauthorized,
  onOpenAuth,
  onFichaUpdated,
}: FichaDetailDrawerProps) {
  useEffect(() => {
    if (!ficha) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [ficha, onClose]);

  if (!ficha) return null;

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end bg-black/70 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label={`Detalle de ficha ${String(ficha.id)}`}
    >
      <button
        type="button"
        aria-label="Cerrar panel lateral"
        onClick={onClose}
        className="flex-1 cursor-default"
      />
      <aside className="relative flex h-full w-full max-w-2xl flex-col border-l border-blue-400/20 bg-[#071022] shadow-2xl">
        <div className="flex items-center justify-between border-b border-blue-500/15 px-5 py-3.5">
          <span className="text-xs font-medium text-slate-300">
            Ficha del reporte y revisión humana
          </span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar detalle"
            className="inline-flex items-center gap-1.5 rounded-md border border-blue-400/20 bg-[#050B16] px-2.5 py-1.5 text-xs font-medium text-slate-300 transition-colors hover:border-blue-400/40 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Cerrar</span>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-5 sm:px-6">
          <FichaDetailContent
            ficha={ficha}
            apiConfig={apiConfig}
            demoMode={demoMode}
            onUnauthorized={onUnauthorized}
            onOpenAuth={onOpenAuth}
            onFichaUpdated={onFichaUpdated}
          />
        </div>
      </aside>
    </div>
  );
}
