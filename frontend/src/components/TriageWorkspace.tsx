import { FileText } from 'lucide-react';
import type { ApiClientConfig } from '../services/api';
import type {
  ApiErrorParsed,
  FichaIncidente,
  LoteRespuesta,
} from '../types/cibertriaje';
import { BandejaAtencionTable } from './BandejaAtencionTable';
import { CompactIntakePanel } from './CompactIntakePanel';
import { FichaDetailContent } from './FichaDetailContent';

interface TriageWorkspaceProps {
  apiConfig: ApiClientConfig;
  demoMode: boolean;
  fichas: FichaIncidente[];
  isLoadingBandeja: boolean;
  bandejaError: ApiErrorParsed | string | null;
  selectedFicha: FichaIncidente | null;
  justProcessedId: string | number | null;
  fichasNuevas?: ReadonlyArray<string>;
  resetFiltrosKey?: number;
  onUnauthorized: () => void;
  onOpenAuth: () => void;
  onReportCreated: (ficha: FichaIncidente) => Promise<void>;
  onBatchSuccess: (result?: LoteRespuesta) => Promise<void>;
  onRefreshBandeja: () => void;
  onSelectFicha: (ficha: FichaIncidente) => void;
  onClearSelection: () => void;
  onFichaUpdated: (updated: FichaIncidente) => void;
  onOpenFullDetail: (ficha: FichaIncidente) => void;
  onEnableDemoMode: () => void;
}

export function TriageWorkspace({
  apiConfig,
  demoMode,
  fichas,
  isLoadingBandeja,
  bandejaError,
  selectedFicha,
  justProcessedId,
  fichasNuevas,
  resetFiltrosKey,
  onUnauthorized,
  onOpenAuth,
  onReportCreated,
  onBatchSuccess,
  onRefreshBandeja,
  onSelectFicha,
  onClearSelection,
  onFichaUpdated,
  onOpenFullDetail,
  onEnableDemoMode,
}: TriageWorkspaceProps) {
  const handleQueueRowClick = (ficha: FichaIncidente) => {
    onSelectFicha(ficha);
    // En pantallas pequeñas (< lg), abrir directamente el panel deslizable para consultar el detalle
    if (typeof window !== 'undefined' && window.innerWidth < 1024) {
      onOpenFullDetail(ficha);
    }
  };

  const isJustProcessed =
    selectedFicha !== null &&
    justProcessedId !== null &&
    String(selectedFicha.id) === String(justProcessedId);

  return (
    <div className="space-y-5">
      {/* 1. Área superior: Recepción de reporte (con datos adicionales colapsados y acceso discreto a carga múltiple) */}
      <CompactIntakePanel
        apiConfig={apiConfig}
        demoMode={demoMode}
        onUnauthorized={onUnauthorized}
        onOpenAuth={onOpenAuth}
        onReportCreated={onReportCreated}
        onBatchSuccess={onBatchSuccess}
      />

      {/* Resultado inmediato en pantallas pequeñas (< lg) tras procesar un reporte */}
      {selectedFicha && isJustProcessed && (
        <aside
          aria-label="Resultado del reporte recién procesado"
          className="cyber-card rounded-xl p-4 lg:hidden"
        >
          <FichaDetailContent
            ficha={selectedFicha}
            apiConfig={apiConfig}
            demoMode={demoMode}
            onUnauthorized={onUnauthorized}
            onOpenAuth={onOpenAuth}
            onFichaUpdated={onFichaUpdated}
            onClearSelection={onClearSelection}
            onExpandDrawer={() => onOpenFullDetail(selectedFicha)}
            justProcessed
          />
        </aside>
      )}

      {/* 2 y 3. Área inferior: Bandeja de atención (izquierda) + Resultado y detalle del triaje (derecha) */}
      <div className="grid items-start gap-5 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <BandejaAtencionTable
            title="Bandeja de atención"
            fichas={fichas}
            isLoading={isLoadingBandeja}
            error={bandejaError}
            demoMode={demoMode}
            isApiConfigured={Boolean(apiConfig.baseUrl.trim())}
            selectedFichaId={selectedFicha ? selectedFicha.id : null}
            fichasNuevas={fichasNuevas}
            resetFiltrosKey={resetFiltrosKey}
            onRefresh={onRefreshBandeja}
            onSelectFicha={handleQueueRowClick}
            onOpenAuth={onOpenAuth}
            onEnableDemoMode={onEnableDemoMode}
          />
        </div>

        <aside
          aria-label="Resultado y detalle del triaje"
          className="hidden lg:block lg:col-span-5 lg:sticky lg:top-4 cyber-card rounded-xl p-5"
        >
          {selectedFicha ? (
            <FichaDetailContent
              ficha={selectedFicha}
              apiConfig={apiConfig}
              demoMode={demoMode}
              onUnauthorized={onUnauthorized}
              onOpenAuth={onOpenAuth}
              onFichaUpdated={onFichaUpdated}
              onClearSelection={onClearSelection}
              onExpandDrawer={() => onOpenFullDetail(selectedFicha)}
              justProcessed={isJustProcessed}
            />
          ) : (
            <div className="flex flex-col items-center justify-center py-12 px-4 text-center space-y-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-blue-400/20 bg-blue-500/10 text-blue-300">
                <FileText className="h-5 w-5" aria-hidden="true" />
              </div>
              <p className="font-display text-sm font-medium text-slate-200">
                Sin ficha seleccionada
              </p>
              <p className="max-w-xs text-xs leading-relaxed text-slate-400">
                Procesá un reporte en el panel superior o seleccioná una ficha de la bandeja para ver su resultado, indicadores y revisión humana.
              </p>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
