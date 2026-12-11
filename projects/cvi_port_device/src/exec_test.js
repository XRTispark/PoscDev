// =====================================================================
// exec_test.js —— 探针：确认 bridge.Shell.execAsync 的行为细节
// 单独一个模块，挂进包里，启动后立即跑，把每种调用的结果都打出来
// =====================================================================

import bridge from 'bridge';

var G = (typeof globalThis !== 'undefined') ? globalThis : this;

function out(s) { console.warn('[E] ' + s); }

out('=== execAsync 行为探测 ===');
out('bridge=' + (typeof bridge));
out('Shell=' + (bridge && typeof bridge.Shell));
out('execAsync=' + (bridge && bridge.Shell && typeof bridge.Shell.execAsync));
out('exec=' + (bridge && bridge.Shell && typeof bridge.Shell.exec));

// 测试1：最简单命令，回调式
function test1() {
  return new Promise(function (resolve) {
    out('T1 发起: echo hello');
    var timer = setTimeout(function () {
      out('T1 超时 5s 无回调');
      resolve();
    }, 5000);
    try {
      var ret = bridge.Shell.execAsync('echo hello');
      out('T1 返回值类型: ' + typeof ret + (ret && ret.then ? ' (thenable)' : ''));
      if (ret && ret.then) {
        ret.then(function (r) {
          clearTimeout(timer);
          out('T1 then: ' + JSON.stringify(r));
          resolve();
        }, function (e) {
          clearTimeout(timer);
          out('T1 reject: ' + e);
          resolve();
        });
      } else {
        clearTimeout(timer);
        out('T1 非 thenable，直接返回: ' + JSON.stringify(ret));
        resolve();
      }
    } catch (e) {
      clearTimeout(timer);
      out('T1 throw: ' + e);
      resolve();
    }
  });
}

// 测试2：第二个参数是回调函数？
function test2() {
  return new Promise(function (resolve) {
    out('T2 发起: echo cb + 回调参数');
    var timer = setTimeout(function () {
      out('T2 超时 5s');
      resolve();
    }, 5000);
    try {
      bridge.Shell.execAsync('echo cb', function (r) {
        clearTimeout(timer);
        out('T2 回调: ' + JSON.stringify(r));
        resolve();
      });
    } catch (e) {
      clearTimeout(timer);
      out('T2 throw: ' + e);
      resolve();
    }
  });
}

// 测试3：带统计的命令（find | wc -l）
function test3() {
  return new Promise(function (resolve) {
    out('T3 发起: find | wc -l');
    var timer = setTimeout(function () {
      out('T3 超时 15s');
      resolve();
    }, 15000);
    try {
      var ret = bridge.Shell.execAsync("find /userdisk -maxdepth 2 -name '*.amr' 2>/dev/null | wc -l");
      if (ret && ret.then) {
        ret.then(function (r) {
          clearTimeout(timer);
          out('T3 then: ' + JSON.stringify(r));
          resolve();
        }, function (e) {
          clearTimeout(timer);
          out('T3 reject: ' + e);
          resolve();
        });
      } else {
        clearTimeout(timer);
        out('T3 同步返回: ' + JSON.stringify(ret));
        resolve();
      }
    } catch (e) {
      clearTimeout(timer);
      out('T3 throw: ' + e);
      resolve();
    }
  });
}

// 页面骨架，保证能被加载
var script = {
  name: 'index',
  data: function () { return { t: 'exec test' }; },
  mounted: function () {
    out('mounted');
    test1().then(test2).then(test3).then(function () {
      out('=== 探测结束 ===');
    });
  },
  render: function () {
    var _vm = this;
    var _h = _vm.$createElement;
    var _c = _vm._self._c || _h;
    return _c('div', { staticClass: ['r'] }, [
      _c('text', { staticClass: ['t'] }, [_vm._v(_vm.t)])
    ]);
  }
};
script.staticRenderFns = [];
script._compiled = true;
script._scopeId = 'data-v-e';
script.themes = {};
script.style = { r: { width: '960px', height: '400px' }, t: { color: '#fff' } };
script.__file = 'pages/index/index.vue';

var C = script;

var BP = G.__BasePage || (typeof $falcon !== 'undefined' ? $falcon.__BasePage : null);
if (!BP) {
  out('FATAL: no BasePage');
}

class PageIndex extends BP {
  constructor() { super(); }
  onLoad(o) { super.onLoad(o); this.setRootComponent(C); }
}
export { PageIndex as default };
