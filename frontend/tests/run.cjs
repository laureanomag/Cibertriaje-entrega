// Pruebas automatizadas del frontend (sin dependencias nuevas).
// Compila formatters.ts + triageOptions.ts a CJS temporal y verifica
// extractLoteResumen contra una respuesta REAL del contrato API:
//   { lote_id, creados, duplicados, rechazados: [ {linea, motivo} ], fichas: [ids] }
// Uso: npm test  (o: node tests/run.cjs)
'use strict';
const { execSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert');

const ROOT = path.join(__dirname, '..');
const BUILD = path.join(__dirname, '.build');

fs.rmSync(BUILD, { recursive: true, force: true });

// 1. Compilar los módulos de origen TS (tsc ya está en el proyecto).
// tsc emite el output aunque reporte errores de import.meta en CJS —
// se tolera el exit code y se verifica el artefacto generado.
try {
  execSync(
    'npx tsc --ignoreConfig src/utils/formatters.ts src/config/triageOptions.ts ' +
      'src/types/cibertriaje.ts --outDir tests/.build --module commonjs ' +
      '--target es2020 --skipLibCheck --esModuleInterop',
    { cwd: ROOT, stdio: 'inherit' }
  );
} catch {
  /* tsc reporta TS1343/TS2339 por import.meta; el JS igual se emite */
}
const emitido = path.join(BUILD, 'utils', 'formatters.js');
if (!fs.existsSync(emitido)) {
  console.error('FALLO: no se generó tests/.build/utils/formatters.js');
  process.exit(1);
}
// El package.json raíz es "type": "module" — el build de prueba es CJS.
fs.writeFileSync(
  path.join(BUILD, 'package.json'),
  JSON.stringify({ type: 'commonjs' })
);

// 2. Parchear import.meta.env del artefacto CJS (solo en el build de prueba).
const triagePath = path.join(BUILD, 'config', 'triageOptions.js');
fs.writeFileSync(
  triagePath,
  fs
    .readFileSync(triagePath, 'utf8')
    .replace(/import\.meta\.env\?\.(VITE_[A-Z_]*) \|\| /g, 'undefined || ')
);

const {
  extractLoteResumen,
  getFichaRelacionesHumanas,
  getCategoriasDisponiblesParaRelacion,
} = require(path.join(BUILD, 'utils', 'formatters.js'));

// 3. Respuesta representativa del contrato real de POST /reportes/lote.
const apiResponse = {
  lote_id: 'LT-2026-0099',
  creados: 1,
  duplicados: 1,
  rechazados: [
    { linea: 2, motivo: 'texto vacío' },
    { linea: 4, motivo: 'supera 5.000 caracteres' },
  ],
  fichas: ['REP-aaa111bbb222'],
};

const resumen = extractLoteResumen(apiResponse);

// E1: el contador de rechazados refleja la lista real (no cero).
assert.strictEqual(resumen.creados, 1, 'creados');
assert.strictEqual(resumen.duplicados, 1, 'duplicados');
assert.strictEqual(resumen.rechazados, 2, 'rechazados debe ser 2, no 0');
assert.deepStrictEqual(resumen.idsCreados, ['REP-aaa111bbb222'], 'ids');
assert.strictEqual(resumen.rechazos.length, 2, 'detalle de rechazos');
assert.strictEqual(resumen.rechazos[0].linea, 2, 'línea del rechazo 1');
assert.ok(
  String(resumen.rechazos[1].motivo).includes('5.000'),
  'motivo del rechazo 2'
);

// Sin rechazos ni fichas → resumen en cero (no rompe).
const vacio = extractLoteResumen({ creados: 0, duplicados: 0, rechazados: [], fichas: [] });
assert.strictEqual(vacio.rechazados, 0);
assert.deepStrictEqual(vacio.idsCreados, []);

// Compatibilidad con nombres alternativos ya soportados.
const legado = extractLoteResumen({
  cantidad_rechazados: 3,
  fichas_creadas: ['A', 'B'],
});
assert.strictEqual(legado.rechazados, 3, 'cantidad_rechazados numérico');
assert.deepStrictEqual(legado.idsCreados, ['A', 'B'], 'fichas_creadas');

// ------------------------------------------------------------------
// RG-1: relaciones humanas en la estructura REAL servida por la API.
// El backend fusiona las relaciones humanas en
// ``categorias_relacionadas`` con ``origen === 'revision_humana'``,
// junto a los vínculos automáticos (``origen: 'analisis_textual'``).
// Referencia: persistencia_fichas._ficha_servida +
// persistencia_fichas.actualizar_revision.
// ------------------------------------------------------------------

const AUTOMATICA_R4 = {
  categoria: 'R4',
  relacion: 'engaño para revelar credenciales',
  origen: 'analisis_textual',
  evidencia: ['pide clave'],
};
const HUMANA_R1 = {
  categoria: 'R1',
  tipo: 'confirmada',
  relacion: 'vínculo confirmado por el analista',
  origen: 'revision_humana',
  evidencia: [],
};

// 1. Ficha sin relaciones humanas.
assert.deepStrictEqual(
  getFichaRelacionesHumanas({ categorias_relacionadas: [AUTOMATICA_R4] }),
  [],
  'sin humanas: solo automática no cuenta'
);

// 2. R1 humana dentro de categorias_relacionadas.
assert.deepStrictEqual(
  getFichaRelacionesHumanas({
    categorias_relacionadas: [AUTOMATICA_R4, HUMANA_R1],
  }).map((r) => r.categoria),
  ['R1'],
  'R1 en categorias_relacionadas con origen revision_humana'
);

// 3. Mezcla automáticas + humanas: solo las humanas cuentan.
assert.strictEqual(
  getFichaRelacionesHumanas({
    categorias_relacionadas: [
      AUTOMATICA_R4,
      { ...AUTOMATICA_R4, categoria: 'R5' },
      HUMANA_R1,
    ],
  }).length,
  1,
  'automáticas excluidas'
);

// 4. Repetidas entre ambos formatos: sin duplicados.
assert.strictEqual(
  getFichaRelacionesHumanas({
    relaciones_humanas: [{ categoria: 'R2', relacion: 'legado' }],
    categorias_relacionadas: [
      {
        categoria: 'R2',
        tipo: 'confirmada',
        relacion: 'vínculo confirmado por el analista',
        origen: 'revision_humana',
        evidencia: [],
      },
    ],
  }).length,
  1,
  'sin duplicar R2 entre formatos'
);

// 5. Formato legado relaciones_humanas sigue reconocido.
assert.deepStrictEqual(
  getFichaRelacionesHumanas({
    relaciones_humanas: [{ categoria: 'R3', relacion: 'legado' }],
  }).map((r) => r.categoria),
  ['R3'],
  'formato legado compatible'
);

// 6. Tras agregar R1: R1 queda excluida, próxima disponible R2.
assert.deepStrictEqual(
  getCategoriasDisponiblesParaRelacion({
    categorias_relacionadas: [HUMANA_R1],
  }),
  ['R2', 'R3', 'R4', 'R5', 'R6'],
  'R1 excluida; siguiente disponible R2'
);

// 7. Todas vinculadas → sin categorías disponibles (sin selección inválida).
assert.deepStrictEqual(
  getCategoriasDisponiblesParaRelacion({
    categorias_relacionadas: ['R1', 'R2', 'R3', 'R4', 'R5', 'R6'].map(
      (categoria) => ({
        categoria,
        tipo: 'confirmada',
        relacion: 'vínculo confirmado por el analista',
        origen: 'revision_humana',
        evidencia: [],
      })
    ),
  }),
  [],
  'todas vinculadas: lista vacía'
);

fs.rmSync(BUILD, { recursive: true, force: true });
console.log(
  'OK — 4/4 aserciones de extractLoteResumen (contrato real API)\n' +
    'OK — 7/7 casos de relaciones humanas (estructura real servida)'
);
