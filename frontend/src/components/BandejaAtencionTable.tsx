import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  ChevronRight,
  Filter,
  RefreshCw,
  Search,
  X,
} from 'lucide-react';
import type { ApiErrorParsed, FichaIncidente } from '../types/cibertriaje';
import {
  formatFecha,
  getFichaCategoriaCodigo,
  getFichaCategoriaNombre,
  getFichaEstadoClasificacion,
  getFichaEstadoRevisionTexto,
  getFichaFecha,
  getFichaOrigenEtiqueta,
  getFichaOrigenLote,
  getFichaPrioridadResumen,
  getFichaTextoOriginal,
  nombreCategoria,
} from '../utils/formatters';
import { ClassificationStatus } from './ClassificationBadge';
import { ErrorAlert } from './ErrorAlert';

interface BandejaAtencionTableProps {
  title?: string;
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
  onEnableDemoMode?: () => void;
}

export function BandejaAtencionTable({
  title = 'Bandeja de Atención',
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
}: BandejaAtencionTableProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [showFilters, setShowFilters] = useState(false);

  const idsNuevas = useMemo(
    () => new Set((fichasNuevas ?? []).map(String)),
    [fichasNuevas]
  );

  // Desplaza la vista hasta la primera ficha recién creada, sin
  // alterar el orden de prioridad entregado por el backend.
  useEffect(() => {
    const primera = fichasNuevas?.[0];
    if (!primera) return;
    const timer = window.setTimeout(() => {
      // La vista tabla y la de tarjetas coexisten en el DOM; hay que
      // desplazar el elemento visible según el breakpoint activo.
      const candidatos = document.querySelectorAll<HTMLElement>(
        `[data-ficha-id="${CSS.escape(String(primera))}"]`
      );
      for (const el of candidatos) {
        if (el.getClientRects().length > 0) {
          el.scrollIntoView({ behavior: 'smooth', block: 'center' });
          break;
        }
      }
    }, 350);
    return () => window.clearTimeout(timer);
  }, [fichasNuevas]);
  const [filterCategoria, setFilterCategoria] = useState('');
  const [filterEstado, setFilterEstado] = useState('');
  const [filterPrioridad, setFilterPrioridad] = useState('');
  const [filterOrigen, setFilterOrigen] = useState('');

  // U2: la acción "Ver en la bandeja" del aviso de registro limpia
  // búsqueda y filtros para que la ficha nueva quede visible.
  const filtrosKeyPrev = useRef<number | undefined>(resetFiltrosKey);
  useEffect(() => {
    if (resetFiltrosKey === filtrosKeyPrev.current) return;
    filtrosKeyPrev.current = resetFiltrosKey;
    setSearchQuery('');
    setFilterCategoria('');
    setFilterEstado('');
    setFilterPrioridad('');
    setFilterOrigen('');
  }, [resetFiltrosKey]);

  const categoriasPresentes = useMemo(() => {
    const set = new Set<string>();
    for (const f of fichas) {
      const cat = getFichaCategoriaCodigo(f);
      if (cat) set.add(cat);
    }
    return Array.from(set).sort();
  }, [fichas]);

  const prioridadesPresentes = useMemo(() => {
    const set = new Set<string>();
    for (const f of fichas) {
      const p = getFichaPrioridadResumen(f);
      if (p) set.add(p);
    }
    return Array.from(set);
  }, [fichas]);

  const origenesPresentes = useMemo(() => {
    const set = new Set<string>();
    for (const f of fichas) {
      const orig = getFichaOrigenEtiqueta(f);
      if (orig) set.add(orig);
    }
    return Array.from(set);
  }, [fichas]);

  // Respeta exactamente el orden entregado por GET /bandeja
  const fichasFiltradas = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return fichas.filter((f) => {
      if (q) {
        const idStr = String(f.id).toLowerCase();
        const txt = getFichaTextoOriginal(f).toLowerCase();
        const cat = (getFichaCategoriaCodigo(f) ?? '').toLowerCase();
        const catNom = (getFichaCategoriaNombre(f) ?? '').toLowerCase();
        if (
          !idStr.includes(q) &&
          !txt.includes(q) &&
          !cat.includes(q) &&
          !catNom.includes(q)
        ) {
          return false;
        }
      }

      if (filterCategoria) {
        const cat = getFichaCategoriaCodigo(f);
        if (filterCategoria === '__sin_categoria__') {
          if (cat !== null) return false;
        } else if (cat !== filterCategoria) {
          return false;
        }
      }

      if (filterEstado) {
        const est = getFichaEstadoClasificacion(f);
        if (est !== filterEstado) return false;
      }

      if (filterPrioridad) {
        const prio = getFichaPrioridadResumen(f);
        if (prio !== filterPrioridad) return false;
      }

      if (filterOrigen) {
        const orig = getFichaOrigenEtiqueta(f);
        if (orig !== filterOrigen) return false;
      }

      return true;
    });
  }, [
    fichas,
    searchQuery,
    filterCategoria,
    filterEstado,
    filterPrioridad,
    filterOrigen,
  ]);

  const activeFilterCount = [
    filterCategoria,
    filterEstado,
    filterPrioridad,
    filterOrigen,
  ].filter(Boolean).length;

  const hasAnyFilter = Boolean(searchQuery || activeFilterCount > 0);

  const clearFilters = () => {
    setSearchQuery('');
    setFilterCategoria('');
    setFilterEstado('');
    setFilterPrioridad('');
    setFilterOrigen('');
  };

  return (
    <section
      aria-label={title}
      className="cyber-card flex flex-col rounded-xl overflow-hidden"
    >
      {/* Barra superior de Bandeja de Atención */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-blue-500/15 px-4 py-3.5 sm:px-5">
        <div className="flex items-center gap-2.5">
          <Activity className="h-4 w-4 text-blue-400 shrink-0" aria-hidden="true" />
          <h2 className="font-display text-sm font-semibold text-slate-100 sm:text-base">
            {title}
          </h2>
        </div>

        <div className="flex flex-1 flex-wrap items-center justify-end gap-2 min-w-[220px]">
          <div className="relative flex-1 max-w-xs">
            <Search
              className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Buscar por ID, categoría o texto..."
              aria-label="Buscar por ID, categoría o texto"
              className="w-full rounded-lg border border-blue-400/20 bg-[#050B16]/90 py-1.5 pr-3 pl-8 text-xs text-slate-100 placeholder:text-slate-500 focus:border-blue-400 focus:outline-none focus:ring-1 focus:ring-blue-400"
            />
          </div>

          <button
            type="button"
            onClick={() => setShowFilters((prev) => !prev)}
            aria-expanded={showFilters}
            className={`inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400 ${
              showFilters || activeFilterCount > 0
                ? 'border-blue-400/45 bg-blue-500/15 text-blue-200'
                : 'border-blue-400/20 bg-[#050B16]/90 text-slate-200 hover:border-blue-400/40'
            }`}
          >
            <Filter className="h-3.5 w-3.5" aria-hidden="true" />
            <span>
              Filtros{activeFilterCount > 0 ? ` (${activeFilterCount})` : ''}
            </span>
          </button>

          <button
            type="button"
            onClick={onRefresh}
            disabled={isLoading || demoMode}
            title="Actualizar bandeja"
            aria-label="Actualizar bandeja"
            className="inline-flex items-center justify-center rounded-lg border border-blue-400/20 bg-[#050B16]/90 p-1.5 text-slate-300 transition-colors hover:border-blue-400/40 hover:text-white disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${isLoading ? 'animate-spin' : ''}`}
              aria-hidden="true"
            />
          </button>
        </div>
      </div>

      {/* Filtros locales desplegables */}
      {showFilters && (
        <div className="border-b border-blue-500/15 bg-[#050B16]/80 px-4 py-3 sm:px-5 space-y-2.5">
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            <select
              value={filterEstado}
              onChange={(e) => setFilterEstado(e.target.value)}
              aria-label="Filtrar por estado de clasificación"
              className="w-full rounded-md border border-blue-400/20 bg-[#081122] px-2.5 py-1.5 text-xs text-slate-200 focus:border-blue-400 focus:outline-none"
            >
              <option value="">Todos los estados</option>
              <option value="clasificado">Clasificado automáticamente</option>
              <option value="derivada_baja_confianza">Sin categoría (baja confianza)</option>
              <option value="pendiente_clasificador">Sin clasificación automática</option>
            </select>

            <select
              value={filterCategoria}
              onChange={(e) => setFilterCategoria(e.target.value)}
              aria-label="Filtrar por categoría"
              className="w-full rounded-md border border-blue-400/20 bg-[#081122] px-2.5 py-1.5 text-xs text-slate-200 focus:border-blue-400 focus:outline-none"
            >
              <option value="">Todas las categorías</option>
              {categoriasPresentes.map((cat) => (
                <option key={cat} value={cat}>
                  {cat} — {nombreCategoria(cat) ?? cat}
                </option>
              ))}
              <option value="__sin_categoria__">Sin categoría</option>
            </select>

            <select
              value={filterPrioridad}
              onChange={(e) => setFilterPrioridad(e.target.value)}
              aria-label="Filtrar por prioridad"
              className="w-full rounded-md border border-blue-400/20 bg-[#081122] px-2.5 py-1.5 text-xs text-slate-200 focus:border-blue-400 focus:outline-none"
            >
              <option value="">Todas las prioridades</option>
              {prioridadesPresentes.map((prio) => (
                <option key={prio} value={prio}>
                  {prio}
                </option>
              ))}
            </select>

            {origenesPresentes.length > 0 && (
              <select
                value={filterOrigen}
                onChange={(e) => setFilterOrigen(e.target.value)}
                aria-label="Filtrar por lote u origen"
                className="w-full rounded-md border border-blue-400/20 bg-[#081122] px-2.5 py-1.5 text-xs text-slate-200 focus:border-blue-400 focus:outline-none"
              >
                <option value="">Todos los lotes / orígenes</option>
                {origenesPresentes.map((orig) => (
                  <option key={orig} value={orig}>
                    {orig}
                  </option>
                ))}
              </select>
            )}
          </div>

          {hasAnyFilter && (
            <div className="flex justify-end">
              <button
                type="button"
                onClick={clearFilters}
                className="inline-flex items-center gap-1 text-xs font-medium text-blue-300 hover:text-white"
              >
                <X className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Limpiar filtros</span>
              </button>
            </div>
          )}
        </div>
      )}

      {error && (
        <div className="p-4">
          <ErrorAlert error={error} onOpenAuth={onOpenAuth} />
        </div>
      )}

      {/* Estado de carga */}
      {isLoading && fichas.length === 0 && (
        <div aria-busy="true" className="divide-y divide-blue-500/10">
          {[1, 2, 3, 4].map((row) => (
            <div key={row} className="space-y-2 px-5 py-3.5 animate-pulse">
              <div className="h-3.5 w-48 rounded bg-blue-950/60" />
              <div className="h-3 w-full max-w-md rounded bg-blue-950/35" />
            </div>
          ))}
        </div>
      )}

      {/* Estado vacío / sin configuración */}
      {!isLoading && !error && fichas.length === 0 && (
        <div className="px-6 py-12 text-center space-y-3">
          {!demoMode && !isApiConfigured ? (
            <>
              <p className="font-display text-sm font-medium text-slate-200">
                Conexión con la API FastAPI pendiente de configuración
              </p>
              <p className="mx-auto max-w-md text-xs leading-relaxed text-slate-400">
                Configurá la URL base de la API (<code className="font-mono text-slate-300">VITE_API_BASE_URL</code> o desde Configuración) y tu <code className="font-mono text-slate-300">X-Demo-Token</code> para cargar las fichas persistidas desde <code className="font-mono text-slate-300">/bandeja</code>.
              </p>
              <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
                <button
                  type="button"
                  onClick={onOpenAuth}
                  className="rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-medium text-white transition-colors hover:bg-blue-500"
                >
                  Configurar conexión y token
                </button>
                {onEnableDemoMode && (
                  <button
                    type="button"
                    onClick={onEnableDemoMode}
                    className="rounded-lg border border-blue-400/25 bg-[#050B16] px-3.5 py-2 text-xs font-medium text-slate-300 transition-colors hover:bg-[#0D1A30] hover:text-white"
                  >
                    Ver ejemplos de demostración
                  </button>
                )}
              </div>
            </>
          ) : (
            <>
              <p className="font-display text-sm font-medium text-slate-200">
                No hay reportes registrados en la bandeja
              </p>
              <p className="mx-auto max-w-md text-xs text-slate-400">
                Ingresá un reporte en el panel superior para procesarlo y consultarlo en esta bandeja.
              </p>
            </>
          )}
        </div>
      )}

      {/* Sin resultados al filtrar */}
      {!isLoading && fichas.length > 0 && fichasFiltradas.length === 0 && (
        <div className="px-6 py-10 text-center space-y-2">
          <p className="text-sm text-slate-300">
            Ningún reporte coincide con la búsqueda o los filtros aplicados.
          </p>
          <button
            type="button"
            onClick={clearFilters}
            className="text-xs font-medium text-blue-400 underline-offset-4 hover:underline"
          >
            Restablecer filtros
          </button>
        </div>
      )}

      {/* Tabla estructurada en escritorio (md+) + filas compactas en móvil */}
      {fichasFiltradas.length > 0 && (
        <>
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full border-collapse text-left">
              <thead>
                <tr className="border-b border-blue-500/15 text-[11px] font-medium text-slate-400">
                  <th className="py-2.5 pr-3 pl-5">ID</th>
                  <th className="px-3 py-2.5">Categoría</th>
                  <th className="px-3 py-2.5">Prioridad</th>
                  <th className="px-3 py-2.5">Estado / Revisión</th>
                  <th className="px-3 py-2.5">Fecha</th>
                  <th className="py-2.5 pr-4 pl-2 text-right">
                    <span className="sr-only">Abrir</span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-blue-500/10 text-xs">
                {fichasFiltradas.map((ficha) => {
                  const isSelected =
                    selectedFichaId !== null &&
                    String(selectedFichaId) === String(ficha.id);
                  const estado = getFichaEstadoClasificacion(ficha);
                  const catCodigo = getFichaCategoriaCodigo(ficha);
                  const catNombre = getFichaCategoriaNombre(ficha);
                  const prioridad = getFichaPrioridadResumen(ficha);
                  const fecha = formatFecha(getFichaFecha(ficha));
                  const revision = getFichaEstadoRevisionTexto(ficha);
                  const origen = getFichaOrigenLote(ficha);
                  const isNueva = idsNuevas.has(String(ficha.id));

                  return (
                    <tr
                      key={String(ficha.id)}
                      data-ficha-id={String(ficha.id)}
                      onClick={() => onSelectFicha(ficha)}
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          onSelectFicha(ficha);
                        }
                      }}
                      aria-selected={isSelected}
                      className={`group cursor-pointer transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-blue-400 ${
                        isNueva
                          ? 'bg-cyan-500/10 shadow-[inset_3px_0_0_0_#38BDF8]'
                          : ''
                      } ${
                        isSelected
                          ? 'bg-gradient-to-r from-blue-600/25 via-blue-600/12 to-transparent shadow-[inset_3px_0_0_0_#38BDF8]'
                          : 'hover:bg-blue-950/30'
                      }`}
                    >
                      <td className="py-3 pr-3 pl-5 whitespace-nowrap">
                        <div className="font-mono font-semibold text-slate-100 tabular-nums">
                          {String(ficha.id)}
                        </div>
                        {origen && (
                          <div className="mt-0.5 font-mono text-[11px] text-slate-400">
                            {origen}
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-3 whitespace-nowrap">
                        {catCodigo ? (
                          <span className="font-medium text-slate-100">
                            <span className="font-mono text-blue-300">{catCodigo}</span>
                            {catNombre ? ` · ${catNombre}` : ''}
                          </span>
                        ) : (
                          <span className="text-slate-400">
                            Sin categoría — revisión pendiente
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-3 text-slate-200 max-w-[230px]">
                        <span className="line-clamp-2" title={prioridad}>
                          {prioridad}
                        </span>
                      </td>
                      <td className="px-3 py-3 whitespace-nowrap">
                        <div className="space-y-0.5">
                          <ClassificationStatus estado={estado} compact />
                          <p className="text-[11px] text-slate-400">{revision}</p>
                        </div>
                      </td>
                      <td className="px-3 py-3 font-mono text-slate-300 whitespace-nowrap tabular-nums">
                        {fecha}
                      </td>
                      <td className="py-3 pr-4 pl-2 text-right">
                        <ChevronRight
                          className={`inline h-4 w-4 transition-colors ${
                            isSelected
                              ? 'text-cyan-300'
                              : 'text-slate-500 group-hover:text-slate-200'
                          }`}
                          aria-hidden="true"
                        />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* Vista móvil (< md) */}
          <div className="divide-y divide-blue-500/10 md:hidden">
            {fichasFiltradas.map((ficha) => {
              const isSelected =
                selectedFichaId !== null &&
                String(selectedFichaId) === String(ficha.id);
              const catCodigo = getFichaCategoriaCodigo(ficha);
              const catNombre = getFichaCategoriaNombre(ficha);
              const prioridad = getFichaPrioridadResumen(ficha);
              const fecha = formatFecha(getFichaFecha(ficha));
              const revision = getFichaEstadoRevisionTexto(ficha);
              const origen = getFichaOrigenLote(ficha);
              const isNueva = idsNuevas.has(String(ficha.id));

              return (
                <button
                  key={String(ficha.id)}
                  data-ficha-id={String(ficha.id)}
                  type="button"
                  onClick={() => onSelectFicha(ficha)}
                  className={`flex w-full items-start justify-between gap-3 px-4 py-3.5 text-left transition-colors ${
                    isNueva
                      ? 'bg-cyan-500/10 shadow-[inset_3px_0_0_0_#38BDF8]'
                      : ''
                  } ${
                    isSelected
                      ? 'bg-gradient-to-r from-blue-600/25 via-blue-600/10 to-transparent shadow-[inset_3px_0_0_0_#38BDF8]'
                      : 'hover:bg-blue-950/30'
                  }`}
                >
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs">
                      <span className="font-mono font-semibold text-slate-100 tabular-nums">
                        {String(ficha.id)}
                      </span>
                      <span className="text-slate-500">·</span>
                      <span className="font-mono text-slate-400 tabular-nums">
                        {fecha}
                      </span>
                      {origen && (
                        <>
                          <span className="text-slate-500">·</span>
                          <span className="font-mono text-slate-400">{origen}</span>
                        </>
                      )}
                    </div>
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
                      <ClassificationStatus
                        estado={getFichaEstadoClasificacion(ficha)}
                        compact
                      />
                      {catCodigo && (
                        <>
                          <span className="text-slate-500">·</span>
                          <span className="font-mono font-medium text-blue-300">
                            {catCodigo}
                            {catNombre ? ` · ${catNombre}` : ''}
                          </span>
                        </>
                      )}
                    </div>
                    <p className="text-xs text-slate-300">{prioridad}</p>
                    <p className="text-[11px] text-slate-400">{revision}</p>
                  </div>
                  <ChevronRight
                    className="mt-1 h-4 w-4 shrink-0 text-slate-400"
                    aria-hidden="true"
                  />
                </button>
              );
            })}
          </div>

          {/* Pie de tabla real (sin paginación ficticia) */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-blue-500/15 px-4 py-2.5 text-xs text-slate-400 sm:px-5">
            <span className="tabular-nums">
              Mostrando {fichasFiltradas.length} de {fichas.length} reportes
            </span>
            <span className="text-[11px] text-slate-500">
              Orden provisto por el servidor
            </span>
          </div>
        </>
      )}
    </section>
  );
}
