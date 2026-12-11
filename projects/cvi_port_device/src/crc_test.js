// =====================================================================
// crc_test.js —— 只测 CRC 计算耗时（1MB 分块）
// =====================================================================

import bridge from 'bridge';

var G = (typeof globalThis !== 'undefined') ? globalThis : this;

function out(s) { console.warn('[R] ' + s); }

var CHUNK = 1048576;
var B64C = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';

function b64Decode(str) {
  var outA = [];
  var clean = String(str).replace(/[^A-Za-z0-9+/]/g, '');
  var i;
  for (i = 0; i + 3 < clean.length; i += 4) {
    var n = (B64C.indexOf(clean[i]) << 18) | (B64C.indexOf(clean[i + 1]) << 12) |
      (B64C.indexOf(clean[i + 2]) << 6) | B64C.indexOf(clean[i + 3]);
    outA.push((n >> 16) & 0xFF, (n >> 8) & 0xFF, n & 0xFF);
  }
  var rest = clean.length - i;
  if (rest === 2) {
    var n2 = (B64C.indexOf(clean[i]) << 18) | (B64C.indexOf(clean[i + 1]) << 12);
    outA.push((n2 >> 16) & 0xFF);
  } else if (rest === 3) {
    var n3 = (B64C.indexOf(clean[i]) << 18) | (B64C.indexOf(clean[i + 1]) << 12) |
      (B64C.indexOf(clean[i + 2]) << 6);
    outA.push((n3 >> 16) & 0xFF, (n3 >> 8) & 0xFF);
  }
  return outA;
}

var CRC_TABLE = (function () {
  var t = [];
  for (var n = 0; n < 256; n++) {
    var c = n;
    for (var k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    t[n] = c >>> 0;
  }
  return t;
})();

function crc32Update(crc, bytes) {
  var c = crc;
  for (var i = 0; i < bytes.length; i++) {
    c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  }
  return c;
}

function sh(cmd) {
  return new Promise(function (resolve) {
    bridge.Shell.execAsync(cmd).then(function (r) {
      resolve((r && typeof r.output === 'string') ? r.output : '');
    }, function (e) { resolve(''); });
  });
}

function crcFile(path) {
  var t0 = Date.now();
  return sh('wc -c < ' + path).then(function (s) {
    var size = parseInt(String(s).trim(), 10) || 0;
    out('文件大小: ' + size + ' B (' + (Date.now() - t0) + 'ms)');
    var crc = 0xFFFFFFFF;
    var pos = 0;
    var chunks = 0;

    function next() {
      if (pos >= size) {
        crc = (crc ^ 0xFFFFFFFF) >>> 0;
        out('CRC 完成: 0x' + crc.toString(16) + '  ' + chunks + ' 块, 总耗时 ' + (Date.now() - t0) + 'ms');
        return Promise.resolve(crc);
      }
      var len = Math.min(CHUNK, size - pos);
      var t1 = Date.now();
      return sh('dd if=' + path + ' bs=' + len + ' skip=0 count=1 2>/dev/null | base64')
        .then(function (s2) {
          var bytes = b64Decode(s2);
          crc = crc32Update(crc, bytes);
          pos += len;
          chunks++;
          out('  块 ' + chunks + ': 取回 ' + bytes.length + ' B, dd+decode ' + (Date.now() - t1) + 'ms');
          return next();
        });
    }
    return next();
  });
}

var script = {
  name: 'index',
  data: function () { return { l: '...' }; },
  mounted: function () {
    var self = this;
    out('=== CRC 测试 ===');
    sh('ls -1 /userdisk/secondary/miniapp/data/mini_app/pkg/*/a/libs/cvi_port_source*.so 2>/dev/null')
      .then(function (s) {
        var lines = String(s).split('\n').filter(function (x) { return x.trim(); });
        if (!lines.length) { out('没找到库'); self.l = 'no lib'; return null; }
        var lib = lines[0].trim();
        out('库: ' + lib);
        return crcFile(lib);
      })
      .then(function () { self.l = 'done'; })
      .catch(function (e) { out('ERR ' + e); self.l = 'err'; });
  },
  render: function () {
    var _vm = this;
    var _h = _vm.$createElement;
    var _c = _vm._self._c || _h;
    return _c('div', { staticClass: ['r'] }, [
      _c('text', { staticClass: ['t'] }, [_vm._v('R ' + _vm.l)])
    ]);
  }
};
script.staticRenderFns = [];
script._compiled = true;
script._scopeId = 'data-v-r';
script.themes = {};
script.style = { r: { width: '960px', height: '400px' }, t: { color: '#fff' } };
script.__file = 'pages/index/index.vue';

var C = script;
var BP = G.__BasePage || (typeof $falcon !== 'undefined' ? $falcon.__BasePage : null);

class PageIndex extends BP {
  constructor() { super(); }
  onLoad(o) { super.onLoad(o); this.setRootComponent(C); }
}
export { PageIndex as default };
