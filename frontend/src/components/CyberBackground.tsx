export function CyberBackground() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 overflow-hidden select-none z-0"
    >
      {/* Base e iluminación atmosférica azul marino profundo, azul eléctrico y cian */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_80%_50%_at_50%_-10%,rgba(37,99,235,0.20),transparent),radial-gradient(ellipse_55%_45%_at_92%_12%,rgba(34,211,238,0.12),transparent),radial-gradient(ellipse_60%_45%_at_8%_95%,rgba(14,165,233,0.12),transparent)]" />

      {/* Halos laterales sutiles */}
      <div className="absolute -top-28 right-0 h-[460px] w-[620px] rounded-full bg-blue-600/12 blur-[120px]" />
      <div className="absolute -bottom-36 -left-24 h-[460px] w-[520px] rounded-full bg-cyan-500/10 blur-[120px]" />

      {/* Malla sutil de partículas y conexiones digitales en fondo (baja opacidad para máxima legibilidad) */}
      <svg
        viewBox="0 0 1440 900"
        className="absolute inset-0 h-full w-full opacity-30"
        fill="none"
        preserveAspectRatio="xMidYMid slice"
      >
        {/* Conexiones digitales sutiles en cuadrante inferior izquierdo */}
        <path
          d="M-20 760 L92 710 L185 775 L278 690 L380 742 L440 835"
          stroke="rgba(56,189,248,0.28)"
          strokeWidth="0.9"
        />
        <path
          d="M92 710 L145 612 L278 690 M185 775 L120 870"
          stroke="rgba(59,130,246,0.22)"
          strokeWidth="0.8"
          strokeDasharray="3 5"
        />

        {/* Conexiones digitales sutiles en cuadrante superior y lateral derecho */}
        <path
          d="M1080 180 L1185 142 L1295 210 L1410 155"
          stroke="rgba(34,211,238,0.22)"
          strokeWidth="0.85"
        />
        <path
          d="M1185 142 L1245 275 L1372 320 M1295 210 L1340 112"
          stroke="rgba(59,130,246,0.2)"
          strokeWidth="0.75"
          strokeDasharray="3 5"
        />
        <path
          d="M1190 735 L1285 680 L1388 745 L1455 695"
          stroke="rgba(56,189,248,0.24)"
          strokeWidth="0.85"
        />
        <path
          d="M1285 680 L1328 815"
          stroke="rgba(59,130,246,0.18)"
          strokeWidth="0.75"
          strokeDasharray="3 4"
        />

        {/* Nodos conectados */}
        <circle cx="92" cy="710" r="2.2" fill="#38BDF8" fillOpacity="0.65" />
        <circle cx="145" cy="612" r="1.8" fill="#60A5FA" fillOpacity="0.55" />
        <circle cx="185" cy="775" r="2.2" fill="#22D3EE" fillOpacity="0.65" />
        <circle cx="278" cy="690" r="2.4" fill="#38BDF8" fillOpacity="0.7" />
        <circle cx="380" cy="742" r="1.8" fill="#60A5FA" fillOpacity="0.55" />

        <circle cx="1080" cy="180" r="1.8" fill="#60A5FA" fillOpacity="0.55" />
        <circle cx="1185" cy="142" r="2.2" fill="#22D3EE" fillOpacity="0.65" />
        <circle cx="1295" cy="210" r="2.2" fill="#38BDF8" fillOpacity="0.65" />
        <circle cx="1245" cy="275" r="1.8" fill="#60A5FA" fillOpacity="0.5" />
        <circle cx="1372" cy="320" r="1.8" fill="#38BDF8" fillOpacity="0.5" />

        <circle cx="1190" cy="735" r="1.8" fill="#60A5FA" fillOpacity="0.5" />
        <circle cx="1285" cy="680" r="2.2" fill="#22D3EE" fillOpacity="0.65" />
        <circle cx="1388" cy="745" r="2" fill="#38BDF8" fillOpacity="0.6" />

        {/* Partículas digitales dispersas sutiles */}
        <circle cx="64" cy="240" r="1.3" fill="#67E8F9" fillOpacity="0.45" />
        <circle cx="148" cy="365" r="1.1" fill="#60A5FA" fillOpacity="0.35" />
        <circle cx="48" cy="495" r="1.4" fill="#38BDF8" fillOpacity="0.4" />
        <circle cx="315" cy="180" r="1.1" fill="#67E8F9" fillOpacity="0.3" />
        <circle cx="520" cy="840" r="1.2" fill="#38BDF8" fillOpacity="0.35" />
        <circle cx="885" cy="855" r="1.1" fill="#60A5FA" fillOpacity="0.3" />
        <circle cx="1015" cy="480" r="1.1" fill="#67E8F9" fillOpacity="0.28" />
        <circle cx="1395" cy="470" r="1.3" fill="#38BDF8" fillOpacity="0.4" />
        <circle cx="1412" cy="590" r="1.2" fill="#67E8F9" fillOpacity="0.38" />
        <circle cx="760" cy="135" r="1.1" fill="#60A5FA" fillOpacity="0.28" />
      </svg>
    </div>
  );
}
