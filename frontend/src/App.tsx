import { useCallback, useEffect, useRef, useState } from 'react';
import { AuthConnectionModal } from './components/AuthConnectionModal';
import {
  CompactHeader,
  type ActiveWorkspaceView,
} from './components/CompactHeader';
import { CyberBackground } from './components/CyberBackground';
import { FichaDetailDrawer } from './components/FichaDetailDrawer';
import { HistorialView } from './components/HistorialView';
import { RegistroExitosoToast } from './components/RegistroExitosoToast';
import { TriageWorkspace } from './components/TriageWorkspace';
import { DEMO_FICHAS_EJEMPLO } from './data/demoData';
import {
  CibertriajeApiError,
  getEnvApiBaseUrl,
  obtenerBandeja,
  obtenerSalud,
  type ApiClientConfig,
} from './services/api';
import type {
  ApiErrorParsed,
  FichaIncidente,
  LoteRespuesta,
} from './types/cibertriaje';

const TOKEN_SESSION_KEY = 'cibertriaje.demoToken';

function leerTokenSesion(): string {
  try {
    return window.sessionStorage.getItem(TOKEN_SESSION_KEY) ?? '';
  } catch {
    return '';
  }
}

function guardarTokenSesion(valor: string): void {
  try {
    if (valor.trim()) {
      window.sessionStorage.setItem(TOKEN_SESSION_KEY, valor.trim());
    } else {
      window.sessionStorage.removeItem(TOKEN_SESSION_KEY);
    }
  } catch {
    /* sessionStorage no disponible: el token vive solo en memoria */
  }
}

export default function App() {
  const envBaseUrl = getEnvApiBaseUrl();

  const [activeView, setActiveView] = useState<ActiveWorkspaceView>('triaje');
  // Por defecto la UI habla con su mismo origen: la API que sirve esta
  // página es el backend. Sin VITE_API_BASE_URL ni intervención manual.
  const [apiBaseUrl, setApiBaseUrl] = useState<string>(
    envBaseUrl || window.location.origin
  );
  // El token se conserva en sessionStorage: sobrevive recargas y
  // navegación interna de la misma pestaña, y se borra al cerrarla —
  // no se pide la credencial en cada recarga ni queda en disco.
  const [token, setToken] = useState<string>(leerTokenSesion);
  const [demoMode, setDemoMode] = useState<boolean>(false);

  const [isAuthModalOpen, setIsAuthModalOpen] = useState<boolean>(false);
  const [authPromptReason, setAuthPromptReason] = useState<string | null>(null);

  const [fichas, setFichas] = useState<FichaIncidente[]>([]);
  const [isLoadingBandeja, setIsLoadingBandeja] = useState<boolean>(false);
  const [bandejaError, setBandejaError] = useState<
    ApiErrorParsed | string | null
  >(null);

  const [selectedFicha, setSelectedFicha] = useState<FichaIncidente | null>(
    null
  );
  const [drawerFicha, setDrawerFicha] = useState<FichaIncidente | null>(null);
  const [justProcessedId, setJustProcessedId] = useState<
    string | number | null
  >(null);

  const apiConfig: ApiClientConfig = {
    baseUrl: envBaseUrl || apiBaseUrl,
    token,
  };

  // La API informa por /salud si exige credencial: se conoce antes de
  // tocar cualquier endpoint protegido.
  const [authRequerida, setAuthRequerida] = useState<boolean>(false);

  const handleUnauthorized = useCallback(() => {
    // La credencial almacenada quedó rechazada: se descarta para no
    // reintentarla automáticamente en la próxima recarga.
    guardarTokenSesion('');
    setToken('');
    setAuthPromptReason(
      'Ingresá el token de acceso para continuar. Se conserva en esta pestaña del navegador mientras dure la sesión.'
    );
    setIsAuthModalOpen(true);
  }, []);

  const cargarBandeja = useCallback(
    async (
      overrideConfig?: ApiClientConfig,
      options?: { forceReal?: boolean }
    ): Promise<boolean> => {
      if (demoMode && !options?.forceReal) {
        return false;
      }

      const cfg = overrideConfig ?? apiConfig;
      if (!cfg.baseUrl.trim()) {
        setBandejaError({
          status: null,
          code: 'CONFIG_ERROR',
          title: 'Conexión con la API no configurada',
          message:
            'Configurá la URL base de la API FastAPI (mediante VITE_API_BASE_URL o desde Configuración) para consultar la Bandeja de atención.',
          details: [],
        });
        return false;
      }

      setIsLoadingBandeja(true);
      setBandejaError(null);
      try {
        const list = await obtenerBandeja(cfg);
        setFichas(list);

        setSelectedFicha((current) => {
          if (!current) return null;
          const match = list.find(
            (item) => String(item.id) === String(current.id)
          );
          return match ? { ...current, ...match } : current;
        });

        setDrawerFicha((current) => {
          if (!current) return null;
          const match = list.find(
            (item) => String(item.id) === String(current.id)
          );
          return match ? { ...current, ...match } : current;
        });
        return true;
      } catch (err) {
        if (err instanceof CibertriajeApiError) {
          setBandejaError(err.parsed);
          if (err.parsed.code === 'UNAUTHORIZED') {
            handleUnauthorized();
          } else if (err.parsed.code === 'RATE_LIMITED') {
            // G: el token rechazado tampoco queda activo en memoria —
            // si permaneciera en apiConfig, cada request posterior lo
            // reutilizaría contra una IP ya limitada.
            setToken('');
            guardarTokenSesion('');
            setAuthPromptReason(
              'Se superó la cantidad de intentos permitidos. Esperá un minuto antes de volver a ingresar el token.'
            );
            setIsAuthModalOpen(true);
          }
        } else {
          setBandejaError(
            'No se pudo obtener la bandeja de atención del servidor.'
          );
        }
        return false;
      } finally {
        setIsLoadingBandeja(false);
      }
    },
    [apiConfig, demoMode, handleUnauthorized]
  );

  // Arranque: /salud es público e informa si la API exige token. Si lo
  // exige y no hay credencial guardada, se pide ANTES de cualquier
  // consulta protegida — ninguna request sin token llega al servidor.
  useEffect(() => {
    if (demoMode) return;
    const baseUrl = envBaseUrl || apiBaseUrl;
    if (!baseUrl.trim()) return;
    let cancelado = false;
    obtenerSalud({ baseUrl, token })
      .then((salud) => {
        if (cancelado) return;
        setAuthRequerida(Boolean(salud.auth_requerida));
        if (salud.auth_requerida && !token.trim()) {
          setAuthPromptReason(
            'Ingresá tu token de acceso para usar Cibertriaje. El enlace ya está configurado: solo necesitás la credencial que te entregaron.'
          );
          setIsAuthModalOpen(true);
          return;
        }
        void cargarBandeja();
      })
      .catch(() => {
        // Si /salud no responde, la bandeja produce el error de red
        // correspondiente con su mensaje y acción de reintento.
        if (!cancelado) void cargarBandeja();
      });
    return () => {
      cancelado = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const [fichasNuevas, setFichasNuevas] = useState<string[]>([]);
  const fichasNuevasTimer = useRef<number | null>(null);
  // U1/U2: aviso persistente con los ids reales devueltos por la API;
  // se muestra solo tras confirmación de éxito del servidor.
  const [avisoRegistro, setAvisoRegistro] = useState<string[] | null>(null);
  const [resetFiltrosKey, setResetFiltrosKey] = useState(0);

  // Resaltado temporal + desplazamiento: no altera el orden de la
  // cola, solo ayuda a localizar las fichas recién creadas.
  const marcarFichasNuevas = useCallback((ids: Array<string | number>) => {
    const limpias = ids.map(String).filter(Boolean);
    if (limpias.length === 0) return;
    if (fichasNuevasTimer.current !== null) {
      window.clearTimeout(fichasNuevasTimer.current);
    }
    setFichasNuevas(limpias);
    fichasNuevasTimer.current = window.setTimeout(() => {
      setFichasNuevas([]);
      fichasNuevasTimer.current = null;
    }, 7000);
  }, []);

  const handleReportCreated = async (created: FichaIncidente) => {
    setJustProcessedId(created.id);
    setSelectedFicha(created);
    setFichas((prev) => {
      const exists = prev.some((f) => String(f.id) === String(created.id));
      return exists ? prev : [created, ...prev];
    });
    await cargarBandeja();
    marcarFichasNuevas([created.id]);
    setAvisoRegistro([String(created.id)]);
  };

  const handleBatchSuccess = async (result?: LoteRespuesta) => {
    await cargarBandeja();
    const ids =
      (result?.fichas as Array<string | number> | undefined) ??
      result?.fichas_creadas ??
      result?.ids_creados ??
      [];
    marcarFichasNuevas(ids);
    if (ids.length > 0) {
      setAvisoRegistro(ids.map(String));
    }
  };

  // U2: abre la ficha directamente — funciona aunque filtros,
  // búsqueda o el orden por prioridad la oculten en la bandeja.
  const handleAbrirFichaDesdeAviso = (id: string) => {
    const ficha = fichas.find((f) => String(f.id) === id);
    if (ficha) {
      setSelectedFicha(ficha);
      setDrawerFicha(ficha);
    }
    setAvisoRegistro(null);
  };

  // U2: quita búsqueda y filtros para que la ficha quede visible en
  // la bandeja, resaltada y desplazada por el mecanismo existente.
  const handleVerEnBandejaDesdeAviso = () => {
    const ids = avisoRegistro ?? [];
    setResetFiltrosKey((k) => k + 1);
    marcarFichasNuevas(ids);
    setAvisoRegistro(null);
  };

  const handleFichaUpdated = (updated: FichaIncidente) => {
    setSelectedFicha((current) =>
      current && String(current.id) === String(updated.id)
        ? { ...current, ...updated }
        : current
    );
    setDrawerFicha((current) =>
      current && String(current.id) === String(updated.id)
        ? { ...current, ...updated }
        : current
    );
    setFichas((prev) =>
      prev.map((item) =>
        String(item.id) === String(updated.id) ? { ...item, ...updated } : item
      )
    );
    if (!demoMode) {
      void cargarBandeja();
    }
  };

  const handleSaveConnection = (nextUrl: string, nextToken: string) => {
    const effectiveUrl = envBaseUrl || nextUrl;
    setApiBaseUrl(effectiveUrl);
    setToken(nextToken);
    setAuthPromptReason(null);
    if (demoMode) {
      setDemoMode(false);
      setFichas([]);
      setSelectedFicha(null);
      setDrawerFicha(null);
    }
    setBandejaError(null);
    if (effectiveUrl) {
      // O5: el token se persiste SOLO tras una respuesta satisfactoria
      // del servidor — un token incorrecto (401/429) nunca queda
      // guardado en sessionStorage ni se reintenta solo al recargar.
      void cargarBandeja(
        { baseUrl: effectiveUrl, token: nextToken },
        { forceReal: true }
      ).then((ok) => {
        if (ok) guardarTokenSesion(nextToken);
      });
    }
  };

  const handleToggleDemoMode = (enable: boolean) => {
    setDemoMode(enable);
    setBandejaError(null);
    setAuthPromptReason(null);
    setDrawerFicha(null);
    setJustProcessedId(null);
    if (enable) {
      setFichas(DEMO_FICHAS_EJEMPLO);
      setSelectedFicha(null);
    } else {
      setFichas([]);
      setSelectedFicha(null);
      if (envBaseUrl || apiBaseUrl) {
        if (authRequerida && !token.trim()) {
          setAuthPromptReason(
            'Ingresá tu token de acceso para usar la conexión real con la API.'
          );
          setIsAuthModalOpen(true);
        } else {
          void cargarBandeja(undefined, { forceReal: true });
        }
      }
    }
  };

  return (
    <div className="relative min-h-screen bg-[#020714] text-slate-100 flex flex-col">
      <CyberBackground />

      <CompactHeader
        activeView={activeView}
        onNavigate={(view) => {
          setActiveView(view);
          setDrawerFicha(null);
        }}
        onOpenConnection={() => {
          setAuthPromptReason(null);
          setIsAuthModalOpen(true);
        }}
        hasToken={token.trim().length > 0}
        demoMode={demoMode}
      />

      {demoMode && (
        <div className="relative z-10 border-b border-amber-500/30 bg-amber-950/35 px-4 py-2 text-xs text-amber-200 sm:px-6">
          <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2">
            <p>
              Vista de demostración activa: los registros mostrados son ejemplos ilustrativos sin conexión real al backend ni a PostgreSQL.
            </p>
            <button
              type="button"
              onClick={() => handleToggleDemoMode(false)}
              className="font-medium text-amber-100 underline underline-offset-4 hover:text-white"
            >
              Volver a conexión real con la API
            </button>
          </div>
        </div>
      )}

      <main className="relative z-10 mx-auto w-full max-w-[1440px] flex-1 px-4 py-5 sm:px-6">
        {activeView === 'triaje' ? (
          <TriageWorkspace
            apiConfig={apiConfig}
            demoMode={demoMode}
            fichas={fichas}
            isLoadingBandeja={isLoadingBandeja}
            bandejaError={bandejaError}
            selectedFicha={selectedFicha}
            justProcessedId={justProcessedId}
            fichasNuevas={fichasNuevas}
            resetFiltrosKey={resetFiltrosKey}
            onUnauthorized={handleUnauthorized}
            onOpenAuth={() => setIsAuthModalOpen(true)}
            onReportCreated={handleReportCreated}
            onBatchSuccess={handleBatchSuccess}
            onRefreshBandeja={() => void cargarBandeja()}
            onSelectFicha={(ficha) => {
              setJustProcessedId(null);
              setSelectedFicha(ficha);
            }}
            onClearSelection={() => setSelectedFicha(null)}
            onFichaUpdated={handleFichaUpdated}
            onOpenFullDetail={(ficha) => {
              setSelectedFicha(ficha);
              setDrawerFicha(ficha);
            }}
            onEnableDemoMode={() => handleToggleDemoMode(true)}
          />
        ) : (
          <HistorialView
            fichas={fichas}
            isLoading={isLoadingBandeja}
            error={bandejaError}
            demoMode={demoMode}
            isApiConfigured={Boolean(apiConfig.baseUrl.trim())}
            selectedFichaId={drawerFicha ? drawerFicha.id : null}
            fichasNuevas={fichasNuevas}
            resetFiltrosKey={resetFiltrosKey}
            onRefresh={() => void cargarBandeja()}
            onSelectFicha={(ficha) => {
              setSelectedFicha(ficha);
              setDrawerFicha(ficha);
            }}
            onOpenAuth={() => setIsAuthModalOpen(true)}
            onEnableDemoMode={() => handleToggleDemoMode(true)}
          />
        )}
      </main>

      {avisoRegistro && (
        <RegistroExitosoToast
          ids={avisoRegistro}
          onAbrirFicha={handleAbrirFichaDesdeAviso}
          onVerEnBandeja={handleVerEnBandejaDesdeAviso}
          onCerrar={() => setAvisoRegistro(null)}
        />
      )}

      <FichaDetailDrawer
        ficha={drawerFicha}
        onClose={() => setDrawerFicha(null)}
        apiConfig={apiConfig}
        demoMode={demoMode}
        onUnauthorized={handleUnauthorized}
        onOpenAuth={() => setIsAuthModalOpen(true)}
        onFichaUpdated={handleFichaUpdated}
      />

      <AuthConnectionModal
        isOpen={isAuthModalOpen}
        onClose={() => setIsAuthModalOpen(false)}
        apiBaseUrl={envBaseUrl || apiBaseUrl}
        envBaseUrl={envBaseUrl}
        token={token}
        authPromptReason={authPromptReason}
        demoMode={demoMode}
        onSaveConnection={handleSaveConnection}
        onToggleDemoMode={handleToggleDemoMode}
      />
    </div>
  );
}
