import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Info, Loader2, Maximize2, Plus, Save, Trash2, X } from 'lucide-react';
import {
  CAMPOS_DESCRIPTIVOS_CONFIG,
  CAMPOS_PRIORIDAD_CONFIG,
} from '../config/triageOptions';
import {
  CibertriajeApiError,
  guardarRevisionHumana,
  type ApiClientConfig,
} from '../services/api';
import type {
  ApiErrorParsed,
  CategoriaCodigo,
  FichaIncidente,
  RevisionHumanaPayload,
} from '../types/cibertriaje';
import {
  capitalizeFirst,
  formatConfianza,
  formatFecha,
  getCategoriasDisponiblesParaRelacion,
  getFichaAlternativasTexto,
  getFichaAvisos,
  getFichaCategoriaCodigo,
  getFichaCategoriaNombre,
  getFichaCategoriasRelacionadasTexto,
  getFichaConfianza,
  getFichaEstadoClasificacion,
  getFichaEstadoRevisionTexto,
  getFichaFecha,
  getFichaIndicadoresTexto,
  getFichaLoteId,
  getFichaMotivoClasificador,
  getFichaOrigenEtiqueta,
  getFichaPhishingTexto,
  getFichaPrioridadInfo,
  getFichaRelacionesHumanas,
  getFichaResumenTexto,
  getFichaSenialesTexto,
  getFichaTextoOriginal,
  nombreCategoria,
  normalizarClave,
} from '../utils/formatters';
import { ClassificationStatus } from './ClassificationBadge';
import { ErrorAlert } from './ErrorAlert';

interface FichaDetailContentProps {
  ficha: FichaIncidente;
  apiConfig: ApiClientConfig;
  demoMode: boolean;
  onUnauthorized: () => void;
  onOpenAuth: () => void;
  onFichaUpdated: (updated: FichaIncidente) => void;
  onExpandDrawer?: () => void;
  onClearSelection?: () => void;
  justProcessed?: boolean;
}

export function FichaDetailContent({
  ficha,
  apiConfig,
  demoMode,
  onUnauthorized,
  onOpenAuth,
  onFichaUpdated,
  onExpandDrawer,
  onClearSelection,
  justProcessed = false,
}: FichaDetailContentProps) {
  const estado = getFichaEstadoClasificacion(ficha);
  const categoriaCodigo = getFichaCategoriaCodigo(ficha);
  const categoriaNombre = getFichaCategoriaNombre(ficha);
  const confianza = getFichaConfianza(ficha);
  const confianzaTexto = formatConfianza(confianza);
  const motivoClasificador = getFichaMotivoClasificador(ficha);
  const prioridadInfo = getFichaPrioridadInfo(ficha);
  const fechaTexto = formatFecha(getFichaFecha(ficha));
  const estadoRevision = getFichaEstadoRevisionTexto(ficha);
  const textoOriginal = getFichaTextoOriginal(ficha);
  const origenEtiqueta = getFichaOrigenEtiqueta(ficha);
  const loteId = getFichaLoteId(ficha);
  const modeloTexto =
    ficha.clasificacion &&
    typeof ficha.clasificacion === 'object' &&
    typeof ficha.clasificacion.modelo === 'string'
      ? ficha.clasificacion.modelo
      : null;
  const relacionesHumanas = getFichaRelacionesHumanas(ficha);
  const categoriasDisponibles = getCategoriasDisponiblesParaRelacion(ficha);

  const [observaciones, setObservaciones] = useState(
    ficha.observaciones_analista ?? ''
  );
  const [nuevaCategoria, setNuevaCategoria] = useState<string>(
    categoriasDisponibles[0] ?? ''
  );
  const [nuevaRelacionNota, setNuevaRelacionNota] = useState('');
  const [isSavingObs, setIsSavingObs] = useState(false);
  const [isAddingRel, setIsAddingRel] = useState(false);
  const [revisionError, setRevisionError] = useState<
    ApiErrorParsed | string | null
  >(null);
  const [revisionSuccess, setRevisionSuccess] = useState<string | null>(null);
  const [confirmarBorradoObs, setConfirmarBorradoObs] = useState(false);
  const exitoTimer = useRef<number | null>(null);

  // El aviso de éxito dura ~3.5 s y no lo borra una actualización de
  // la ficha: solo el cambio de ficha o del componente lo limpia.
  const mostrarExitoRevision = (mensaje: string) => {
    if (exitoTimer.current !== null) {
      window.clearTimeout(exitoTimer.current);
    }
    setRevisionSuccess(mensaje);
    exitoTimer.current = window.setTimeout(() => {
      setRevisionSuccess(null);
      exitoTimer.current = null;
    }, 3500);
  };

  // Reinicio SOLO al cambiar de ficha (por id): una actualización de
  // la misma ficha (guardado/eliminación) no debe borrar el aviso.
  useEffect(() => {
    setObservaciones(ficha.observaciones_analista ?? '');
    const avail = getCategoriasDisponiblesParaRelacion(ficha);
    setNuevaCategoria(avail[0] ?? '');
    setNuevaRelacionNota('');
    setRevisionError(null);
    setRevisionSuccess(null);
    setConfirmarBorradoObs(false);
    if (exitoTimer.current !== null) {
      window.clearTimeout(exitoTimer.current);
      exitoTimer.current = null;
    }
    return () => {
      if (exitoTimer.current !== null) {
        window.clearTimeout(exitoTimer.current);
        exitoTimer.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ficha.id]);

  const rawCamposSource =
    ficha.campos_entrada && typeof ficha.campos_entrada === 'object'
      ? ficha.campos_entrada
      : ficha.datos_reporte && typeof ficha.datos_reporte === 'object'
        ? ficha.datos_reporte
        : null;

  const datosReporteSource = rawCamposSource
    ? { ...ficha, ...rawCamposSource }
    : ficha;

  const camposReporteExistentes: Array<{ label: string; value: string }> = [];
  // Claves que la tarjeta de prioridad ya lista como «Información
  // faltante» — un campo «desconocido» cubierto ahí no se repite en
  // el contexto; uno desconocido NO cubierto sí se muestra (nunca
  // se pierde información visible).
  const clavesFaltantes = new Set<string>(
    (ficha.prioridad &&
    typeof ficha.prioridad === 'object' &&
    Array.isArray(
      (ficha.prioridad as Record<string, unknown>).campos_faltantes
    )
      ? ((ficha.prioridad as Record<string, unknown>)
          .campos_faltantes as unknown[])
      : []
    )
      .filter((k): k is string => typeof k === 'string')
      .map((k) => k.trim())
  );
  for (const cfg of CAMPOS_PRIORIDAD_CONFIG) {
    const raw = datosReporteSource[cfg.key];
    if (typeof raw === 'string' && raw.trim() !== '') {
      const norm = normalizarClave(raw);
      if (norm === 'desconocido' && clavesFaltantes.has(cfg.key)) continue;
      const optLabel =
        cfg.options.find((o) => normalizarClave(o.value) === norm)?.label ??
        capitalizeFirst(raw);
      camposReporteExistentes.push({ label: cfg.label, value: optLabel });
    }
  }
  for (const cfg of CAMPOS_DESCRIPTIVOS_CONFIG) {
    const raw = datosReporteSource[cfg.key];
    if (typeof raw === 'string' && raw.trim() !== '') {
      camposReporteExistentes.push({
        label: cfg.label,
        value: capitalizeFirst(raw),
      });
    }
  }

  const resumenTexto = getFichaResumenTexto(ficha);
  const alternativasList = getFichaAlternativasTexto(ficha);
  const indicadoresList = getFichaIndicadoresTexto(ficha);
  const senialesList = getFichaSenialesTexto(ficha);
  const phishingList = getFichaPhishingTexto(ficha);
  const categoriasRelList = getFichaCategoriasRelacionadasTexto(ficha);
  const avisosList = getFichaAvisos(ficha);

  const hasIndicadoresOSeniales =
    indicadoresList.length > 0 ||
    senialesList.length > 0 ||
    phishingList.length > 0 ||
    camposReporteExistentes.length > 0;

  const handleGuardarObservaciones = async (e: FormEvent) => {
    e.preventDefault();
    if (isSavingObs || isAddingRel) return;

    setRevisionError(null);
    setRevisionSuccess(null);
    setConfirmarBorradoObs(false);

    // Vacío o solo espacios nunca dispara un guardado: evita el
    // borrado implícito de observaciones existentes. La eliminación
    // tiene acción propia con confirmación.
    const texto = observaciones.trim();
    if (!texto) {
      setRevisionError(
        'Escribí una observación para guardarla. Para borrar las existentes, usá «Eliminar observaciones».'
      );
      return;
    }

    if (demoMode) {
      const updatedDemo: FichaIncidente = {
        ...ficha,
        observaciones_analista: texto,
      };
      onFichaUpdated(updatedDemo);
      mostrarExitoRevision(
        'Observaciones actualizadas en la vista de demostración (sin persistencia en servidor).'
      );
      return;
    }

    const payload: RevisionHumanaPayload = {
      observaciones_analista: texto,
    };

    setIsSavingObs(true);
    try {
      const updated = await guardarRevisionHumana(apiConfig, ficha.id, payload);
      onFichaUpdated(updated);
      mostrarExitoRevision('Observaciones guardadas en la ficha.');
    } catch (err) {
      if (err instanceof CibertriajeApiError) {
        setRevisionError(err.parsed);
        if (err.parsed.code === 'UNAUTHORIZED') onUnauthorized();
      } else {
        setRevisionError('No se pudieron guardar las observaciones.');
      }
    } finally {
      setIsSavingObs(false);
    }
  };

  // Eliminación explícita y confirmada: usa el mecanismo existente
  // del contrato (campo vacío → NULL en el servidor).
  const handleEliminarObservaciones = async () => {
    if (isSavingObs || isAddingRel) return;
    setRevisionError(null);
    setRevisionSuccess(null);
    setConfirmarBorradoObs(false);

    if (demoMode) {
      const updatedDemo: FichaIncidente = {
        ...ficha,
        observaciones_analista: null,
      };
      onFichaUpdated(updatedDemo);
      setObservaciones('');
      mostrarExitoRevision(
        'Observaciones eliminadas en la vista de demostración (sin persistencia en servidor).'
      );
      return;
    }

    setIsSavingObs(true);
    try {
      const payload: RevisionHumanaPayload = { observaciones_analista: '' };
      const updated = await guardarRevisionHumana(apiConfig, ficha.id, payload);
      onFichaUpdated(updated);
      setObservaciones('');
      mostrarExitoRevision('Observaciones eliminadas de la ficha.');
    } catch (err) {
      if (err instanceof CibertriajeApiError) {
        setRevisionError(err.parsed);
        if (err.parsed.code === 'UNAUTHORIZED') onUnauthorized();
      } else {
        setRevisionError('No se pudieron eliminar las observaciones.');
      }
    } finally {
      setIsSavingObs(false);
    }
  };

  const handleAgregarRelacion = async (e: FormEvent) => {
    e.preventDefault();
    if (isAddingRel || isSavingObs) return;
    if (!nuevaCategoria) return;

    setRevisionError(null);
    setRevisionSuccess(null);

    const cat = nuevaCategoria as CategoriaCodigo;
    const relTexto = nuevaRelacionNota.trim();

    // RG-1: tras un alta exitosa, la categoría usada deja de estar
    // disponible — el selector debe pasar a la primera que quede
    // (o quedar vacío si no hay más). Solo se ejecuta tras éxito.
    const sincronizarSeleccion = (actualizada: FichaIncidente) => {
      const disp = getCategoriasDisponiblesParaRelacion(actualizada);
      if (!disp.includes(cat)) {
        setNuevaCategoria(disp[0] ?? '');
      }
    };

    if (demoMode) {
      const updatedDemo: FichaIncidente = {
        ...ficha,
        relaciones_humanas: [
          ...relacionesHumanas,
          {
            categoria: cat,
            ...(relTexto ? { relacion: relTexto } : {}),
          },
        ],
      };
      onFichaUpdated(updatedDemo);
      sincronizarSeleccion(updatedDemo);
      setNuevaRelacionNota('');
      mostrarExitoRevision(`Relación ${cat} agregada en la vista de demostración.`);
      return;
    }

    const payload: RevisionHumanaPayload = {
      agregar_relacion_humana: {
        categoria: cat,
        ...(relTexto ? { relacion: relTexto } : {}),
      },
    };

    setIsAddingRel(true);
    try {
      const updated = await guardarRevisionHumana(apiConfig, ficha.id, payload);
      onFichaUpdated(updated);
      sincronizarSeleccion(updated);
      setNuevaRelacionNota('');
      mostrarExitoRevision(`Relación humana con ${cat} registrada.`);
    } catch (err) {
      if (err instanceof CibertriajeApiError) {
        setRevisionError(err.parsed);
        if (err.parsed.code === 'UNAUTHORIZED') onUnauthorized();
      } else {
        setRevisionError('No se pudo registrar la relación humana.');
      }
    } finally {
      setIsAddingRel(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* 1 y 4. Identificador, estado de clasificación, fecha de ingreso y revisión */}
      <div className="space-y-2 border-b border-blue-500/15 pb-3.5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="space-y-0.5">
            {justProcessed && (
              <p className="text-[11px] font-medium text-cyan-300">
                Reporte procesado recientemente
              </p>
            )}
            <h3 className="font-display text-base font-semibold text-white sm:text-lg">
              Ficha{' '}
              <span className="font-mono tabular-nums">{String(ficha.id)}</span>
            </h3>
          </div>

          <div className="flex items-center gap-1.5">
            <ClassificationStatus estado={estado} />
            {onExpandDrawer && (
              <button
                type="button"
                onClick={onExpandDrawer}
                title="Ampliar ficha"
                aria-label="Ampliar ficha"
                className="rounded-md border border-blue-400/20 bg-[#050B16] p-1.5 text-slate-400 transition-colors hover:border-blue-400/40 hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
              >
                <Maximize2 className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            )}
            {onClearSelection && (
              <button
                type="button"
                onClick={onClearSelection}
                title="Cerrar ficha seleccionada"
                aria-label="Cerrar ficha seleccionada"
                className="rounded-md p-1 text-slate-400 transition-colors hover:bg-blue-950/50 hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
          <span className="tabular-nums">Ingreso: {fechaTexto}</span>
          <span aria-hidden="true">·</span>
          <span>Procedencia: {origenEtiqueta}</span>
          <span aria-hidden="true">·</span>
          <span className="font-medium text-amber-300">{estadoRevision}</span>
        </div>
      </div>

      {/* 2, 3 y 7. Categoría asignada (si existe), Confianza, Motivo y Prioridad inicial */}
      <section className="space-y-2.5" aria-label="Resultado del triaje">
        {estado === 'clasificado' && categoriaCodigo && (
          <div className="grid gap-3 rounded-lg border border-blue-400/20 bg-[#050B16]/90 p-3.5 sm:grid-cols-2">
            <div className="space-y-0.5">
              <p className="text-[11px] text-slate-400">Categoría asignada</p>
              <p className="font-display text-sm font-semibold text-white">
                <span className="font-mono text-cyan-300">{categoriaCodigo}</span>
                {categoriaNombre ? ` — ${categoriaNombre}` : ''}
              </p>
            </div>
            <div className="space-y-0.5">
              <p className="text-[11px] text-slate-400">Confianza</p>
              <p className="font-mono text-sm font-medium text-slate-100 tabular-nums">
                {confianzaTexto ?? 'No disponible'}
              </p>
            </div>
          </div>
        )}

        {estado === 'derivada_baja_confianza' && (
          <div className="space-y-1.5 rounded-lg border border-amber-500/35 bg-amber-950/20 p-3.5 text-xs text-amber-100/95">
            <p className="font-medium">
              El reporte no alcanzó la confianza suficiente para asignar automáticamente una categoría.
            </p>
            <p className="text-amber-200/85">
              Requiere revisión humana para determinar su encuadre.
              {confianzaTexto ? (
                <>
                  {' '}
                  Confianza obtenida:{' '}
                  <span className="font-mono font-semibold tabular-nums">
                    {confianzaTexto}
                  </span>
                  .
                </>
              ) : null}
            </p>
          </div>
        )}

        {estado === 'pendiente_clasificador' && (
          <div className="space-y-1 rounded-lg border border-blue-400/20 bg-[#050B16]/90 p-3.5 text-xs text-slate-200">
            <p className="font-medium text-slate-100">
              No se pudo completar la clasificación automática en este momento.
            </p>
            <p className="text-slate-300">
              El reporte quedó registrado y requiere revisión humana.
            </p>
          </div>
        )}

        {/* Prioridad: estimación orientativa, su alcance y la
            información faltante — desde prioridad.{min,max,determinada,
            campos_faltantes}; no el texto presentacion empaquetado. */}
        <div className="space-y-1.5 rounded-lg border border-blue-400/20 bg-[#050B16]/90 px-3.5 py-3">
          <p className="text-[11px] text-slate-400">
            Prioridad inicial orientativa
          </p>
          {prioridadInfo.min || prioridadInfo.max ? (
            <>
              <p className="text-sm font-medium text-slate-100 leading-snug">
                {prioridadInfo.determinada ||
                prioridadInfo.min === prioridadInfo.max ||
                !prioridadInfo.max
                  ? prioridadInfo.min
                  : `Entre ${prioridadInfo.min} y ${prioridadInfo.max}`}
              </p>
              {!prioridadInfo.determinada &&
                prioridadInfo.max &&
                prioridadInfo.min !== prioridadInfo.max && (
                  <p className="text-xs leading-relaxed text-slate-400">
                    El nivel superior ({prioridadInfo.max}) es el peor
                    escenario compatible con lo informado; no es una
                    prioridad confirmada. Se precisará al completar la
                    información faltante.
                  </p>
                )}
              {prioridadInfo.camposFaltantes.length > 0 && (
                <p className="text-xs leading-relaxed text-slate-400">
                  <span className="font-medium text-slate-300">
                    Información faltante para precisar la prioridad:
                  </span>{' '}
                  {prioridadInfo.camposFaltantes.join(', ')}.
                </p>
              )}
            </>
          ) : (
            <p className="text-sm font-medium text-slate-100 leading-snug">
              Prioridad no informada
            </p>
          )}
        </div>

        {/* 7. Motivo de clasificación o derivación */}
        {motivoClasificador && (
          <div className="space-y-1 rounded-lg border border-blue-400/15 bg-[#050B16]/75 px-3.5 py-2.5 text-xs">
            <p className="font-medium text-slate-300">
              Motivo de la clasificación automática
            </p>
            <p className="leading-relaxed text-slate-200">{motivoClasificador}</p>
          </div>
        )}

        {/* 8. Alternativas de clasificación (cuando existan) */}
        {alternativasList.length > 0 && (
          <div className="space-y-1.5 rounded-lg border border-blue-400/15 bg-[#050B16]/75 px-3.5 py-2.5 text-xs">
            <p className="font-medium text-slate-300">
              Categorías evaluadas por el modelo (probabilidad estimada)
            </p>
            <ul className="list-disc space-y-0.5 pl-4 text-slate-200">
              {alternativasList.map((alt, idx) => (
                <li key={idx}>{alt}</li>
              ))}
            </ul>
          </div>
        )}

        {/* 11. Avisos disponibles */}
        {avisosList.length > 0 && (
          <div className="space-y-1 rounded-lg border border-amber-400/25 bg-amber-950/15 px-3.5 py-2.5 text-xs text-amber-100/90">
            <p className="font-medium text-amber-200">Avisos disponibles</p>
            <ul className="list-disc space-y-0.5 pl-4">
              {avisosList.map((aviso, i) => (
                <li key={i}>{aviso}</li>
              ))}
            </ul>
          </div>
        )}
      </section>

      {/* 5. Resumen del reporte */}
      {resumenTexto && (
        <section className="space-y-1.5" aria-label="Resumen del reporte">
          <h4 className="text-xs font-semibold text-slate-300">
            Resumen del reporte
          </h4>
          <p className="rounded-lg border border-blue-400/15 bg-[#050B16]/85 p-3 text-xs leading-relaxed text-slate-200">
            {resumenTexto}
          </p>
        </section>
      )}

      {/* 6. Texto original */}
      <section className="space-y-1.5" aria-label="Texto original">
        <h4 className="text-xs font-semibold text-slate-300">Texto original</h4>
        <div className="max-h-48 overflow-y-auto whitespace-pre-wrap rounded-lg border border-blue-400/15 bg-[#050B16]/90 p-3 text-xs leading-relaxed text-slate-100">
          {textoOriginal}
        </div>
      </section>

      {/* 9. Procedencia y trazabilidad del reporte */}
      <section
        aria-label="Procedencia y trazabilidad"
        className="space-y-1.5 border-t border-blue-500/15 pt-3.5 text-xs"
      >
        <h4 className="font-semibold text-slate-300">
          Procedencia y trazabilidad
        </h4>
        <dl className="grid gap-x-3 gap-y-1.5 rounded-lg border border-blue-400/15 bg-[#050B16]/85 p-3 sm:grid-cols-2">
          <div className="space-y-0.5">
            <dt className="text-[11px] text-slate-400">Procedencia</dt>
            <dd className="font-medium text-slate-200">{origenEtiqueta}</dd>
          </div>
          {loteId && (
            <div className="space-y-0.5">
              <dt className="text-[11px] text-slate-400">Lote de origen</dt>
              <dd className="font-mono font-medium text-slate-200">
                {loteId}
              </dd>
            </div>
          )}
          {modeloTexto && (
            <div className="space-y-0.5">
              <dt className="text-[11px] text-slate-400">
                Modelo de clasificación
              </dt>
              <dd className="font-mono font-medium text-slate-200">
                {modeloTexto}
              </dd>
            </div>
          )}
          <div className="space-y-0.5">
            <dt className="text-[11px] text-slate-400">Identificador</dt>
            <dd className="font-mono font-medium text-slate-200">
              {String(ficha.id)}
            </dd>
          </div>
        </dl>
      </section>

      {/* 10. Indicadores y señales disponibles */}
      {hasIndicadoresOSeniales && (
        <section
          aria-label="Indicadores y señales disponibles"
          className="space-y-2.5 border-t border-blue-500/15 pt-3.5"
        >
          <h4 className="text-xs font-semibold text-slate-200">
            Indicadores y señales disponibles
          </h4>
          <div className="space-y-2.5 rounded-lg border border-blue-400/15 bg-[#050B16]/85 p-3 text-xs">
            {indicadoresList.length > 0 && (
              <div className="space-y-1">
                <p className="font-medium text-slate-300">Indicadores</p>
                <ul className="list-disc space-y-0.5 pl-4 text-slate-200">
                  {indicadoresList.map((ind, idx) => (
                    <li key={idx}>{ind}</li>
                  ))}
                </ul>
              </div>
            )}

            {senialesList.length > 0 && (
              <div className="space-y-1">
                <p className="font-medium text-slate-300">Señales detectadas</p>
                <ul className="list-disc space-y-0.5 pl-4 text-slate-200">
                  {senialesList.map((sen, idx) => (
                    <li key={idx}>{sen}</li>
                  ))}
                </ul>
              </div>
            )}

            {phishingList.length > 0 && (
              <div className="space-y-1">
                <p className="font-medium text-slate-300">
                  Señales de phishing (referencia orientativa)
                </p>
                <ul className="list-disc space-y-0.5 pl-4 text-slate-200">
                  {phishingList.map((ph, idx) => (
                    <li key={idx}>{ph}</li>
                  ))}
                </ul>
              </div>
            )}

            {camposReporteExistentes.length > 0 && (
              <div className="space-y-1.5">
                <p className="font-medium text-slate-300">
                  Contexto adicional informado
                </p>
                <dl className="grid gap-x-3 gap-y-2 sm:grid-cols-2">
                  {camposReporteExistentes.map((item) => (
                    <div key={item.label} className="space-y-0.5">
                      <dt className="text-[11px] text-slate-400">{item.label}</dt>
                      <dd className="text-xs font-medium text-slate-200">
                        {item.value}
                      </dd>
                    </div>
                  ))}
                </dl>
              </div>
            )}
          </div>
        </section>
      )}

      {/* 10. Relaciones entre categorías */}
      {categoriasRelList.length > 0 && (
        <section
          aria-label="Relaciones entre categorías"
          className="space-y-1.5 border-t border-blue-500/15 pt-3.5 text-xs"
        >
          <h4 className="font-semibold text-slate-200">
            Categorías relacionadas (vínculos no asignados)
          </h4>
          <ul className="list-disc space-y-0.5 rounded-lg border border-blue-400/15 bg-[#050B16]/85 py-2.5 pr-3 pl-7 text-slate-200">
            {categoriasRelList.map((cr, idx) => (
              <li key={idx}>{cr}</li>
            ))}
          </ul>
        </section>
      )}

      {/* 11 y 12. Revisión humana (observaciones del analista + relaciones humanas R1–R6) */}
      <section
        aria-label="Revisión humana"
        className="space-y-3.5 border-t border-blue-500/15 pt-3.5"
      >
        <div className="space-y-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="font-display text-sm font-semibold text-white">
              Revisión humana
            </h4>
            <span className="text-xs font-medium text-amber-300">
              {estadoRevision}
            </span>
          </div>
          <div className="flex items-start gap-2 text-xs text-slate-400">
            <Info
              className="mt-0.5 h-3.5 w-3.5 shrink-0 text-blue-400"
              aria-hidden="true"
            />
            <p>
              La clasificación y la prioridad son orientativas y requieren validación humana. Podés registrar observaciones y vincular categorías R1–R6.
            </p>
          </div>
        </div>

        <ErrorAlert
          error={revisionError}
          onOpenAuth={onOpenAuth}
          onDismiss={() => setRevisionError(null)}
        />

        {revisionSuccess && (
          <div
            role="status"
            className="rounded-lg border border-emerald-500/35 bg-emerald-950/30 px-3 py-2 text-xs text-emerald-200"
          >
            {revisionSuccess}
          </div>
        )}

        <form onSubmit={handleGuardarObservaciones} className="space-y-2">
          <label
            htmlFor={`obs-${String(ficha.id)}`}
            className="block text-xs font-medium text-slate-200"
          >
            Observaciones del analista
          </label>
          <textarea
            id={`obs-${String(ficha.id)}`}
            rows={3}
            value={observaciones}
            onChange={(e) => setObservaciones(e.target.value)}
            placeholder="Registrá notas de evaluación o seguimiento..."
            disabled={isSavingObs || isAddingRel}
            className="w-full rounded-lg border border-blue-400/20 bg-[#050B16]/90 p-2.5 text-xs leading-relaxed text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-[11px] text-amber-300/90">
              Al guardar, este texto reemplaza las observaciones anteriores.
            </p>
            <div className="flex items-center gap-2">
              {ficha.observaciones_analista ? (
                <button
                  type="button"
                  onClick={() => {
                    setRevisionError(null);
                    setRevisionSuccess(null);
                    setConfirmarBorradoObs(true);
                  }}
                  disabled={isSavingObs || isAddingRel}
                  className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-lg border border-red-500/30 bg-red-950/20 px-3 py-1.5 text-xs font-medium text-red-300 transition-colors hover:bg-red-950/40 hover:text-red-200 disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Eliminar observaciones</span>
                </button>
              ) : null}
              <button
                type="submit"
                disabled={isSavingObs || isAddingRel}
                className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400"
              >
                {isSavingObs ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                    <span>Guardando...</span>
                  </>
                ) : (
                  <>
                    <Save className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Guardar observaciones</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </form>

        {confirmarBorradoObs && (
          <div
            role="alert"
            className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-red-500/35 bg-red-950/25 px-3 py-2"
          >
            <p className="text-xs text-red-200">
              Esto eliminará las observaciones guardadas de la ficha.
            </p>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setConfirmarBorradoObs(false)}
                disabled={isSavingObs}
                className="rounded-md border border-slate-500/40 px-2.5 py-1 text-[11px] font-medium text-slate-300 transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-slate-400"
              >
                Cancelar
              </button>
              <button
                type="button"
                onClick={() => void handleEliminarObservaciones()}
                disabled={isSavingObs}
                className="rounded-md bg-red-700 px-2.5 py-1 text-[11px] font-medium text-white transition-colors hover:bg-red-600 disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400"
              >
                {isSavingObs ? 'Eliminando...' : 'Confirmar eliminación'}
              </button>
            </div>
          </div>
        )}

        <div className="space-y-2.5 border-t border-blue-500/15 pt-3">
          <div className="space-y-1.5">
            <p className="text-xs font-medium text-slate-200">
              Relaciones humanas entre categorías (R1–R6)
            </p>
            {relacionesHumanas.length > 0 ? (
              <ul className="divide-y divide-blue-500/15 rounded-lg border border-blue-400/15 bg-[#050B16]/90">
                {relacionesHumanas.map((rel, idx) => (
                  <li
                    key={`${rel.categoria}-${idx}`}
                    className="flex flex-wrap items-baseline justify-between gap-2 px-3 py-2 text-xs"
                  >
                    <span className="font-mono font-semibold text-cyan-300">
                      {rel.categoria}
                    </span>
                    <span className="text-slate-400">
                      {nombreCategoria(rel.categoria) ?? ''}
                    </span>
                    <span className="flex-1 text-slate-300">
                      {rel.relacion || 'Relación registrada'}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-slate-400">
                Sin relaciones humanas registradas en esta ficha.
              </p>
            )}
          </div>

          {categoriasDisponibles.length > 0 ? (
            <form
              onSubmit={handleAgregarRelacion}
              className="grid gap-2 sm:grid-cols-[96px_1fr_auto] sm:items-end"
            >
              <div className="space-y-1">
                <label
                  htmlFor={`rel-cat-${String(ficha.id)}`}
                  className="block text-[11px] font-medium text-slate-300"
                >
                  Categoría
                </label>
                <select
                  id={`rel-cat-${String(ficha.id)}`}
                  value={nuevaCategoria}
                  onChange={(e) => setNuevaCategoria(e.target.value)}
                  disabled={isAddingRel || isSavingObs}
                  className="w-full rounded-lg border border-blue-400/20 bg-[#050B16]/90 px-2 py-1.5 font-mono text-xs text-slate-100 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                >
                  {categoriasDisponibles.map((cat) => (
                    <option key={cat} value={cat}>
                      {cat} — {nombreCategoria(cat) ?? cat}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1">
                <label
                  htmlFor={`rel-nota-${String(ficha.id)}`}
                  className="block text-[11px] font-medium text-slate-300"
                >
                  Vínculo (opcional)
                </label>
                <input
                  id={`rel-nota-${String(ficha.id)}`}
                  type="text"
                  value={nuevaRelacionNota}
                  onChange={(e) => setNuevaRelacionNota(e.target.value)}
                  placeholder="Motivo o vínculo observado"
                  disabled={isAddingRel || isSavingObs}
                  className="w-full rounded-lg border border-blue-400/20 bg-[#050B16]/90 px-2.5 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                />
              </div>

              <button
                type="submit"
                disabled={isAddingRel || isSavingObs || !nuevaCategoria}
                className="inline-flex items-center justify-center gap-1.5 whitespace-nowrap shrink-0 rounded-lg border border-blue-400/25 bg-[#0A1730] px-3 py-1.5 text-xs font-medium text-slate-100 transition-colors hover:bg-[#112344] disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400"
              >
                {isAddingRel ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                ) : (
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                <span>Agregar</span>
              </button>
            </form>
          ) : (
            <p className="text-xs text-slate-400">
              Todas las categorías R1–R6 ya están vinculadas en esta ficha.
            </p>
          )}
        </div>
      </section>
    </div>
  );
}
