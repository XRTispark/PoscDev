const path = require('path');
const pluginDir = path.dirname(require.resolve('@rollup/plugin-typescript'));
const p = require.resolve('typescript', { paths: [pluginDir] });
console.log('pluginDir:', pluginDir);
console.log('resolved typescript:', p);
const ts = require(p);
console.log('ts.version:', ts.version);
console.log('typeof ts.ModuleKind:', typeof ts.ModuleKind);
console.log('sample keys:', Object.keys(ts).slice(0, 12));
