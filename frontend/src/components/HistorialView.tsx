import { useMemo } from 'react';
import type { ApiErrorParsed, FichaIncidente } from '../types/cibertriaje';
import { getFichaFecha } from '../utils/formatters';
import { BandejaAtencionTable } from './BandejaAtencionTable';

interface HistorialViewProps {
  fichas: FichaIncidente[];
  isLoading: boolean;
  error: ApiErrorParsed | string | null;
  demoMode: boolean;
  isApiConfigured: boolean;
  selectedFichaId: string | number | null;
  fichasNuevas?: ReadonlyArray<string>;
  resetFiltrosKey?: number;
  onRefresh: () => void;
  onSelectFicha: (ficha: FichaIncidente) => void;
  onOpenAuth: () => void;
  onEnableDemoMode: () => void;
}

export function HistorialView({
  fichas,
  isLoading,
  error,
  demoMode,
  isApiConfigured,
  selectedFichaId,
  fichasNuevas,
  resetFiltrosKey,
  onRefresh,
  onSelectFicha,
  onOpenAuth,
  onEnableDemoMode,
}: HistorialViewProps) {
  // El historial se muestra cronológico descendente (más reciente
  // primero). La bandeja de atención conserva el orden de la cola
  // por prioridad que entrega el servidor — son criterios distintos.
  const fichasCronologicas = useMemo(
    () =>
      [...fichas].sort((a, b) => {
        const ta = Date.parse(getFichaFecha(a) ?? '') || 0;
        const tb = Date.parse(getFichaFecha(b) ?? '') || 0;
        return tb - ta;
      }),
    [fichas]
  );

  return (
    <div className="space-y-4">
      <div className="space-y-1">
        <h2 className="font-display text-lg font-semibold text-slate-100">
          Historial de fichas persistidas
        </h2>
        <p className="text-xs text-slate-400">
          Consulta completa de los reportes persistidos en el servidor, ordenados del más reciente al más antiguo. Seleccioná una ficha para abrir su detalle completo y registrar la revisión humana.
        </p>
      </div>

      <BandejaAtencionTable
        title="Historial completo"
        fichas={fichasCronologicas}
        isLoading={isLoading}
        error={error}
        demoMode={demoMode}
        isApiConfigured={isApiConfigured}
        selectedFichaId={selectedFichaId}
        fichasNuevas={fichasNuevas}
            resetFiltrosKey={resetFiltrosKey}
        onRefresh={onRefresh}
        onSelectFicha={onSelectFicha}
        onOpenAuth={onOpenAuth}
        onEnableDemoMode={onEnableDemoMode}
      />
    </div>
  );
}
