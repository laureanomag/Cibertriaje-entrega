import type { FichaIncidente } from '../types/cibertriaje';

/**
 * Datos de demostración estrictamente aislados para previsualizar la interfaz
 * cuando el usuario activa explícitamente el modo demostración sin servidor conectado.
 * Nunca se mezclan con respuestas reales del backend.
 */
export const DEMO_FICHAS_EJEMPLO: FichaIncidente[] = [
  {
    id: 'EJEMPLO-104',
    fecha_ingreso: '2026-12-02T13:20:00Z',
    estado_clasificacion: 'clasificado',
    estado_revision: 'Revisión humana pendiente',
    categoria: 'R1',
    confianza: 0.89,
    prioridad: {
      presentacion: 'Alta (orientativa — verificar servicio afectado y datos)',
    },
    texto:
      'Varios integrantes del área administrativa recibieron un correo que simula ser de mesa de ayuda solicitando restablecer la contraseña institucional mediante un enlace externo.',
    resumen: 'Posible campaña de suplantación por correo dirigida al área administrativa.',
    indicadores: ['dominio_externo_sospechoso', 'solicitud_credenciales'],
    senales: ['mencion_correo', 'mencion_enlace', 'urgencia_aparente'],
    phishing: {
      enlace_detectado: true,
      solicitud_credenciales: true,
    },
    avisos: [
      'La categoría asignada y la prioridad son orientativas y requieren confirmación humana.',
    ],
    canal: 'Correo electrónico',
    sector: 'Administración',
    sistema_afectado: 'Correo institucional',
    activo_critico: 'no',
    servicio_afectado: 'no',
    datos_o_dinero_comprometidos: 'desconocido',
    alcance: 'varios',
    en_curso: 'sí',
    origen: 'individual',
    observaciones_analista: null,
    relaciones_humanas: [],
  },
  {
    id: 'EJEMPLO-103',
    fecha_ingreso: '2026-12-02T11:45:00Z',
    estado_clasificacion: 'derivada_baja_confianza',
    estado_revision: 'Revisión humana pendiente',
    categoria: null,
    confianza: 0.41,
    prioridad: {
      presentacion: 'Media–Alta (rango no determinado por falta de datos complementarios)',
    },
    texto:
      'Desde esta mañana el sistema de facturación funciona muy lento y a dos operadoras se les cerró la sesión sin explicación mientras cargaban comprobantes.',
    avisos: [
      'El modelo no alcanzó el nivel de confianza requerido para asignar una categoría.',
    ],
    canal: 'Mesa de ayuda interna',
    sector: 'Facturación',
    sistema_afectado: 'Sistema de facturación',
    servicio_afectado: 'sí',
    en_curso: 'sí',
    lote_id: 'LOTE-DEMO-02',
    observaciones_analista:
      'Contactar a soporte de infraestructura para verificar si coincide con mantenimiento programado.',
    relaciones_humanas: [
      {
        categoria: 'R4',
        relacion: 'Posible degradación operativa a confirmar',
      },
    ],
  },
  {
    id: 'EJEMPLO-102',
    fecha_ingreso: '2026-12-01T18:10:00Z',
    estado_clasificacion: 'pendiente_clasificador',
    estado_revision: 'Revisión humana pendiente',
    categoria: null,
    confianza: null,
    motivo_clasificador:
      'Servicio de clasificación automática temporalmente no disponible al momento del ingreso.',
    prioridad: {
      presentacion: 'No determinada — requiere evaluación manual del analista',
    },
    texto:
      'Se detectó un archivo ejecutable desconocido en la carpeta de descargas de una terminal compartida en recepción.',
    avisos: [
      'Ficha registrada sin clasificación automática; revisar manualmente.',
    ],
    canal: 'Reporte presencial',
    sector: 'Recepción',
    activo_critico: 'desconocido',
    origen: 'individual',
    observaciones_analista: null,
    relaciones_humanas: [],
  },
];
