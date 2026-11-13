// =====================================================================
// S6P 词典笔 —— 设备端 amr 移植工具
// 移植逻辑核心（纯 ES5，运行在设备 QuickJS 2020-07-05）
//
// —— 设备能力（从 CVI .so 与真机字节码中确认，非猜测）——
//   $falcon.shell.exec / execAsync(cmd)        执行命令
//   unzip                                      解包（官方文件管理器在用）
//   dd / base64 / cat / wc / find / mkdir / rm  基础工具
//   bridge.Files.listFiles / readFile / write / fsAction
//   ❌ 没有 zip 命令 → 重打包由 zip_writer.js 用纯 JS 生成
//   ❌ 没有 md5sum   → MD5 由 zip_writer.js 用纯 JS 计算
// =====================================================================

var SO_KEY = 'libs/libjsapi_bridge.so';
var WORK_ROOT = '/userdisk/cvi_port';
var SCAN_DIR = '/userdisk';
var OUT_DIR = '/userdisk/cvi_port/output';

// ---------------------------------------------------------------- shell

function normalizeShellResult(res) {
  var out = { code: 0, stdout: '', stderr: '', ok: true };
  if (res === null || res === undefined) return out;
  if (typeof res === 'string') { out.stdout = res; return out; }
  if (typeof res.code === 'number') {
    out.code = res.code;
    out.ok = res.code === 0;
  }
  if (typeof res.output === 'string') out.stdout = res.output;
  else if (typeof res.stdout === 'string') out.stdout = res.stdout;
  else if (typeof res.data === 'string') out.stdout = res.data;
  if (typeof res.stderr === 'string') out.stderr = res.stderr;
  return out;
}

var SHELL_TIMEOUT = 120000;

function sh(cmd) {
  return new Promise(function (resolve) {
    var settled = false;
    function finish(r) {
      if (settled) return;
      settled = true;
      resolve(r);
    }
    try {
      if ($falcon && $falcon.shell && $falcon.shell.execAsync) {
        $falcon.shell.execAsync(cmd).then(function (res) {
          finish(normalizeShellResult(res));
        }).catch(function (e) {
          finish({ code: -1, stdout: '', stderr: String(e), ok: false });
        });
        setTimeout(function () {
          finish({ code: -2, stdout: '', stderr: 'timeout', ok: false });
        }, SHELL_TIMEOUT);
        return;
      }
    } catch (e) { }
    try {
      finish(normalizeShellResult($falcon.shell.exec(cmd)));
    } catch (e2) {
      finish({ code: -1, stdout: '', stderr: String(e2), ok: false });
    }
  });
}

function shq(s) {
  return "'" + String(s).replace(/'/g, "'\\''") + "'";
}

// ---------------------------------------------------------------- Files 模块

function filesApi() {
  if (typeof bridge !== 'undefined' && bridge && bridge.Files) return bridge.Files;
  return null;
}

// 写文本文件：Files.write → fsAction → base64 兜底
function writeTextFile(path, text) {
  var F = filesApi();
  if (F) {
    if (typeof F.write === 'function') {
      try {
        F.write(path, text);
        return Promise.resolve({ code: 0 });
      } catch (e) { }
    }
    if (typeof F.fsAction === 'function') {
      try {
        F.fsAction({ cmd: 'write', path: path, content: text });
        return Promise.resolve({ code: 0 });
      } catch (e2) { }
    }
  }
  var b64 = b64Encode(utf8Bytes(text));
  return sh('printf %s ' + shq(b64) + ' | base64 -d > ' + shq(path));
}

function readTextFile(path) {
  var F = filesApi();
  if (F && typeof F.readFile === 'function') {
    try {
      var r = F.readFile(path);
      if (r !== null && r !== undefined) return Promise.resolve(String(r));
    } catch (e) { }
  }
  return sh('cat ' + shq(path)).then(function (r) { return String(r.stdout || ''); });
}

// ---------------------------------------------------------------- utils

function formatSize(bytes) {
  var n = Number(bytes) || 0;
  if (n < 1024) return n + ' B';
  if (n < 1024 * 1024) return (n / 1024).toFixed(1) + ' KB';
  return (n / 1024 / 1024).toFixed(2) + ' MB';
}

function baseName(p) {
  var parts = String(p).split('/');
  return parts[parts.length - 1];
}

function stripAmr(name) {
  var i = name.lastIndexOf('.amr');
  return i > 0 ? name.substring(0, i) : name;
}

// 从已知校验值中剔除需要重算的条目
function filterKnown(known, exclude) {
  var out = {};
  if (!known) return out;
  var keys = Object.keys(known);
  for (var i = 0; i < keys.length; i++) {
    var k = keys[i];
    var skip = false;
    for (var j = 0; j < exclude.length; j++) {
      if (k === exclude[j]) { skip = true; break; }
    }
    if (!skip) out[k] = known[k];
  }
  return out;
}

function fileSize(path) {
  return sh('wc -c < ' + shq(path) + ' 2>/dev/null').then(function (r) {
    var n = parseInt(String(r.stdout).trim(), 10);
    return isNaN(n) ? 0 : n;
  });
}

function pathExists(path) {
  return sh('test -e ' + shq(path) + ' && echo Y || echo N').then(function (r) {
    return String(r.stdout).indexOf('Y') >= 0;
  });
}

function rmrf(path) {
  return sh('rm -rf ' + shq(path));
}

function mkdirp(path) {
  return sh('mkdir -p ' + shq(path));
}

// 读 ELF 头判断位数：EI_CLASS 位于第 5 字节（1=32bit 2=64bit）
function elfClass(path) {
  return sh('dd if=' + shq(path) + ' bs=1 count=20 2>/dev/null | od -An -tx1')
    .then(function (r) {
      var hex = String(r.stdout).replace(/[^0-9a-fA-F]/g, '');
      if (hex.length < 20) return { elf: false, bits: 0 };
      if (hex.substring(0, 8).toLowerCase() !== '7f454c46') return { elf: false, bits: 0 };
      var cls = parseInt(hex.substring(8, 10), 16);
      return { elf: true, bits: cls === 1 ? 32 : (cls === 2 ? 64 : 0) };
    });
}

// ---------------------------------------------------------------- 扫描

function scanAmrFiles(dir) {
  return sh('find ' + shq(dir) + ' -maxdepth 3 -name "*.amr" -type f 2>/dev/null')
    .then(function (r) {
      var lines = String(r.stdout || '').split('\n');
      var arr = [];
      for (var i = 0; i < lines.length; i++) {
        var p = lines[i].trim();
        if (!p || p.indexOf('.amr') < 0) continue;
        if (p.indexOf(WORK_ROOT) === 0) continue;
        arr.push({ path: p, name: baseName(p), size: 0, sizeStr: '' });
      }
      return arr;
    })
    .then(function (arr) {
      return Promise.all(arr.map(function (f) {
        return fileSize(f.path).then(function (sz) {
          f.size = sz;
          f.sizeStr = formatSize(sz);
          return f;
        });
      }));
    })
    .then(function (list) {
      list.sort(function (a, b) {
        if (a.name === b.name) return 0;
        return a.name < b.name ? -1 : 1;
      });
      return list;
    });
}

// ---------------------------------------------------------------- 体检

function analyzeAmr(amrPath, onLog) {
  var log = onLog || function () { };
  var info = {
    path: amrPath,
    name: baseName(amrPath),
    size: 0, sizeStr: '',
    appName: '', appid: '', version: '',
    certCount: 0,
    soSize: 0, soBits: 0,
    soFiles: [],
    zipOk: false,
    canPort: false,
    reason: '',
    manifest: null
  };

  return fileSize(amrPath)
    .then(function (sz) {
      info.size = sz;
      info.sizeStr = formatSize(sz);
      return sh('unzip -t ' + shq(amrPath) + ' >/dev/null 2>&1 && echo OK || echo BAD');
    })
    .then(function (r) {
      info.zipOk = String(r.stdout).indexOf('OK') >= 0;
      log('ZIP 完整: ' + (info.zipOk ? '是' : '否（截断，将自动跳过损坏项）'));
      return sh('unzip -p ' + shq(amrPath) + ' manifest.json 2>/dev/null');
    })
    .then(function (r) {
      var txt = String(r.stdout || '');
      if (!txt || txt.indexOf('{') < 0) {
        throw new Error('读不到 manifest.json，可能不是有效的 amr 包');
      }
      if (txt.charCodeAt(0) === 0xFEFF) txt = txt.substring(1);
      var m = JSON.parse(txt);
      info.manifest = m;
      info.appName = m.appName || '';
      info.appid = m.appid || '';
      info.version = m.version || '';
      info.certCount = m.cert ? Object.keys(m.cert).length : 0;
      log('应用: ' + (info.appName || '?') + '  v' + (info.version || '?'));
      return sh('unzip -l ' + shq(amrPath) + ' 2>/dev/null');
    })
    .then(function (r) {
      var lines = String(r.stdout || '').split('\n');
      for (var i = 0; i < lines.length; i++) {
        var parts = lines[i].trim().split(/\s+/);
        var last = parts[parts.length - 1];
        if (last && last.indexOf('/') > 0 && /\.so$/.test(last)) {
          info.soFiles.push(last);
        }
      }

      var hasBridge = false;
      for (var j = 0; j < info.soFiles.length; j++) {
        if (info.soFiles[j] === SO_KEY) hasBridge = true;
      }
      if (info.soFiles.length === 0) {
        info.reason = '包内没有原生库，无需移植';
        return info;
      }
      if (!hasBridge) {
        info.reason = '非标准原生库: ' + info.soFiles[0];
        return info;
      }

      var probe = WORK_ROOT + '/_probe.so';
      return mkdirp(WORK_ROOT)
        .then(function () {
          return sh('unzip -p ' + shq(amrPath) + ' ' + shq(SO_KEY) + ' > ' + shq(probe) + ' 2>/dev/null');
        })
        .then(function () { return fileSize(probe); })
        .then(function (sz) {
          info.soSize = sz;
          return elfClass(probe);
        })
        .then(function (e) {
          info.soBits = e.bits;
          return rmrf(probe);
        })
        .then(function () {
          log('原生库: ' + formatSize(info.soSize) + '  ' + (info.soBits || '?') + '-bit');
          if (info.soBits === 32) {
            info.reason = '已是 CVI (32-bit)，无需移植';
          } else if (info.soBits === 64) {
            if (info.soFiles.length > 1) {
              info.reason = '含 ' + info.soFiles.length + ' 个原生库，需人工确认';
            } else {
              info.canPort = true;
              info.reason = '可移植：X7P (64-bit) → CVI (32-bit)';
            }
          } else {
            info.reason = '无法识别原生库架构';
          }
          return info;
        });
    });
}

// ---------------------------------------------------------------- 移植

function portAmr(amrPath, cviSoPath, hooks) {
  var onProgress = (hooks && hooks.onProgress) || function () { };
  var onLog = (hooks && hooks.onLog) || function () { };

  var tmpDir = WORK_ROOT + '/port_tmp';
  var ctx = {
    outPath: '',
    outName: '',
    cviSize: 0,
    cviMd5: '',
    removed: []
  };

  function step(pct, msg) { onProgress(pct, msg); onLog(msg); }

  return Promise.resolve()
    .then(function () {
      step(4, '检查 CVI 原生库');
      return pathExists(cviSoPath);
    })
    .then(function (exists) {
      if (!exists) {
        throw new Error('找不到 CVI 库：' + cviSoPath);
      }
      return fileSize(cviSoPath);
    })
    .then(function (sz) {
      ctx.cviSize = sz;
      return elfClass(cviSoPath);
    })
    .then(function (e) {
      if (!e.elf) throw new Error('CVI 库不是 ELF 文件');
      if (e.bits !== 32) throw new Error('CVI 库是 ' + e.bits + '-bit，需要 32-bit ARM');
      onLog('CVI 库: ' + formatSize(ctx.cviSize));
      step(10, '计算 CVI 库校验值');
      return hashFile(cviSoPath);
    })
    .then(function (h) {
      ctx.cviMd5 = h.md5;
      onLog('库 md5: ' + h.md5);

      step(18, '解包原包');
      return rmrf(tmpDir);
    })
    .then(function () { return mkdirp(tmpDir); })
    .then(function () {
      return sh('cd ' + shq(tmpDir) + ' && unzip -o ' + shq(amrPath) + ' >/dev/null 2>&1');
    })
    .then(function (r) {
      if (r.code !== 0) {
        onLog('提示: unzip 退出码 ' + r.code + '（截断包属正常，继续）');
      }
      step(30, '读取 manifest');
      return readTextFile(tmpDir + '/manifest.json');
    })
    .then(function (txt) {
      if (!txt || txt.indexOf('{') < 0) throw new Error('解包后没有 manifest.json');
      if (txt.charCodeAt(0) === 0xFEFF) txt = txt.substring(1);
      return JSON.parse(txt);
    })
    .then(function (manifest) {
      step(38, '校验文件完整性');
      var cert = manifest.cert || {};
      var keys = Object.keys(cert);
      var removed = [];

      return keys.reduce(function (chain, fname) {
        return chain.then(function () {
          return fileSize(tmpDir + '/' + fname).then(function (sz) {
            var want = cert[fname] && cert[fname].size;
            if (!sz || (want && sz !== want)) {
              removed.push(fname);
              delete cert[fname];
            }
          });
        });
      }, Promise.resolve()).then(function () {
        manifest.cert = cert;
        ctx.removed = removed;
        if (removed.length) {
          onLog('移除 ' + removed.length + ' 个缺失/截断项');
          for (var i = 0; i < removed.length && i < 4; i++) onLog('  - ' + removed[i]);
        } else {
          onLog('全部 ' + keys.length + ' 个文件通过');
        }
        return manifest;
      });
    })
    .then(function (manifest) {
      step(52, '替换原生库');
      return mkdirp(tmpDir + '/libs')
        .then(function () { return rmrf(tmpDir + '/' + SO_KEY); })
        .then(function () {
          return sh('cp ' + shq(cviSoPath) + ' ' + shq(tmpDir + '/' + SO_KEY));
        })
        .then(function () { return fileSize(tmpDir + '/' + SO_KEY); })
        .then(function (sz) {
          if (sz !== ctx.cviSize) {
            throw new Error('复制后的库大小不符（' + sz + ' != ' + ctx.cviSize + '）');
          }
          manifest.cert[SO_KEY] = { size: ctx.cviSize, md5: ctx.cviMd5 };
          onLog('原生库已替换并校验');
          return manifest;
        });
    })
    .then(function (manifest) {
      step(60, '收集原包校验值');
      // 从 unzip -v 读出每个条目的 CRC，未改动文件免重复计算
      return sh('unzip -v ' + shq(amrPath) + ' 2>/dev/null').then(function (r) {
        var known = {};
        var lines = String(r.stdout || '').split('\n');
        for (var i = 0; i < lines.length; i++) {
          // 形如: "  app.js.bin   11093  2024-01-01 12:00  a7918faf  Defl:N 5116  54%"
          var m = lines[i].match(/^\s{1,2}(\S+)\s+(\d+)\s+.*?\s([0-9a-fA-F]{8})\s+/);
          if (m) {
            known[m[1]] = {
              size: parseInt(m[2], 10),
              crc: parseInt(m[3], 16) >>> 0
            };
          }
        }
        ctx.known = known;
        onLog('复用 ' + Object.keys(known).length + ' 个已知校验值');
        return manifest;
      });
    })
    .then(function (manifest) {
      step(66, '更新 manifest.json');
      var json = JSON.stringify(manifest, null, 2);
      return writeTextFile(tmpDir + '/manifest.json', json)
        .then(function () { return readTextFile(tmpDir + '/manifest.json'); })
        .then(function (back) {
          var t = String(back || '');
          if (t.charCodeAt(0) === 0xFEFF) t = t.substring(1);
          var parsed;
          try {
            parsed = JSON.parse(t);
          } catch (e) {
            throw new Error('manifest.json 写回后不是合法 JSON');
          }
          var n = parsed.cert ? Object.keys(parsed.cert).length : 0;
          onLog('manifest 已写入，cert=' + n + ' 项');
        });
    })
    .then(function () {
      step(76, '生成 amr（纯 JS 打包）');
      ctx.outName = stripAmr(baseName(amrPath)) + '_cvi.amr';
      ctx.outPath = OUT_DIR + '/' + ctx.outName;
      return mkdirp(OUT_DIR);
    })
    .then(function () {
      return rmrf(ctx.outPath);
    })
    .then(function () {
      return packZip(tmpDir, ctx.outPath, {
        // .so 与 manifest 已被我们改写，不能用旧 CRC，必须重算
        known: filterKnown(ctx.known, [SO_KEY, 'manifest.json']),
        onProgress: function (done, total, name, pct) {
          var base = 76;
          var span = 18;
          var ratio = total ? (done + (pct || 0)) / total : 0;
          var pctOut = base + Math.min(span, Math.floor(ratio * span));
          onProgress(pctOut, '打包 ' + done + '/' + total);
        }
      });
    })
    .then(function (entries) {
      step(95, '验证输出');
      ctx.entries = entries.length;
      return fileSize(ctx.outPath);
    })
    .then(function (sz) {
      if (!sz) throw new Error('输出文件为空');
      ctx.outSize = sz;
      return sh('unzip -t ' + shq(ctx.outPath) + ' >/dev/null 2>&1 && echo OK || echo BAD');
    })
    .then(function (r) {
      if (String(r.stdout).indexOf('OK') < 0) {
        throw new Error('生成的 amr 未通过 unzip -t 校验');
      }
      onLog('包结构校验通过（' + ctx.entries + ' 项）');
      return sh('unzip -p ' + shq(ctx.outPath) + ' ' + shq(SO_KEY) + ' 2>/dev/null | wc -c');
    })
    .then(function (r) {
      var n = parseInt(String(r.stdout).trim(), 10);
      if (n !== ctx.cviSize) {
        throw new Error('输出包内 .so 大小不符（' + n + ' != ' + ctx.cviSize + '）');
      }
      onLog('输出包内 .so 校验通过');
      step(100, '完成');
      return rmrf(tmpDir).then(function () {
        return {
          outputPath: ctx.outPath,
          outputName: ctx.outName,
          outputSize: ctx.outSize,
          outputSizeStr: formatSize(ctx.outSize),
          entries: ctx.entries,
          removed: ctx.removed
        };
      });
    });
}
