# Interfaz web de Cibertriaje

Código fuente de la interfaz de Cibertriaje, escrita en React y TypeScript y construida con Vite y Tailwind CSS.

La versión compilada está en `web/`, en la raíz del repositorio, y la sirve la propia API. Para usar el sistema no hace falta compilar la interfaz: alcanza con seguir `MANUAL_INSTALACION.md`.

## Requisitos

- Node.js 20.19 o posterior (o 22.12 o posterior)

## Comandos

```bash
npm ci          # instala las dependencias exactas del package-lock.json
npm run dev     # servidor de desarrollo en http://localhost:3000
npm test        # pruebas automáticas (tests/run.cjs)
npm run lint    # verificación de tipos con TypeScript
npm run build   # compila la interfaz en dist/
```

Para actualizar la interfaz que sirve la API, se copia el contenido de `dist/` en `web/`.

## Configuración

La interfaz lee estas variables de entorno opcionales al compilar:

| Variable | Uso | Valor por defecto |
| --- | --- | --- |
| `VITE_API_BASE_URL` | Dirección base de la API | El mismo origen que sirve la interfaz |
| `VITE_ENDPOINT_REPORTES` | Ruta para registrar un reporte | `/reportes` |
| `VITE_ENDPOINT_LOTE_JSON` | Ruta para la carga múltiple en JSON | `/reportes/lote` |
| `VITE_ENDPOINT_LOTE_TXT` | Ruta para la carga múltiple en texto | `/reportes/lote` |

## Estructura

```text
src/
  components/   Componentes de la interfaz (bandeja, ficha, carga, historial)
  config/       Opciones de triaje y rutas de la API
  services/     Comunicación con la API
  types/        Tipos de datos compartidos
  utils/        Funciones de formato
  data/         Datos de demostración
tests/          Pruebas automáticas
```
