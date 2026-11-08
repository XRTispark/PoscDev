// 探针 v3：验证三种 App 导出方式，找出框架认的那个
function log(m) {
  try { console.warn('[BR3] ' + m); } catch (e) {}
}

log('v3 start, $falcon=' + (typeof $falcon));

function App() {
  try { $falcon.App.call(this); } catch (e) { log('super err ' + e); }
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function (o) {
  log('*** onLaunch CALLED ***');
  try { $falcon.App.prototype.onLaunch.call(this, o); } catch (e) {}
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

// 方式 1: 全局 __AppClazz（框架 atom 里明确出现）
try {
  globalThis.__AppClazz = App;
  log('set globalThis.__AppClazz');
} catch (e) { log('g1 err ' + e); }

// 方式 2: $falcon.$app / $meta
try {
  $falcon.__AppClazz = App;
  log('set $falcon.__AppClazz');
} catch (e) { log('g2 err ' + e); }

// 方式 3: 挂到 $falcon 上假设的 $app
try {
  if ($falcon.$meta) {
    $falcon.$meta.app = App;
    log('set $meta.app');
  } else {
    log('no $meta');
  }
} catch (e) { log('g3 err ' + e); }

log('typeof __AppClazz=' + typeof __AppClazz);

export default App;
export { App };
