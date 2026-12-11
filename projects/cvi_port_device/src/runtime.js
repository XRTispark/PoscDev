// =====================================================================
// runtime.js —— 设备能力层（唯一持有 bridge 的模块）
// ---------------------------------------------------------------------
// 关键：本模块必须用 qjsc 以 `-M bridge` 编译，才拿到原生模块。
// 依据（aiot-vue-cli/cli-libs/aiot-qjsc-tool/libs/qjsc.js）：
//     cfg.internal.forEach(item => { args.unshift(item); args.unshift('-M') })
// 产物原子表形如 ['runtime.js', 'bridge', ...]，与 loli 模块同构。
//
// 其它模块通过 import { sh, ... } from './runtime.js' 使用，
// 它们自己不需要 -M。
// =====================================================================

import bridge from 'bridge';

// ---------------------------------------------------------------- shell

function normalizeShellResult(res) {
  var out = { code: 0, stdout: '', stderr: '', ok: true };
  if (res === null || res === undefined) { out.ok = false; return out; }
  if (typeof res === 'string') { out.stdout = res; return out; }

  // 设备实测：成功执行也返回 code = -1（不是 0）
  //   {"code":-1,"output":"hello\n"}
  // 所以不能用 code 判成败，只看有没有 output 字段。
  if (typeof res.code === 'number') out.code = res.code;

  var body = null;
  if (typeof res.output === 'string') body = res.output;
  else if (typeof res.stdout === 'string') body = res.stdout;
  else if (typeof res.data === 'string') body = res.data;

  if (body !== null) {
    out.stdout = body;
    out.ok = true;
  } else {
    out.ok = false;
  }

  if (typeof res.stderr === 'string' && res.stderr) out.stderr = res.stderr;
  if (typeof res.error === 'string' && res.error) {
    out.stderr = out.stderr || res.error;
    out.ok = false;
  }
  return out;
}

var SHELL_TIMEOUT = 600000;   // 10 分钟：大文件 dd 搬运可能较慢

export function sh(cmd) {
  return new Promise(function (resolve) {
    var settled = false;
    function finish(r) {
      if (settled) return;
      settled = true;
      resolve(r);
    }

    if (!bridge || !bridge.Shell || typeof bridge.Shell.execAsync !== 'function') {
      finish({ code: -1, stdout: '', stderr: 'bridge.Shell 不可用', ok: false });
      return;
    }

    try {
      bridge.Shell.execAsync(cmd).then(function (res) {
        finish(normalizeShellResult(res));
      }, function (e) {
        finish({ code: -1, stdout: '', stderr: String(e), ok: false });
      });
      setTimeout(function () {
        finish({ code: -2, stdout: '', stderr: 'timeout', ok: false });
      }, SHELL_TIMEOUT);
    } catch (e) {
      finish({ code: -1, stdout: '', stderr: String(e), ok: false });
    }
  });
}

export function shellReady() {
  return !!(bridge && bridge.Shell && typeof bridge.Shell.execAsync === 'function');
}

export function bridgeInfo() {
  var ks = [];
  if (bridge) { for (var k in bridge) ks.push(k); }
  return { hasBridge: !!bridge, keys: ks };
}



// ---------------------------------------------------------------- 预置校验表
// 由 build.py 在编译前注入 var __CVI_LIB_TABLE__ = {...}
export var CVI_LIB_TABLE = (typeof __CVI_LIB_TABLE__ !== 'undefined') ? __CVI_LIB_TABLE__ : {};

// ---------------------------------------------------------------- 基础工具

export function shq(s) {
  return "'" + String(s).replace(/'/g, "'\\''") + "'";
}

export function fileSize(path) {
  return sh('wc -c < ' + shq(path) + ' 2>/dev/null').then(function (r) {
    var n = parseInt(String(r.stdout).trim(), 10);
    return isNaN(n) ? 0 : n;
  });
}

export function pathExists(path) {
  return sh('test -e ' + shq(path) + ' && echo Y || echo N').then(function (r) {
    return String(r.stdout).indexOf('Y') >= 0;
  });
}

export function rmrf(path) {
  return sh('rm -rf ' + shq(path));
}

export function mkdirp(path) {
  return sh('mkdir -p ' + shq(path));
}

export function fileMd5(path) {
  return sh('md5sum ' + shq(path) + ' 2>/dev/null').then(function (r) {
    var m = String(r.stdout || '').trim().split(/\s+/)[0];
    return /^[0-9a-f]{32}$/i.test(m) ? m.toLowerCase() : '';
  });
}

// 读 ELF 头判断位数：EI_CLASS 位于第 5 字节（1=32bit 2=64bit）
export function elfClass(path) {
  return sh('dd if=' + shq(path) + ' bs=1 count=20 2>/dev/null | od -An -tx1')
    .then(function (r) {
      var hex = String(r.stdout).replace(/[^0-9a-fA-F]/g, '');
      if (hex.length < 20) return { elf: false, bits: 0 };
      if (hex.substring(0, 8).toLowerCase() !== '7f454c46') return { elf: false, bits: 0 };
      var cls = parseInt(hex.substring(8, 10), 16);
      return { elf: true, bits: cls === 1 ? 32 : (cls === 2 ? 64 : 0) };
    });
}

export function formatSize(bytes) {
  var n = Number(bytes) || 0;
  if (n < 1024) return n + ' B';
  if (n < 1024 * 1024) return (n / 1024).toFixed(1) + ' KB';
  return (n / 1024 / 1024).toFixed(2) + ' MB';
}

export function baseName(p) {
  var parts = String(p).split('/');
  return parts[parts.length - 1];
}

export function stripAmr(name) {
  var i = name.lastIndexOf('.amr');
  return i > 0 ? name.substring(0, i) : name;
}
