// =====================================================================
// 纯 JS ZIP 写入器 + MD5 + CRC32
//
// 设计约束（来自设备实测）：
//   · 设备没有 zip 命令 → 必须自己生成 ZIP 结构
//   · QuickJS 内存有限 → 绝不把 MB 级数据整体读进 JS
//
// 策略：
//   · 每个文件的 CRC32 / MD5 用「分块 dd + base64」读入，增量计算
//   · 文件正文不经过 JS：用 shell `cat file >> out.amr` 直接追加
//   · 只有 ZIP 头（几十字节）通过 base64 -d 写入
// =====================================================================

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

function crc32Update(crc, bytes, start, end) {
  var c = crc;
  for (var i = start; i < end; i++) {
    c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  }
  return c;
}

// ---------------------------------------------------------------- MD5

var MD5_S = [7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22,
             5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20,
             4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
             6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21];

var MD5_K = (function () {
  var k = [];
  for (var i = 0; i < 64; i++) {
    k[i] = Math.floor(Math.abs(Math.sin(i + 1)) * 4294967296) >>> 0;
  }
  return k;
})();

function Md5Ctx() {
  this.h = [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476];
  this.buf = [];
  this.len = 0;
}

Md5Ctx.prototype.block = function (b, off) {
  var m = [];
  for (var i = 0; i < 16; i++) {
    m[i] = (b[off + i * 4]) | (b[off + i * 4 + 1] << 8) |
           (b[off + i * 4 + 2] << 16) | (b[off + i * 4 + 3] << 24);
  }
  var a = this.h[0], bb = this.h[1], c = this.h[2], d = this.h[3];
  for (var j = 0; j < 64; j++) {
    var f, g;
    if (j < 16) { f = (bb & c) | (~bb & d); g = j; }
    else if (j < 32) { f = (d & bb) | (~d & c); g = (5 * j + 1) % 16; }
    else if (j < 48) { f = bb ^ c ^ d; g = (3 * j + 5) % 16; }
    else { f = c ^ (bb | ~d); g = (7 * j) % 16; }
    var tmp = d;
    d = c;
    c = bb;
    var x = (a + f + MD5_K[j] + m[g]) | 0;
    var s = MD5_S[j];
    bb = (bb + ((x << s) | (x >>> (32 - s)))) | 0;
    a = tmp;
  }
  this.h[0] = (this.h[0] + a) | 0;
  this.h[1] = (this.h[1] + bb) | 0;
  this.h[2] = (this.h[2] + c) | 0;
  this.h[3] = (this.h[3] + d) | 0;
};

Md5Ctx.prototype.update = function (bytes) {
  this.len += bytes.length;
  for (var i = 0; i < bytes.length; i++) {
    this.buf.push(bytes[i]);
    if (this.buf.length === 64) {
      this.block(this.buf, 0);
      this.buf = [];
    }
  }
};

Md5Ctx.prototype.digest = function () {
  var bitLen = this.len * 8;
  var pad = this.buf.slice();
  pad.push(0x80);
  while (pad.length % 64 !== 56) pad.push(0);
  // 64 位长度，低 32 位在前；本场景文件 < 512MB，高 32 位为 0
  pad.push(bitLen & 0xFF, (bitLen >>> 8) & 0xFF, (bitLen >>> 16) & 0xFF,
           Math.floor(bitLen / 16777216) & 0xFF, 0, 0, 0, 0);
  for (var i = 0; i < pad.length; i += 64) this.block(pad, i);
  var out = '';
  for (var j = 0; j < 4; j++) {
    for (var k = 0; k < 4; k++) {
      var v = (this.h[j] >>> (k * 8)) & 0xFF;
      out += (v < 16 ? '0' : '') + v.toString(16);
    }
  }
  return out;
};

// ---------------------------------------------------------------- base64

var B64C = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';

function b64Decode(str) {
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

function b64Encode(bytes) {
  var out = '';
  var i;
  for (i = 0; i + 2 < bytes.length; i += 3) {
    var n = (bytes[i] << 16) | (bytes[i + 1] << 8) | bytes[i + 2];
    out += B64C[(n >> 18) & 63] + B64C[(n >> 12) & 63] + B64C[(n >> 6) & 63] + B64C[n & 63];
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

function utf8Bytes(str) {
  var out = [];
  for (var i = 0; i < str.length; i++) {
    var c = str.charCodeAt(i);
    if (c < 0x80) out.push(c);
    else if (c < 0x800) out.push(0xC0 | (c >> 6), 0x80 | (c & 63));
    else out.push(0xE0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  return out;
}

// ---------------------------------------------------------------- 打包

var CHUNK = 65536;
var DOS_TIME = 0x6000;   // 12:00:00
var DOS_DATE = 0x5821;   // 2024-01-01

function packZip(srcDir, outPath, opts) {
  var onProgress = (opts && opts.onProgress) || function () { };
  // known: { "name": {size, crc, md5} } 预先已知的校验值（免重复计算）
  var known = (opts && opts.known) || {};
  var entries = [];   // {name, size, crc, md5, offset}
  var offset = 0;

  return sh('cd ' + shq(srcDir) + ' && find . -type f 2>/dev/null | sed "s|^\\./||"')
    .then(function (r) {
      var names = String(r.stdout || '').split('\n').map(function (x) {
        return x.trim();
      }).filter(function (x) {
        return x.length > 0;
      });
      if (names.length === 0) throw new Error('源目录为空');
      // manifest.json 放最前，与官方包一致
      names.sort(function (a, b) {
        if (a === 'manifest.json') return -1;
        if (b === 'manifest.json') return 1;
        return a < b ? -1 : (a > b ? 1 : 0);
      });
      return names;
    })
    .then(function (names) {
      // 清空输出
      return sh('rm -f ' + shq(outPath)).then(function () {
        return names;
      });
    })
    .then(function (names) {
      // 串行处理，逐个文件：算 CRC/MD5 → 写头 → 追加正文
      var total = names.length;
      var done = 0;
      return names.reduce(function (chain, name) {
        return chain.then(function () {
          var full = srcDir + '/' + name;
          var pre = known[name];
          var hashTask;
          if (pre && pre.crc !== undefined) {
            // 内容未改动：CRC 与大小直接复用，省掉整文件扫描
            hashTask = Promise.resolve({
              size: pre.size,
              crc: pre.crc,
              md5: pre.md5 || ''
            });
          } else {
            hashTask = hashFile(full, function (pct) {
              onProgress(done, total, name, pct);
            });
          }
          return hashTask.then(function (h) {
            var nameBytes = utf8Bytes(name);
            var header = [];
            push32(header, 0x04034b50);         // local file header 签名
            push16(header, 20);                 // version needed
            push16(header, 0x0000);             // flags
            push16(header, 0);                  // method: store
            push16(header, DOS_TIME);
            push16(header, DOS_DATE);
            push32(header, h.crc);              // crc32
            push32(header, h.size);             // compressed
            push32(header, h.size);             // uncompressed
            push16(header, nameBytes.length);
            push16(header, 0);                  // extra len
            for (var i = 0; i < nameBytes.length; i++) header.push(nameBytes[i]);

            entries.push({
              name: name,
              nameBytes: nameBytes,
              size: h.size,
              crc: h.crc,
              md5: h.md5,
              offset: offset
            });

            return appendBytes(outPath, header)
              .then(function () {
                offset += header.length;
                return appendFile(outPath, full);
              })
              .then(function () {
                offset += h.size;
                done += 1;
                onProgress(done, total, name, 1);
              });
          });
        });
      }, Promise.resolve()).then(function () {
        return entries;
      });
    })
    .then(function (list) {
      // 中央目录
      var cd = [];
      for (var i = 0; i < list.length; i++) {
        var e = list[i];
        push32(cd, 0x02014b50);
        push16(cd, 20);                    // version made by
        push16(cd, 20);                    // version needed
        push16(cd, 0x0000);                // flags
        push16(cd, 0);                     // method
        push16(cd, DOS_TIME);
        push16(cd, DOS_DATE);
        push32(cd, e.crc);
        push32(cd, e.size);
        push32(cd, e.size);
        push16(cd, e.nameBytes.length);
        push16(cd, 0);                     // extra
        push16(cd, 0);                     // comment
        push16(cd, 0);                     // disk
        push16(cd, 0);                     // internal attr
        push32(cd, 0);                     // external attr
        push32(cd, e.offset);
        for (var j = 0; j < e.nameBytes.length; j++) cd.push(e.nameBytes[j]);
      }
      var cdSize = cd.length;

      var eocd = [];
      push32(eocd, 0x06054b50);
      push16(eocd, 0);
      push16(eocd, 0);
      push16(eocd, list.length);
      push16(eocd, list.length);
      push32(eocd, cdSize);
      push32(eocd, offset);
      push16(eocd, 0);

      return appendBytes(outPath, cd).then(function () {
        return appendBytes(outPath, eocd);
      }).then(function () {
        return list;
      });
    });
}

// 分块计算 CRC32 与 MD5，不回传正文
function hashFile(path, onChunkProgress) {
  return sh('wc -c < ' + shq(path) + ' 2>/dev/null').then(function (r) {
    var size = parseInt(String(r.stdout).trim(), 10);
    if (isNaN(size)) size = 0;
    var ctx = new Md5Ctx();
    var crc = 0xFFFFFFFF;
    var pos = 0;

    function nextChunk() {
      if (pos >= size) return Promise.resolve(null);
      var len = Math.min(CHUNK, size - pos);
      var cmd = 'dd if=' + shq(path) + ' bs=1 skip=' + pos + ' count=' + len +
                ' 2>/dev/null | base64';
      return sh(cmd).then(function (rr) {
        var raw = b64Decode(String(rr.stdout || ''));
        return { bytes: raw, pos: pos, len: len };
      });
    }

    function loop() {
      return nextChunk().then(function (chunk) {
        if (!chunk) {
          crc = (crc ^ 0xFFFFFFFF) >>> 0;
          return { size: size, crc: crc, md5: ctx.digest() };
        }
        crc = crc32Update(crc, chunk.bytes, 0, chunk.bytes.length);
        ctx.update(chunk.bytes);
        pos += chunk.bytes.length;
        if (onChunkProgress) {
          onChunkProgress(size ? pos / size : 1);
        }
        return loop();
      });
    }
    return loop();
  });
}

// ---------------------------------------------------------------- 写字节

function push16(arr, v) {
  arr.push(v & 0xFF, (v >>> 8) & 0xFF);
}

function push32(arr, v) {
  arr.push(v & 0xFF, (v >>> 8) & 0xFF, (v >>> 16) & 0xFF, (v >>> 24) & 0xFF);
}

function appendBytes(path, bytes) {
  var b64 = b64Encode(bytes);
  return sh('printf %s ' + shq(b64) + ' | base64 -d >> ' + shq(path));
}

function appendFile(path, srcFile) {
  return sh('cat ' + shq(srcFile) + ' >> ' + shq(path));
}
