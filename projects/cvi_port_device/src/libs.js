// =====================================================================
// libs.js —— 定位设备上的 CVI 原生库
// ---------------------------------------------------------------------
// 关键事实（设备实测 2026-11-14）：
//   1. 安装器会**改写** so（9477652 -> 10366516 B），且改写带随机成分，
//      同一份库三次安装得到三个不同 md5 —— 所以不能用包内副本算 CRC。
//   2. 设备上**官方 CVI 包**（appid 8001768662037876）里的库是原始未改写的：
//         9477652 B, md5 0bc8ebefa1202e48df374217995d1a12, crc32 0xfd48d98c
//      这是移植时最好的源（内容稳定，CRC 可预置）。
//   3. 修复版（模块名 RimeIme->Spell，仅 7 字节不同）：
//         9477652 B, md5 55c1e593fa371ee4735d10facb917c56, crc32 0x44794a5f
//     新版 loli JS 需要 Spell，所以**优先用修复版**。
//
// 查找顺序：
//   a) 包内自带的 cvi_port_spell.so / cvi_port_source.so（构建时打入，但会被改写）
//   b) 设备上任意位置的 installed_cvi_spell.so
//   c) 官方 CVI 包的原始库（可再打补丁转成 Spell）
// =====================================================================

import { sh, shq, fileSize } from './runtime.js';

var PKG_ROOT = '/userdisk/secondary/miniapp/data/mini_app/pkg';

// 已知库的固定指纹（用于跳过 CRC 计算）
export var KNOWN_LIBS = {
  '0bc8ebefa1202e48df374217995d1a12': {
    size: 9477652, crc32: 0xfd48d98c, kind: 'CVI 原版（RimeIme）'
  },
  '55c1e593fa371ee4735d10facb917c56': {
    size: 9477652, crc32: 0x44794a5f, kind: 'CVI 修复版（Spell）'
  }
};

export function lookupKnownLib(md5) {
  return KNOWN_LIBS[md5] || null;
}

// 按文件名模式找 so
export function findLibsByPattern(pattern) {
  var cmd = 'ls -1 ' + PKG_ROOT + '/*/a/libs/*.so 2>/dev/null';
  return sh(cmd).then(function (r) {
    var lines = String(r.stdout || '').split('\n');
    var hits = [];
    for (var i = 0; i < lines.length; i++) {
      var p = lines[i].trim();
      if (!p) continue;
      if (!pattern || p.indexOf(pattern) >= 0) hits.push(p);
    }
    return hits;
  });
}

// 在设备上找一份可用的 CVI 库，返回 { path, md5, size, crc32, kind }
// 优先修复版（Spell），其次原版（RimeIme）
export function resolveCviLib(ownAppid, onLog) {
  var log = onLog || function () { };
  var tried = [];

  function checkPath(p) {
    return fileSize(p).then(function (sz) {
      if (!sz) return null;
      return sh('md5sum ' + shq(p) + ' 2>/dev/null').then(function (r) {
        var md5 = String(r.stdout || '').trim().split(/\s+/)[0];
        if (!/^[0-9a-f]{32}$/i.test(md5)) return null;
        var known = lookupKnownLib(md5.toLowerCase());
        if (!known) return null;   // 未知库，跳过（避免算 CRC）
        tried.push(p + ' -> ' + known.kind);
        return {
          path: p,
          md5: md5.toLowerCase(),
          size: known.size,
          crc32: known.crc32,
          kind: known.kind
        };
      });
    });
  }

  // 1) 优先找已改名为 spell 的
  return findLibsByPattern('cvi_port_spell').then(function (hits) {
    if (hits.length) {
      log('发现 cvi_port_spell: ' + hits.length + ' 个');
      return checkPath(hits[0]);
    }
    return null;
  }).then(function (found) {
    if (found) {
      log('直接使用 Spell 版: ' + found.path);
      return found;
    }

    // 2) 扫描全部 libjsapi_bridge*.so，挑出已知库，优先 Spell 版
    return findLibsByPattern('libjsapi_bridge').then(function (hits) {
      log('扫描到 ' + hits.length + ' 个 libjsapi_bridge*.so');
      var chain = Promise.resolve();
      var spell = null, rime = null;
      hits.forEach(function (h) {
        chain = chain.then(function () {
          return checkPath(h).then(function (x) {
            if (!x) return;
            if (x.kind.indexOf('Spell') >= 0) {
              if (!spell) spell = x;
            } else if (!rime) {
              rime = x;
            }
          });
        });
      });
      return chain.then(function () {
        log('尝试详情: ' + tried.join(' | '));
        var pick = spell || rime;
        if (pick) log('选用: ' + pick.kind);
        return pick;
      });
    });
  });
}
