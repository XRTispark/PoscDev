const fs = require('fs');
const path = require('path');
const compiler = require('vue-template-compiler');

const vuePath = path.join(__dirname, 'src', 'pages', 'index', 'index.vue');
const vueContent = fs.readFileSync(vuePath, 'utf-8');

const parsed = compiler.parseComponent(vueContent);

const template = parsed.template ? parsed.template.content : '';
const script = parsed.script ? parsed.script.content : '';
const style = parsed.styles.map(s => s.content).join('\n');

const compiled = compiler.compile(template);

if (compiled.errors && compiled.errors.length > 0) {
  console.error('Template errors:', compiled.errors);
  process.exit(1);
}

const render = compiled.render.replace(/\n/g, '\n  ');
const staticRenderFns = JSON.stringify(compiled.staticRenderFns);

const styleHash = require('crypto').createHash('md5').update(style).digest('hex').substring(0, 8);

let js = script;

// Convert ES6 method shorthand to ES5 function expressions
// Handles both no-arg: methodName() { and with-arg: methodName(params) {
js = js.replace(/^(\s+)(\w+)\(([^)]*)\)\s*\{/gm, function(match, indent, name, params) {
  var keywords = ['if', 'for', 'while', 'switch', 'catch', 'function', 'return', 'typeof', 'new', 'else', 'do'];
  if (keywords.indexOf(name) !== -1) return match;
  // Skip if params contain 'function' (it's a function call with callback, not method def)
  if (params.indexOf('function') !== -1) return match;
  return indent + name + ': function(' + params + ') {';
});

js = js.replace(
  'export default {',
  `var __indexComponent = {\n  _compiled: true,\n  _scopeId: 'data-v-${styleHash}',\n  staticRenderFns: ${staticRenderFns},\n  render: function() {\n    ${render}\n  },`
);

// Ensure file ends with semicolon
if (!js.trim().endsWith(';')) {
  js = js.trimEnd() + ';\n';
}

const outPath = path.join(__dirname, 'dist', 'index.compiled.js');
fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, js, 'utf-8');

const stylePath = path.join(__dirname, 'dist', 'index.compiled.css');
fs.writeFileSync(stylePath, style, 'utf-8');

console.log('Compiled: ' + outPath);
console.log('Render function length: ' + render.length);
console.log('Static render fns: ' + compiled.staticRenderFns.length);
