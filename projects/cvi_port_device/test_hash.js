// 本地验证：在 qjs(Node 亦可) 中检查 CRC32 / MD5 / ZIP 结构与 Python zipfile 是否一致
// 用 qjs 跑：qjs vendor/quickjs-win64/bin/qjs.exe --std test_zip.js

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

// ---- 测试 ----
function md5of(s) {
  var ctx = new Md5Ctx();
  ctx.update(utf8Bytes(s));
  return ctx.digest();
}

function crcof(s) {
  var b = utf8Bytes(s);
  var c = 0xFFFFFFFF;
  c = crc32Update(c, b, 0, b.length);
  return ((c ^ 0xFFFFFFFF) >>> 0);
}

print('MD5("")          = ' + md5of(''));
print('  expect         = d41d8cd98f00b204e9800998ecf8427e');
print('');
print('MD5("abc")       = ' + md5of('abc'));
print('  expect         = 900150983cd24fb0d6963f7d28e17f72');
print('');
print('MD5("hello")     = ' + md5of('hello'));
print('  expect         = 5d41402abc4b2a76b9719d911017c592');
print('');
print('MD5(long 1000a)  = ' + md5of(new Array(1001).join('a')));
print('  expect         = cabe45dcc9ae5b66ba86600cca6b8ba8');
print('');
print('CRC32("123456789") = 0x' + crcof('123456789').toString(16));
print('  expect           = 0xcbf43926');
print('');
print('CRC32("The quick brown fox jumps over the lazy dog") = 0x' +
      crcof('The quick brown fox jumps over the lazy dog').toString(16));
print('  expect = 0x414fa339');
