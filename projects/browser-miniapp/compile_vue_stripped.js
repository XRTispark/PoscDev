/**
 * Compile Vue SFC to JS with `with` statement stripped.
 * The falcon-ui runtime expects render functions without `with(this)`.
 */
var compiler = require('vue-template-compiler');
var fs = require('fs');

var vuePath = 'e:/A CODING/LoliCVi/browser-miniapp/src/pages/index/index.vue';
var outPath = 'e:/A CODING/LoliCVi/browser-miniapp/dist/index.compiled.js';
var cssPath = 'e:/A CODING/LoliCVi/browser-miniapp/dist/index.compiled.css';

var sfc = fs.readFileSync(vuePath, 'utf-8');
var parsed = compiler.parseComponent(sfc);

var templateContent = parsed.template ? parsed.template.content : '';
var scriptContent = parsed.script ? parsed.script.content : '';
var styleContent = '';
if (parsed.styles && parsed.styles.length > 0) {
    styleContent = parsed.styles.map(function(s) { return s.content; }).join('\n');
}

var compiled = compiler.compile(templateContent);

// Strip the `with(this)` wrapper from the render function
// Original: with(this){return _c(...)}
// Stripped:  var _c=this._c,...; return _c(...);
var renderCode = compiled.render;

// Remove the outer "with(this){" and closing "}"
var withMatch = renderCode.match(/^with\(this\)\{(.+)\}$/);
if (withMatch) {
    var innerCode = withMatch[1];
    // The inner code uses variables from `this` scope:
    // - Vue helpers: _c, _v, _s, _l, _e
    // - Component data/methods: mode, currentUrl, pageContent, errorMsg,
    //   bookmarks, quickLinks, displayUrl, goHome, reload, visit, visitQuick

    renderCode = 'var _c=this._c,_v=this._v,_s=this._s,_l=this._l,_e=this._e,_m=this._m; ' +
        'var mode=this.mode,currentUrl=this.currentUrl,pageContent=this.pageContent,errorMsg=this.errorMsg; ' +
        'var bookmarks=this.bookmarks,quickLinks=this.quickLinks; ' +
        'var displayUrl=this.displayUrl,goHome=this.goHome,reload=this.reload; ' +
        'var visit=this.visit,visitQuick=this.visitQuick; ' +
        'return ' + innerCode;
}

// Build the output component
var output = scriptContent;

// Add _compiled and _withStripped flags
output = output.replace('export default {', 'export default {\n  _compiled: true,\n  _withStripped: true,\n  _scopeId: \'data-v-browser\',\n');

// Replace the render function
output = output.replace(/render\(\)\s*\{[\s\S]*?\}/, 'render() {\n    ' + renderCode + '\n  }');

// Set staticRenderFns to empty array
output = output.replace(/staticRenderFns\s*:\s*\[\]/, 'staticRenderFns: []');

// Write output
fs.mkdirSync('e:/A CODING/LoliCVi/browser-miniapp/dist', { recursive: true });
fs.writeFileSync(outPath, output, 'utf-8');
if (styleContent) {
    fs.writeFileSync(cssPath, styleContent, 'utf-8');
}

console.log('Vue compiled OK (with stripped)');
console.log('Output: ' + outPath);
console.log('Render function length: ' + renderCode.length);
console.log('Static render fns: ' + compiled.staticRenderFns.length);
