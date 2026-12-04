import { CheckCircle2, X } from 'lucide-react';

interface RegistroExitosoToastProps {
  ids: ReadonlyArray<string>;
  onAbrirFicha: (id: string) => void;
  onVerEnBandeja: () => void;
  onCerrar: () => void;
}

// U1/U2: aviso persistente tras un registro exitoso. Permite abrir la
// ficha directamente (sin depender de filtros/búsqueda/orden) o
// limpiar los filtros para verla en la bandeja. No se muestra si el
// registro falló (el padre solo lo monta tras confirmación del API).
export function RegistroExitosoToast({
  ids,
  onAbrirFicha,
  onVerEnBandeja,
  onCerrar,
}: RegistroExitosoToastProps) {
  const visibles = ids.slice(0, 6);
  const restantes = ids.length - visibles.length;
  return (
    <div
      role="status"
      className="fixed bottom-4 left-4 right-4 z-50 rounded-xl border border-cyan-400/30 bg-[#081326]/95 p-3.5 shadow-2xl shadow-cyan-500/10 backdrop-blur sm:left-auto sm:w-96"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2">
          <CheckCircle2
            className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400"
            aria-hidden="true"
          />
          <div className="space-y-2">
            <p className="text-xs font-semibold text-slate-100">
              {ids.length === 1
                ? 'Reporte registrado correctamente'
                : `${ids.length} reportes registrados correctamente`}
            </p>
            <div className="flex flex-wrap gap-1.5">
              {visibles.map((id) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => onAbrirFicha(id)}
                  className="rounded-md border border-cyan-400/25 bg-[#050B16] px-2 py-1 font-mono text-[11px] text-cyan-300 transition-colors hover:border-cyan-300 hover:text-cyan-200 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-cyan-400"
                  title={`Abrir la ficha ${id}`}
                >
                  {id}
                </button>
              ))}
              {restantes > 0 && (
                <span className="self-center text-[11px] text-slate-400">
                  +{restantes} más
                </span>
              )}
            </div>
            <button
              type="button"
              onClick={onVerEnBandeja}
              className="text-[11px] font-medium text-slate-300 underline decoration-slate-500 underline-offset-4 transition-colors hover:text-cyan-200 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-cyan-400 rounded-sm"
            >
              Ver en la bandeja (quita filtros y búsqueda)
            </button>
          </div>
        </div>
        <button
          type="button"
          onClick={onCerrar}
          aria-label="Cerrar aviso de registro"
          className="rounded-md p-1 text-slate-400 transition-colors hover:text-slate-100 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-cyan-400"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>
    </div>
  );
}
