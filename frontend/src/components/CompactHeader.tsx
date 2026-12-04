import { History, KeyRound } from 'lucide-react';

export type ActiveWorkspaceView = 'triaje' | 'historial';

interface CompactHeaderProps {
  activeView: ActiveWorkspaceView;
  onNavigate: (view: ActiveWorkspaceView) => void;
  onOpenConnection: () => void;
  hasToken: boolean;
  demoMode: boolean;
}

function IlluminatedShieldEmblem() {
  return (
    <div
      aria-hidden="true"
      className="relative flex h-12 w-12 shrink-0 items-center justify-center"
    >
      {/* Halo eléctrico azul y cian detrás del escudo */}
      <div className="absolute inset-0 rounded-full bg-cyan-400/20 blur-md" />
      <svg
        viewBox="0 0 64 64"
        className="relative h-12 w-12 drop-shadow-[0_0_10px_rgba(34,211,238,0.45)]"
        fill="none"
      >
        <defs>
          <radialGradient id="soc-shield-halo" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#22D3EE" stopOpacity="0.32" />
            <stop offset="65%" stopColor="#2563EB" stopOpacity="0.14" />
            <stop offset="100%" stopColor="#020714" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="soc-shield-stroke" x1="16" y1="12" x2="48" y2="52" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#67E8F9" />
            <stop offset="50%" stopColor="#38BDF8" />
            <stop offset="100%" stopColor="#3B82F6" />
          </linearGradient>
          <linearGradient id="soc-shield-fill" x1="32" y1="14" x2="32" y2="50" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#0F2954" stopOpacity="0.92" />
            <stop offset="100%" stopColor="#051026" stopOpacity="0.96" />
          </linearGradient>
        </defs>

        <circle cx="32" cy="32" r="30" fill="url(#soc-shield-halo)" />

        {/* Anillos tecnológicos concéntricos */}
        <circle
          cx="32"
          cy="32"
          r="28.5"
          stroke="#38BDF8"
          strokeOpacity="0.32"
          strokeWidth="0.9"
          strokeDasharray="12 5 4 5"
        />
        <circle
          cx="32"
          cy="32"
          r="24"
          stroke="#22D3EE"
          strokeOpacity="0.48"
          strokeWidth="1"
          strokeDasharray="24 7 8 7"
        />
        <circle
          cx="32"
          cy="32"
          r="20.2"
          stroke="#3B82F6"
          strokeOpacity="0.28"
          strokeWidth="0.75"
        />

        {/* Nodos sobre los anillos */}
        <circle cx="32" cy="3.5" r="1.4" fill="#67E8F9" />
        <circle cx="60.5" cy="32" r="1.2" fill="#38BDF8" />
        <circle cx="32" cy="60.5" r="1.2" fill="#3B82F6" />
        <circle cx="3.5" cy="32" r="1.4" fill="#67E8F9" />

        {/* Silueta iluminada del escudo */}
        <path
          d="M32 14.5L45.5 20V30.8C45.5 39.2 39.8 46.2 32 49.5C24.2 46.2 18.5 39.2 18.5 30.8V20L32 14.5Z"
          fill="url(#soc-shield-fill)"
          stroke="url(#soc-shield-stroke)"
          strokeWidth="1.65"
          strokeLinejoin="round"
        />
        <path
          d="M32 17.8L42.5 22.1V30.6C42.5 37.3 38 43 32 45.8C26 43 21.5 37.3 21.5 30.6V22.1L32 17.8Z"
          stroke="#7DD3FC"
          strokeOpacity="0.35"
          strokeWidth="0.8"
          strokeLinejoin="round"
        />

        {/* Candado / núcleo de seguridad interior */}
        <path
          d="M28.5 29.5V27.2C28.5 25.3 30.1 23.8 32 23.8C33.9 23.8 35.5 25.3 35.5 27.2V29.5"
          stroke="#E0F2FE"
          strokeWidth="1.5"
          strokeLinecap="round"
        />
        <rect
          x="26.8"
          y="29.5"
          width="10.4"
          height="8.4"
          rx="2"
          fill="#0B2247"
          stroke="#67E8F9"
          strokeWidth="1.35"
        />
        <circle cx="32" cy="33.6" r="1.25" fill="#67E8F9" />
      </svg>
    </div>
  );
}

function HeaderLateralDigitalGlobe() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-y-0 right-0 w-[340px] sm:w-[480px] overflow-hidden select-none"
    >
      {/* Brillo eléctrico lateral detrás del globo */}
      <div className="absolute -top-12 right-8 h-44 w-72 rounded-full bg-cyan-500/12 blur-2xl" />
      <div className="absolute -bottom-10 right-24 h-36 w-64 rounded-full bg-blue-600/14 blur-2xl" />

      <svg
        viewBox="0 0 460 150"
        className="h-full w-full opacity-55"
        fill="none"
        preserveAspectRatio="xMaxYMid slice"
      >
        <defs>
          <radialGradient id="header-globe-fade" cx="76%" cy="52%" r="55%">
            <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.45" />
            <stop offset="65%" stopColor="#2563EB" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#020714" stopOpacity="0" />
          </radialGradient>
        </defs>

        <circle cx="355" cy="76" r="112" fill="url(#header-globe-fade)" opacity="0.24" />

        {/* Globo digital con meridianos y paralelos */}
        <g strokeOpacity="0.42">
          <circle cx="355" cy="76" r="88" stroke="#38BDF8" strokeWidth="1" />
          <circle
            cx="355"
            cy="76"
            r="102"
            stroke="#3B82F6"
            strokeOpacity="0.28"
            strokeWidth="0.8"
            strokeDasharray="4 6"
          />
          <ellipse cx="355" cy="76" rx="88" ry="26" stroke="#38BDF8" strokeWidth="0.85" />
          <ellipse cx="355" cy="76" rx="88" ry="56" stroke="#3B82F6" strokeWidth="0.8" />
          <ellipse cx="355" cy="76" rx="34" ry="88" stroke="#38BDF8" strokeWidth="0.85" />
          <ellipse cx="355" cy="76" rx="64" ry="88" stroke="#3B82F6" strokeWidth="0.75" />
          <line x1="267" y1="76" x2="443" y2="76" stroke="#60A5FA" strokeWidth="0.75" />
          <line x1="355" y1="-12" x2="355" y2="164" stroke="#60A5FA" strokeWidth="0.75" />
        </g>

        {/* Conexiones de red proyectadas hacia el lateral del encabezado */}
        <path
          d="M170 52 L248 34 L298 62 L355 48 L412 68 L385 112 L318 102 L262 118"
          stroke="#22D3EE"
          strokeOpacity="0.4"
          strokeWidth="0.9"
        />
        <path
          d="M210 98 L298 62 L340 124 M248 34 L318 102"
          stroke="#3B82F6"
          strokeOpacity="0.32"
          strokeWidth="0.75"
          strokeDasharray="3 4"
        />

        {/* Nodos de red y partículas digitales sutiles */}
        <circle cx="170" cy="52" r="1.5" fill="#60A5FA" fillOpacity="0.65" />
        <circle cx="210" cy="98" r="1.6" fill="#38BDF8" fillOpacity="0.7" />
        <circle cx="248" cy="34" r="2" fill="#22D3EE" fillOpacity="0.8" />
        <circle cx="298" cy="62" r="2.2" fill="#67E8F9" fillOpacity="0.85" />
        <circle cx="355" cy="48" r="2.1" fill="#38BDF8" fillOpacity="0.85" />
        <circle cx="412" cy="68" r="2" fill="#22D3EE" fillOpacity="0.8" />
        <circle cx="385" cy="112" r="1.8" fill="#60A5FA" fillOpacity="0.75" />
        <circle cx="318" cy="102" r="1.9" fill="#38BDF8" fillOpacity="0.8" />
        <circle cx="262" cy="118" r="1.5" fill="#60A5FA" fillOpacity="0.6" />
        <circle cx="132" cy="84" r="1.2" fill="#67E8F9" fillOpacity="0.45" />
        <circle cx="192" cy="22" r="1.2" fill="#38BDF8" fillOpacity="0.45" />
      </svg>

      {/* Velo lateral para mantener legibilidad total de botones y texto */}
      <div className="absolute inset-0 bg-gradient-to-r from-[#030A1B] via-[#040E24]/55 to-transparent" />
    </div>
  );
}

export function CompactHeader({
  activeView,
  onNavigate,
  onOpenConnection,
  hasToken,
  demoMode,
}: CompactHeaderProps) {
  return (
    <header className="relative z-20 overflow-hidden border-b border-cyan-400/20 bg-gradient-to-r from-[#030A1B]/95 via-[#05122B]/92 to-[#030A1B]/95 backdrop-blur-md">
      <HeaderLateralDigitalGlobe />

      <div className="relative z-10 mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
        {/* Identidad SOC: Escudo iluminado con anillos tecnológicos + Outfit SemiBold + Inter Regular */}
        <button
          type="button"
          onClick={() => onNavigate('triaje')}
          className="flex items-center gap-3.5 rounded-lg text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400"
        >
          <IlluminatedShieldEmblem />

          <div className="min-w-0">
            <h1 className="font-brand text-lg font-semibold tracking-[0.12em] text-white sm:text-xl leading-tight">
              CIBERTRIAJE
            </h1>
            <p className="font-subtitle text-xs font-normal text-cyan-100/80 sm:text-[13px] leading-snug">
              Centro de análisis inicial de incidentes de ciberseguridad
            </p>
          </div>
        </button>

        {/* Accesos secundarios discretos: Centro de triaje, Historial y Configuración */}
        <nav
          aria-label="Navegación secundaria"
          className="flex items-center gap-2 sm:gap-2.5"
        >
          {activeView === 'historial' && (
            <button
              type="button"
              onClick={() => onNavigate('triaje')}
              className="whitespace-nowrap shrink-0 rounded-lg border border-cyan-400/35 bg-blue-600/25 px-3 py-1.5 text-xs font-medium text-cyan-50 transition-colors hover:bg-blue-600/35 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400"
            >
              Volver al Centro de triaje
            </button>
          )}

          <button
            type="button"
            onClick={() =>
              onNavigate(activeView === 'historial' ? 'triaje' : 'historial')
            }
            aria-current={activeView === 'historial' ? 'page' : undefined}
            className={`inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400 ${
              activeView === 'historial'
                ? 'border-cyan-400/50 bg-blue-500/25 text-white shadow-[0_0_16px_rgba(34,211,238,0.18)]'
                : 'border-cyan-400/25 bg-[#061229]/85 text-slate-200 hover:border-cyan-400/45 hover:text-white'
            }`}
          >
            <History className="h-3.5 w-3.5 text-cyan-300" aria-hidden="true" />
            <span>Historial</span>
          </button>

          <button
            type="button"
            onClick={onOpenConnection}
            className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-lg border border-cyan-400/25 bg-[#061229]/85 px-3 py-1.5 text-xs font-medium text-slate-100 transition-colors hover:border-cyan-400/45 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400"
          >
            <KeyRound
              className={`h-3.5 w-3.5 ${
                demoMode ? 'text-amber-300' : 'text-cyan-300'
              }`}
              aria-hidden="true"
            />
            <span className="hidden sm:inline">
              {demoMode
                ? 'Modo demostración'
                : hasToken
                  ? 'Configuración'
                  : 'Configuración / Token'}
            </span>
            <span className="sm:hidden">Token</span>
          </button>
        </nav>
      </div>

      {/* Línea sutil inferior con acento eléctrico azul y cian */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-cyan-400/55 to-transparent"
      />
    </header>
  );
}
