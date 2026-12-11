// =====================================================================
// zip_writer.js —— 按 local header 原样搬运的 ZIP 重打包器
// ---------------------------------------------------------------------
// 为什么不用「重新压缩」：设备没有 zip，逐文件算 CRC 要扫全部字节，
// 164 个文件在 ARM32 上会跑几分钟（实测 180s 超时中断，产物残缺）。
//
// 正确做法（本文件）：
//   1. 解析原 ZIP 的中央目录，拿到每个条目的 offset / CRC / csize / usize
//   2. 对**未改动的条目**：用 dd 原样搬运 [local header .. 数据尾]，
//      CRC 与大小全部沿用，一个字节都不用算
//   3. 对**改动的条目**（manifest.json、.so）：重新构造 local header，
//      正文用 dd 搬运，CRC 由调用方提供（预置值或现场计算）
//   4. 重写中央目录 + EOCD，偏移量全部用**实际写入位置**
//
// 已知限制：仅支持 method=0(store) 与 method=8(deflate) 的原始数据搬运
// —— 我们搬运的是压缩后的原始字节，不需要解压再压缩。
// =====================================================================

import { sh, shq } from './runtime.js';

var CRC_TABLE = (function () {
  var t = [];
  for (var n = 0; n < 256; n++) {
    var c = n;
    for (var k = 0; k < 8; k++) {
      c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    }
    t[n] = c >>> 0;
  }
  return t;
})();

export function crc32Update(crc, bytes, start, end) {
  var c = crc;
  for (var i = start; i < end; i++) {
    c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  }
  return c;
}

// ---------------------------------------------------------------- base64

var B64C = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';

export function b64Decode(str) {
  var out = [];
  var clean = String(str).replace(/[^A-Za-z0-9+/]/g, '');
  var i;
  for (i = 0; i + 3 < clean.length; i += 4) {
    var n = (B64C.indexOf(clean[i]) << 18) |
      (B64C.indexOf(clean[i + 1]) << 12) |
      (B64C.indexOf(clean[i + 2]) << 6) |
      B64C.indexOf(clean[i + 3]);
    out.push((n >> 16) & 0xFF, (n >> 8) & 0xFF, n & 0xFF);
  }
  var rest = clean.length - i;
  if (rest === 2) {
    var n2 = (B64C.indexOf(clean[i]) << 18) | (B64C.indexOf(clean[i + 1]) << 12);
    out.push((n2 >> 16) & 0xFF);
  } else if (rest === 3) {
    var n3 = (B64C.indexOf(clean[i]) << 18) | (B64C.indexOf(clean[i + 1]) << 12) |
      (B64C.indexOf(clean[i + 2]) << 6);
    out.push((n3 >> 16) & 0xFF, (n3 >> 8) & 0xFF);
  }
  return out;
}

export function b64Encode(bytes) {
  var out = '';
  var i;
  for (i = 0; i + 2 < bytes.length; i += 3) {
    var n = (bytes[i] << 16) | (bytes[i + 1] << 8) | bytes[i + 2];
    out += B64C[(n >> 18) & 63] + B64C[(n >> 12) & 63] +
      B64C[(n >> 6) & 63] + B64C[n & 63];
  }
  var rest = bytes.length - i;
  if (rest === 1) {
    var a = bytes[i] << 16;
    out += B64C[(a >> 18) & 63] + B64C[(a >> 12) & 63] + '==';
  } else if (rest === 2) {
    var b = (bytes[i] << 16) | (bytes[i + 1] << 8);
    out += B64C[(b >> 18) & 63] + B64C[(b >> 12) & 63] + B64C[(b >> 6) & 63] + '=';
  }
  return out;
}

export function utf8Bytes(str) {
  var out = [];
  for (var i = 0; i < str.length; i++) {
    var c = str.charCodeAt(i);
    if (c < 0x80) out.push(c);
    else if (c < 0x800) out.push(0xC0 | (c >> 6), 0x80 | (c & 63));
    else out.push(0xE0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  return out;
}

// ---------------------------------------------------------------- 字节工具

function push16(arr, v) {
  arr.push(v & 0xFF, (v >>> 8) & 0xFF);
}

function push32(arr, v) {
  arr.push(v & 0xFF, (v >>> 8) & 0xFF, (v >>> 16) & 0xFF, (v >>> 24) & 0xFF);
}

function readU16(bytes, off) {
  return bytes[off] | (bytes[off + 1] << 8);
}

function readU32(bytes, off) {
  return (bytes[off] | (bytes[off + 1] << 8) |
    (bytes[off + 2] << 16) | (bytes[off + 3] << 24)) >>> 0;
}

// 追加一段字节到文件（base64 传输，避免 shell 转义问题）
function appendBytes(path, bytes) {
  if (!bytes || !bytes.length) return Promise.resolve();
  var chunk = 60000;   // 分片，避免单条命令过长
  var chain = Promise.resolve();
  for (var off = 0; off < bytes.length; off += chunk) {
    (function (slice) {
      chain = chain.then(function () {
        return sh('printf %s ' + shq(b64Encode(slice)) + ' | base64 -d >> ' + shq(path));
      });
    })(bytes.slice(off, off + chunk));
  }
  return chain;
}

function statSize(path) {
  return sh('wc -c < ' + shq(path) + ' 2>/dev/null').then(function (r) {
    var n = parseInt(String(r.stdout || '').trim(), 10);
    return isNaN(n) ? 0 : n;
  });
}

// 从文件指定偏移拷贝 length 字节到目标（cat/ dd 直接搬运，不经 JS）
function copyRange(srcPath, offset, length, dstPath) {
  var cmd = 'dd if=' + shq(srcPath) + ' bs=1 skip=' + offset +
    ' count=' + length + ' 2>/dev/null >> ' + shq(dstPath);
  return sh(cmd);
}

// 读文件指定范围到 JS（仅用于小数据：中央目录、local header）
function readRange(srcPath, offset, length) {
  return sh('dd if=' + shq(srcPath) + ' bs=1 skip=' + offset +
    ' count=' + length + ' 2>/dev/null | base64').then(function (r) {
      return b64Decode(String(r.stdout || ''));
    });
}

// ---------------------------------------------------------------- 解析原 ZIP

export function readCentralDirectory(srcPath) {
  return sh('wc -c < ' + shq(srcPath)).then(function (r) {
    var fileSize = parseInt(String(r.stdout || '').trim(), 10);
    if (isNaN(fileSize) || fileSize < 22) throw new Error('源包太小');
    // 读尾部 64KB 找 EOCD
    var tailLen = Math.min(65536 + 22, fileSize);
    return readRange(srcPath, fileSize - tailLen, tailLen).then(function (tail) {
      // 从后往前找 PK\x05\x06
      var eocd = -1;
      for (var i = tail.length - 22; i >= 0; i--) {
        if (tail[i] === 0x50 && tail[i + 1] === 0x4B &&
          tail[i + 2] === 0x05 && tail[i + 3] === 0x06) {
          eocd = i;
          break;
        }
      }
      if (eocd < 0) throw new Error('找不到 EOCD（ZIP 可能被截断）');
      var nTotal = readU16(tail, eocd + 10);
      var cdSize = readU32(tail, eocd + 12);
      var cdOff = readU32(tail, eocd + 16);
      return { fileSize: fileSize, nTotal: nTotal, cdSize: cdSize, cdOff: cdOff };
    });
  }).then(function (info) {
    return readRange(srcPath, info.cdOff, info.cdSize).then(function (cd) {
      var entries = [];
      var p = 0;
      for (var k = 0; k < info.nTotal; k++) {
        if (readU32(cd, p) !== 0x02014b50) break;
        var verNeed = readU16(cd, p + 6);
        var flags = readU16(cd, p + 8);
        var method = readU16(cd, p + 10);
        var mtime = readU16(cd, p + 12);
        var mdate = readU16(cd, p + 14);
        var crc = readU32(cd, p + 16);
        var csize = readU32(cd, p + 20);
        var usize = readU32(cd, p + 24);
        var nlen = readU16(cd, p + 28);
        var elen = readU16(cd, p + 30);
        var clen = readU16(cd, p + 32);
        var off = readU32(cd, p + 42);
        var nameB = cd.slice(p + 46, p + 46 + nlen);
        var name = '';
        for (var q = 0; q < nameB.length; q++) {
          var ch = nameB[q];
          if (ch < 0x80) name += String.fromCharCode(ch);
          else if (ch < 0xE0) name += String.fromCharCode(((ch & 0x1F) << 6) | (nameB[++q] & 0x3F));
          else name += String.fromCharCode(((ch & 0x0F) << 12) |
            ((nameB[++q] & 0x3F) << 6) | (nameB[++q] & 0x3F));
        }
        entries.push({
          name: name, verNeed: verNeed, flags: flags, method: method,
          mtime: mtime, mdate: mdate, crc: crc,
          csize: csize, usize: usize, offset: off
        });
        p += 46 + nlen + elen + clen;
      }
      info.entries = entries;
      return info;
    });
  });
}

// ---------------------------------------------------------------- 重打包

/**
 * 从原 ZIP 重打包：未改动条目原样搬运，改动条目用新内容。
 *
 * @param srcPath  原 amr 路径
 * @param outPath  输出路径（会被覆盖）
 * @param replace  { name: {data: Uint8Array|Array, crc, usize, csize} }
 *                 或 { name: {srcPath, crc, usize, csize} } 表示正文来自另一个文件
 * @param hooks    { onProgress(done,total,name) }
 */
export function repackZip(srcPath, outPath, replace, hooks) {
  var onProgress = (hooks && hooks.onProgress) || function () { };
  var repl = replace || {};

  return readCentralDirectory(srcPath).then(function (info) {
    var entries = info.entries;
    if (!entries.length) throw new Error('源包没有条目');
    return sh('rm -f ' + shq(outPath)).then(function () {
      return { info: info, written: [] };
    });
  }).then(function (state) {
    var info = state.info;
    var entries = info.entries;
    var total = entries.length + Object.keys(repl).length;
    var done = 0;
    var chain = Promise.resolve();

    entries.forEach(function (e) {
      chain = chain.then(function () {
        return statSize(outPath).then(function (curOff) {
          var rec = { name: e.name, verNeed: e.verNeed, method: e.method,
            mtime: e.mtime, mdate: e.mdate, crc: e.crc,
            csize: e.csize, usize: e.usize, offset: curOff };
          var r = repl[e.name];

          if (!r) {
            // 未改动：原样搬运 local header + 数据
            var lhLen = 30 + strlenBuf(e.name) + 0;   // extra 一般为 0
            // 更稳妥：先读 local header 拿真实的 nlen/elen
            return readRange(srcPath, e.offset, 30).then(function (lh) {
              var nlen = readU16(lh, 26);
              var elen = readU16(lh, 28);
              var hdrLen = 30 + nlen + elen;
              return copyRange(srcPath, e.offset, hdrLen + e.csize, outPath)
                .then(function () {
                  state.written.push(rec);
                  done++;
                  onProgress(done, total, e.name);
                });
            });
          }

          // 改动条目：重写 local header + 新正文
          var nameBytes = utf8Bytes(e.name);
          var hdr = [];
          push32(hdr, 0x04034b50);
          push16(hdr, e.verNeed || 20);
          push16(hdr, 0);                 // flags
          push16(hdr, 0);                 // method = store
          push16(hdr, e.mtime || 0x6000);
          push16(hdr, e.mdate || 0x5821);
          push32(hdr, r.crc);
          push32(hdr, r.csize !== undefined ? r.csize : r.usize);
          push32(hdr, r.usize);
          push16(hdr, nameBytes.length);
          push16(hdr, 0);
          for (var nb = 0; nb < nameBytes.length; nb++) hdr.push(nameBytes[nb]);

          rec.crc = r.crc;
          rec.usize = r.usize;
          rec.csize = (r.csize !== undefined ? r.csize : r.usize);
          rec.method = 0;
          rec.offset = curOff;

          return appendBytes(outPath, hdr).then(function () {
            if (r.srcPath) {
              return copyRange(r.srcPath, 0, r.usize, outPath);
            }
            return appendBytes(outPath, r.data);
          }).then(function () {
            state.written.push(rec);
            done++;
            onProgress(done, total, e.name);
          });
        });
      });
    });

    // 原包没有但需要新增的条目
    Object.keys(repl).forEach(function (name) {
      var exists = false;
      for (var i = 0; i < entries.length; i++) {
        if (entries[i].name === name) { exists = true; break; }
      }
      if (exists) return;
      chain = chain.then(function () {
        return statSize(outPath).then(function (curOff) {
          var r = repl[name];
          var nameBytes = utf8Bytes(name);
          var hdr = [];
          push32(hdr, 0x04034b50);
          push16(hdr, 20);
          push16(hdr, 0);
          push16(hdr, 0);
          push16(hdr, 0x6000);
          push16(hdr, 0x5821);
          push32(hdr, r.crc);
          push32(hdr, r.usize);
          push32(hdr, r.usize);
          push16(hdr, nameBytes.length);
          push16(hdr, 0);
          for (var nb2 = 0; nb2 < nameBytes.length; nb2++) hdr.push(nameBytes[nb2]);
          return appendBytes(outPath, hdr).then(function () {
            if (r.srcPath) return copyRange(r.srcPath, 0, r.usize, outPath);
            return appendBytes(outPath, r.data);
          }).then(function () {
            state.written.push({ name: name, verNeed: 20, method: 0,
              mtime: 0x6000, mdate: 0x5821, crc: r.crc,
              csize: r.usize, usize: r.usize, offset: curOff });
            done++;
            onProgress(done, total, name);
          });
        });
      });
    });

    return chain.then(function () { return state; });
  }).then(function (state) {
    // 写中央目录
    return statSize(outPath).then(function (cdStart) {
      var cd = [];
      for (var i = 0; i < state.written.length; i++) {
        var e = state.written[i];
        var nameBytes = utf8Bytes(e.name);
        push32(cd, 0x02014b50);
        push16(cd, 20);
        push16(cd, e.verNeed || 20);
        push16(cd, 0);
        push16(cd, e.method);
        push16(cd, e.mtime || 0x6000);
        push16(cd, e.mdate || 0x5821);
        push32(cd, e.crc);
        push32(cd, e.csize);
        push32(cd, e.usize);
        push16(cd, nameBytes.length);
        push16(cd, 0);
        push16(cd, 0);
        push16(cd, 0);
        push16(cd, 0);
        push32(cd, 0);
        push32(cd, e.offset);
        for (var j = 0; j < nameBytes.length; j++) cd.push(nameBytes[j]);
      }
      var cdSize = cd.length;
      var eocd = [];
      push32(eocd, 0x06054b50);
      push16(eocd, 0);
      push16(eocd, 0);
      push16(eocd, state.written.length);
      push16(eocd, state.written.length);
      push32(eocd, cdSize);
      push32(eocd, cdStart);
      push16(eocd, 0);

      return appendBytes(outPath, cd).then(function () {
        return appendBytes(outPath, eocd);
      }).then(function () {
        return { entries: state.written.length, cdStart: cdStart, cdSize: cdSize };
      });
    });
  });
}

function strlenBuf(s) {
  return utf8Bytes(s).length;
}

// 计算一段内存数据的 CRC32
export function crc32Bytes(bytes) {
  var c = 0xFFFFFFFF;
  for (var i = 0; i < bytes.length; i++) {
    c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  }
  return (c ^ 0xFFFFFFFF) >>> 0;
}

// 计算文件 CRC32（分块 dd|base64，仅用于确实需要的小文件）
export function hashFile(path) {
  var CHUNK = 1048576;   // 设备实测：1MB 分块 base64 往返仅 113ms
  return statSize(path).then(function (size) {
    var crc = 0xFFFFFFFF;
    var pos = 0;
    function nextChunk() {
      if (pos >= size) return Promise.resolve({ size: size, crc: (crc ^ 0xFFFFFFFF) >>> 0 });
      var len = Math.min(CHUNK, size - pos);
      return readRange(path, pos, len).then(function (bytes) {
        crc = crc32Update(crc, bytes, 0, bytes.length);
        pos += bytes.length;
        return nextChunk();
      });
    }
    return nextChunk();
  });
}

export { statSize, appendBytes, readRange, copyRange };
