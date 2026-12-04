import { AlertTriangle, CheckCircle2, Clock } from 'lucide-react';
import { normalizeEstadoClasificacion } from '../utils/formatters';

interface ClassificationStatusProps {
  estado: unknown;
  compact?: boolean;
}

export function ClassificationStatus({
  estado,
  compact = false,
}: ClassificationStatusProps) {
  const normalized = normalizeEstadoClasificacion(estado);

  if (normalized === 'clasificado') {
    return (
      <span
        className={`inline-flex items-center gap-1.5 font-medium text-emerald-400 ${
          compact ? 'text-xs' : 'text-sm'
        }`}
      >
        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Clasificado automáticamente</span>
      </span>
    );
  }

  if (normalized === 'derivada_baja_confianza') {
    return (
      <span
        className={`inline-flex items-center gap-1.5 font-medium text-amber-300 ${
          compact ? 'text-xs' : 'text-sm'
        }`}
      >
        <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Sin categoría asignada (baja confianza)</span>
      </span>
    );
  }

  if (normalized === 'pendiente_clasificador') {
    return (
      <span
        className={`inline-flex items-center gap-1.5 font-medium text-slate-300 ${
          compact ? 'text-xs' : 'text-sm'
        }`}
      >
        <Clock className="h-3.5 w-3.5 shrink-0 text-slate-400" aria-hidden="true" />
        <span>Sin clasificación automática</span>
      </span>
    );
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 font-medium text-slate-300 ${
        compact ? 'text-xs' : 'text-sm'
      }`}
    >
      <span>{String(normalized)}</span>
    </span>
  );
}
