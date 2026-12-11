// =====================================================================
// port_core.js —— amr 移植逻辑
// ---------------------------------------------------------------------
// 全部设备能力来自 runtime.js（那里用 -M bridge 拿到原生模块）。
//
// 移植策略（v5，性能优先）
// ------------------------
// 设备没有 zip，逐文件重压实在太慢（164 文件 > 180s，会超时中断）。
// 因此改为「**中央目录重打包**」：
//   1. 解析原 amr 的中央目录，拿到每个条目的 offset/CRC/size
//   2. 未改动条目：dd 原样搬运，CRC 全部沿用 —— 零计算
//   3. 只重写两个条目：libs/libjsapi_bridge.so（换 CVI 库）和 manifest.json
//   4. 重写中央目录 + EOCD，偏移用实际写入位置
// 这样只需搬运 6MB 数据 + 算一次 manifest 的 CRC，几秒完成。
// =====================================================================

import {
  sh, shq, fileSize, pathExists, rmrf, mkdirp, fileMd5, elfClass,
  formatSize, baseName, stripAmr
} from './runtime.js';

import { repackZip, readCentralDirectory, crc32Bytes, utf8Bytes, hashFile }
  from './zip-writer.js';
import { resolveCviLib } from './libs.js';

export var SO_KEY = 'libs/libjsapi_bridge.so';
export var WORK_ROOT = '/userdisk/cvi_port';
export var SCAN_DIR = '/userdisk';
export var OUT_DIR = '/userdisk/cvi_port/output';

// ---------------------------------------------------------------- 扫描

export function scanAmrFiles(dir) {
  // 性能说明（设备实测）：
  //   find ... -exec wc -c {} \;   122 个文件要 24.7s（每文件起一个进程）
  //   find | wc -l                 0.1s
  // 所以先快速拿路径，再用一条 ls -l 批量取大小。
  return sh('find ' + shq(dir) + ' -maxdepth 3 -name "*.amr" -type f 2>/dev/null')
    .then(function (r) {
      var lines = String(r.stdout || '').split('\n');
      var paths = [];
      for (var i = 0; i < lines.length; i++) {
        var p = lines[i].trim();
        if (!p || p.indexOf('.amr') < 0) continue;
        if (p.indexOf(WORK_ROOT) === 0) continue;
        paths.push(p);
      }
      return paths;
    })
    .then(function (paths) {
      if (!paths.length) return [];
      var BATCH = 60;
      var sizes = {};
      var chain = Promise.resolve();
      for (var b = 0; b < paths.length; b += BATCH) {
        (function (batch) {
          chain = chain.then(function () {
            var quoted = batch.map(shq).join(' ');
            return sh('ls -l ' + quoted + ' 2>/dev/null').then(function (lr) {
              var out = String(lr.stdout || '').split('\n');
              for (var k = 0; k < out.length; k++) {
                var m = out[k].match(/^\S+\s+\d+\s+\S+\s+\S+\s+(\d+)\s+.+?\s(\/\S.*)$/);
                if (m) sizes[m[2]] = parseInt(m[1], 10);
              }
            });
          });
        })(paths.slice(b, b + BATCH));
      }
      return chain.then(function () {
        var arr = [];
        for (var i = 0; i < paths.length; i++) {
          var p = paths[i];
          var sz = sizes[p] || 0;
          arr.push({ path: p, name: baseName(p), size: sz, sizeStr: formatSize(sz) });
        }
        arr.sort(function (a, b2) {
          return a.name < b2.name ? -1 : (a.name > b2.name ? 1 : 0);
        });
        return arr;
      });
    });
}

// ---------------------------------------------------------------- 体检

export function analyzeAmr(amrPath, onLog) {
  var log = onLog || function () { };
  var info = {
    path: amrPath, name: baseName(amrPath),
    size: 0, sizeStr: '',
    appName: '', appid: '', version: '',
    certCount: 0, entryCount: 0,
    soSize: 0, soBits: 0,
    soFiles: [], zipOk: false,
    canPort: false, reason: '', manifest: null
  };

  return fileSize(amrPath)
    .then(function (sz) {
      info.size = sz;
      info.sizeStr = formatSize(sz);
      // 用中央目录解析判断 ZIP 是否可用（比 unzip -t 快得多）
      return readCentralDirectory(amrPath).then(function (cd) {
        info.zipOk = true;
        info.entryCount = cd.entries.length;
        return cd;
      }).catch(function (e) {
        info.zipOk = false;
        onLog('ZIP 解析失败: ' + (e && e.message ? e.message : e));
        return null;
      });
    })
    .then(function (cd) {
      if (!info.zipOk) {
        info.reason = 'ZIP 结构损坏，无法移植';
        return info;
      }
      onLog('ZIP 完整: 是（' + info.entryCount + ' 条目）');
      // 从中央目录直接找 manifest 和 so
      var manifestEntry = null, soEntry = null;
      for (var i = 0; i < cd.entries.length; i++) {
        var e = cd.entries[i];
        if (e.name === 'manifest.json') manifestEntry = e;
        if (e.name === SO_KEY) soEntry = e;
      }
      info.soFiles = cd.entries.filter(function (e) {
        return /\.so$/.test(e.name) && e.name.indexOf('/') > 0;
      }).map(function (e) { return e.name; });

      if (!soEntry) {
        info.reason = info.soFiles.length
          ? ('非标准原生库: ' + info.soFiles[0])
          : '包内没有原生库，无需移植';
        return info;
      }
      if (!manifestEntry) {
        info.reason = '包内没有 manifest.json';
        return info;
      }

      // 读 manifest
      return sh('unzip -p ' + shq(amrPath) + ' manifest.json 2>/dev/null')
        .then(function (r) {
          var txt = String(r.stdout || '');
          if (!txt || txt.indexOf('{') < 0) throw new Error('读不到 manifest.json');
          if (txt.charCodeAt(0) === 0xFEFF) txt = txt.substring(1);
          var m = JSON.parse(txt);
          info.manifest = m;
          info.appName = m.appName || '';
          info.appid = m.appid || '';
          info.version = m.version || '';
          info.certCount = m.cert ? Object.keys(m.cert).length : 0;
          log('应用: ' + (info.appName || '?') + '  v' + (info.version || '?') +
            '  appid=' + (info.appid || '?'));

          // 解出 .so 判断架构
          info.soSize = soEntry.usize;
          var probe = WORK_ROOT + '/_probe.so';
          return mkdirp(WORK_ROOT)
            .then(function () {
              return sh('unzip -p ' + shq(amrPath) + ' ' + shq(SO_KEY) +
                ' > ' + shq(probe) + ' 2>/dev/null');
            })
            .then(function () { return elfClass(probe); })
            .then(function (e2) {
              info.soBits = e2.bits;
              return rmrf(probe);
            })
            .then(function () {
              log('原生库: ' + formatSize(info.soSize) + '  ' +
                (info.soBits || '?') + '-bit');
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
    });
}

// ---------------------------------------------------------------- 预置 CRC

var CVI_LIB_TABLE = (typeof __CVI_LIB_TABLE__ !== 'undefined') ? __CVI_LIB_TABLE__ : {};

export function lookupPrecomputed(md5) {
  for (var k in CVI_LIB_TABLE) {
    if (CVI_LIB_TABLE[k] && CVI_LIB_TABLE[k].md5 === md5) return CVI_LIB_TABLE[k];
  }
  return null;
}

// ---------------------------------------------------------------- 移植

export function portAmr(amrPath, cviSoPath, hooks) {
  var onProgress = (hooks && hooks.onProgress) || function () { };
  var onLog = (hooks && hooks.onLog) || function () { };
  var ctx = { outName: '', outPath: '', cviPath: '', cviSize: 0, cviMd5: '', cviCrc: 0, outSize: 0 };

  function step(pct, msg) { onProgress(pct, msg); onLog(msg); }

  return Promise.resolve()
    .then(function () {
      step(5, '解析原包');
      return sh('unzip -p ' + shq(amrPath) + ' manifest.json 2>/dev/null');
    })
    .then(function (r) {
      var txt = String(r.stdout || '');
      if (!txt || txt.indexOf('{') < 0) throw new Error('读不到 manifest.json');
      if (txt.charCodeAt(0) === 0xFEFF) txt = txt.substring(1);
      return JSON.parse(txt);
    })
    .then(function (manifest) {
      step(15, '定位 CVI 原生库');
      // 从原包 manifest 拿到 appid，用于优先找本包的库
      var appid = (manifest && manifest.appid) || '';
      return resolveCviLib(appid, onLog).then(function (lib) {
        if (!lib) throw new Error('设备上找不到已知的 CVI 库（需要 9477652 B 的 32-bit ARM 库）');
        onLog('使用库: ' + lib.kind);
        onLog('  路径: ' + lib.path);
        onLog('  md5 : ' + lib.md5);
        onLog('  CRC : 0x' + lib.crc32.toString(16) + '（固定已知，免计算）');
        ctx.cviPath = lib.path;
        ctx.cviSize = lib.size;
        ctx.cviMd5 = lib.md5;
        ctx.cviCrc = lib.crc32;
        return manifest;
      });
    })
    .then(function (manifest) {
      step(50, '更新 manifest');
      var cert = manifest.cert || {};
      cert[SO_KEY] = { size: ctx.cviSize, md5: ctx.cviMd5 };
      manifest.cert = cert;
      var json = JSON.stringify(manifest, null, 2);
      var bytes = utf8Bytes(json);
      var crc = crc32Bytes(bytes);
      onLog('manifest 新 CRC: 0x' + crc.toString(16) +
        ' cert=' + Object.keys(cert).length + ' 项');
      ctx.manifestReplace = { data: bytes, crc: crc, usize: bytes.length };

      step(60, '生成输出路径');
      ctx.outName = stripAmr(baseName(amrPath)) + '_cvi.amr';
      ctx.outPath = OUT_DIR + '/' + ctx.outName;
      return mkdirp(OUT_DIR);
    })
    .then(function () {
      step(65, '重打包（原样搬运未改动条目）');
      var replace = {};
      replace['manifest.json'] = ctx.manifestReplace;
      replace[SO_KEY] = {
        srcPath: ctx.cviPath,
        crc: ctx.cviCrc,
        usize: ctx.cviSize
      };
      return repackZip(amrPath, ctx.outPath, replace, {
        onProgress: function (done, total, name) {
          var pct = 65 + Math.floor((done / Math.max(total, 1)) * 30);
          onProgress(pct, '打包 ' + done + '/' + total);
        }
      });
    })
    .then(function (res) {
      step(97, '验证输出');
      onLog('重打包完成: ' + res.entries + ' 条目');
      return fileSize(ctx.outPath);
    })
    .then(function (sz) {
      if (!sz) throw new Error('输出文件为空');
      ctx.outSize = sz;
      // 用中央目录自校验（比 unzip -t 快得多，且能定位问题）
      return readCentralDirectory(ctx.outPath).then(function (cd) {
        if (cd.entries.length === 0) throw new Error('输出包没有条目');
        onLog('结构校验通过: ' + cd.entries.length + ' 条目');
        // 确认 .so 条目存在且大小正确
        var found = false;
        for (var i = 0; i < cd.entries.length; i++) {
          if (cd.entries[i].name === SO_KEY) {
            if (cd.entries[i].usize !== ctx.cviSize) {
              throw new Error('输出 .so 大小不符（' + cd.entries[i].usize +
                ' != ' + ctx.cviSize + '）');
            }
            found = true;
            break;
          }
        }
        if (!found) throw new Error('输出包缺少 ' + SO_KEY);
        onLog('输出包内 .so 校验通过');
      });
    })
    .then(function () {
      step(100, '完成');
      return {
        outputPath: ctx.outPath,
        outputName: ctx.outName,
        outputSize: ctx.outSize,
        outputSizeStr: formatSize(ctx.outSize),
        entries: 0,
        removed: []
      };
    });
}
