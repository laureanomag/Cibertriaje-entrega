# Capturas de la interfaz React — 03/12/2026

Evidencia visual de la aplicación operativa (React + FastAPI +
PostgreSQL), tomada con Playwright contra la API real
(`http://localhost:8000`, contenedor `cibertriaje-api`) sobre la base
`cibertriaje_demo` (13 fichas / 1 lote — **sin escrituras**: ninguna
ficha fue creada ni modificada).

**Convención de honestidad:** las operaciones de escritura
(`POST /reportes`, `POST /reportes/lote`, `PATCH /fichas/{id}/revision`)
se interceptaron en el navegador con respuestas mockeadas de forma
idéntica a la del servidor, para documentar los flujos sin alterar la
base de demostración. Las lecturas (`GET /bandeja`, detalle de ficha,
Historial) son reales en todas las capturas.

| Archivo | Contenido | Tipo |
|---|---|---|
| `01_bandeja_atencion.png` | Vista principal: Recepción de reporte + Bandeja ordenada (13 fichas reales) | real |
| `02_ficha_clasificada_auto.png` | Ficha `REP-b20ff6419d1a`: R4 Phishing, confianza 96.8 %, motivo τ\*=0.7454, indicadores y señales | real |
| `03_ficha_baja_confianza.png` | Ficha `REP-87ddb6d77134`: "Sin categoría asignada (baja confianza)" — 39.2 % < τ\*; derivación a revisión | real |
| `04_revision_humana_panel.png` | Sección Revisión humana: observaciones del analista + relaciones R1–R6 | real |
| `06_revision_error_500.png` | Error del servidor al guardar observaciones | PATCH mockeado (500) |
| `08_historial_lotes.png` | Historial de fichas persistidas (orden cronológico, procedencia lote `LT-2026-0001`) | real |
| `09_carga_individual_resultado.png` | "Reporte registrado correctamente" + ficha abierta | POST mockeado (201) |
| `10a_carga_multiple_panel.png` | Panel Carga múltiple (TXT/JSON, límites 100 reportes / 100 KB) | real |
| `10b_carga_multiple_resultado.png` | Resumen de lote: 2 creados, 1 duplicado, 0 rechazados + aviso con identificadores | POST mockeado (201) |
| `11_offline_error.png` | "No se pudo conectar con el servidor. El servicio de Cibertriaje no responde…" | rutas abortadas |
| `13_configuracion_autenticacion.png` | Modal "Conexión con la API y autenticación": URL base + token enmascarado (X-Demo-Token) | real |

Las capturas de la consola Streamlit de la etapa anterior se conservan
en el repositorio de trabajo (material interno, no publicado).
