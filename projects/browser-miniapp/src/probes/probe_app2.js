// 探针 v2：探测框架全局与 $_appInfo 结构，并尝试多种导出方式
function log(msg) {
  try {
    if (typeof console !== 'undefined' && console.warn) console.warn('[BR2] ' + msg);
  } catch (e) {}
}

function dump(obj, name, depth) {
  depth = depth || 0;
  if (depth > 1) return '{...}';
  try {
    if (obj === null || typeof obj !== 'object') return String(obj);
    var out = [];
    var n = 0;
    for (var k in obj) {
      n++;
      if (n > 25) { out.push('...'); break; }
      var v;
      try { v = obj[k]; } catch (e) { v = '<err>'; }
      var t = typeof v;
      if (t === 'object' && v !== null) {
        out.push(k + ':obj');
      } else if (t === 'function') {
        out.push(k + ':fn');
      } else {
        out.push(k + ':' + String(v).substring(0, 30));
      }
    }
    return name + '{' + out.join(', ') + '}';
  } catch (e) {
    return name + '<err ' + e + '>';
  }
}

log('v2 start');

try {
  log(dump($falcon.$_appInfo, '$_appInfo'));
} catch (e) { log('appInfo err ' + e); }

try {
  log('jsapi keys: ' + dump($falcon.jsapi, 'jsapi'));
} catch (e) { log('jsapi err ' + e); }

try {
  var mk = [];
  for (var k in $falcon._modules) mk.push(k);
  log('_modules(' + mk.length + '): ' + mk.join(','));
} catch (e) { log('modules err ' + e); }

// 检查框架期望的全局名
['__AppClazz', '__loadModuleDefault', '__loadPage', '__appInfo', 'App',
 'useDefaultBasePageClass', 'launchApp', 'Page'].forEach(function (n) {
  try {
    log('typeof ' + n + ' = ' + typeof eval(n));
  } catch (e) {
    log('typeof ' + n + ' = <not defined>');
  }
});

function App() {
  log('App ctor called, this=' + (this ? 'obj' : 'undef'));
  try { $falcon.App.call(this); } catch (e) { log('super err ' + e); }
}
try {
  App.prototype = Object.create($falcon.App.prototype);
  App.prototype.constructor = App;
} catch (e) { log('proto err ' + e); }

App.prototype.onLaunch = function (o) {
  log('*** onLaunch CALLED ***');
  try { $falcon.App.prototype.onLaunch.call(this, o); } catch (e) { log('super onLaunch ' + e); }
};
App.prototype.onDestroy = function () { log('onDestroy'); };
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };

// 多种导出方式全放上，看框架认哪个
log('exporting: default + named App + __AppClazz');

try {
  globalThis.__AppClazz = App;
  globalThis.App = App;
  log('globals set');
} catch (e) { log('global set err ' + e); }

export default App;
export { App };
