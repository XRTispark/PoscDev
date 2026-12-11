// =====================================================================
// Device shell simulator for end-to-end verification of the port tool.
// Concatenated AFTER zip_writer.js and port_core.js, so its sh() wins.
// SEED is injected ahead of those files; b64/utf8 helpers come from them.
// =====================================================================

function shq(s) { return "'" + String(s).replace(/'/g, "'\\''") + "'"; }

function readAll(path) {
  var f = std.open(path, 'rb');
  if (!f) return null;
  var buf = new ArrayBuffer(1 << 20);
  var out = [];
  while (true) {
    var n = f.read(buf, 0, buf.byteLength);
    if (n <= 0) break;
    var u8 = new Uint8Array(buf, 0, n);
    for (var i = 0; i < n; i++) out.push(u8[i]);
  }
  f.close();
  return out;
}

function fileSizeOf(path) {
  var f = std.open(path, 'rb');
  if (!f) return -1;
  var size = 0;
  var buf = new ArrayBuffer(1 << 16);
  while (true) {
    var n = f.read(buf, 0, buf.byteLength);
    if (n <= 0) break;
    size += n;
  }
  f.close();
  return size;
}

function utf8Decode(bytes) {
  var out = '';
  var i = 0;
  while (i < bytes.length) {
    var c = bytes[i++];
    if (c < 0x80) {
      out += String.fromCharCode(c);
    } else if (c < 0xE0) {
      out += String.fromCharCode(((c & 0x1F) << 6) | (bytes[i++] & 0x3F));
    } else if (c < 0xF0) {
      out += String.fromCharCode(((c & 0x0F) << 12) | ((bytes[i++] & 0x3F) << 6) |
                                 (bytes[i++] & 0x3F));
    } else {
      var cp = ((c & 0x07) << 18) | ((bytes[i++] & 0x3F) << 12) |
               ((bytes[i++] & 0x3F) << 6) | (bytes[i++] & 0x3F);
      cp -= 0x10000;
      out += String.fromCharCode(0xD800 + (cp >> 10), 0xDC00 + (cp & 0x3FF));
    }
  }
  return out;
}

function readText(path) {
  var b = readAll(path);
  return b === null ? null : utf8Decode(b);
}

function writeAll(path, bytes, append) {
  var f = std.open(path, append ? 'ab' : 'wb');
  if (!f) return -1;
  var arr = new Uint8Array(bytes.length);
  for (var i = 0; i < bytes.length; i++) arr[i] = bytes[i];
  f.write(arr.buffer, 0, arr.length);
  f.close();
  return bytes.length;
}

function copyPath(a, b) {
  var d = readAll(a);
  if (d === null) return -1;
  return writeAll(b, d, false);
}

function ensureDir(path) {
  var parts = path.split('/');
  var cur = '';
  for (var i = 0; i < parts.length; i++) {
    if (!parts[i]) { cur = '/'; continue; }
    cur = cur === '/' ? '/' + parts[i] : (cur ? cur + '/' + parts[i] : parts[i]);
    try { os.mkdir(cur); } catch (e) { }
  }
}

function sh(cmd) {
  var r = { code: 0, stdout: '', stderr: '', ok: true };
  var m;

  m = cmd.match(/^wc -c < '([^']*)' 2>\/dev\/null$/);
  if (m) {
    var sz = fileSizeOf(m[1]);
    r.stdout = sz >= 0 ? String(sz) : '';
    r.code = sz >= 0 ? 0 : 1;
    r.ok = r.code === 0;
    return Promise.resolve(r);
  }

  m = cmd.match(/^cat '([^']*)'$/);
  if (m) {
    var t = readText(m[1]);
    if (t === null) { r.code = 1; r.ok = false; }
    else r.stdout = t;
    return Promise.resolve(r);
  }

  m = cmd.match(/^test -e '([^']*)' && echo Y \|\| echo N$/);
  if (m) {
    r.stdout = fileSizeOf(m[1]) >= 0 ? 'Y' : 'N';
    return Promise.resolve(r);
  }

  m = cmd.match(/^dd if='([^']*)' bs=1 skip=(\d+) count=(\d+) 2>\/dev\/null \| base64$/);
  if (m) {
    var d = readAll(m[1]);
    if (d === null) { r.code = 1; r.ok = false; return Promise.resolve(r); }
    var from = parseInt(m[2], 10);
    r.stdout = b64Encode(d.slice(from, from + parseInt(m[3], 10)));
    return Promise.resolve(r);
  }

  m = cmd.match(/^dd if='([^']*)' bs=1 count=20 2>\/dev\/null \| od -An -tx1$/);
  if (m) {
    var d2 = readAll(m[1]);
    if (d2 === null) { r.code = 1; r.ok = false; return Promise.resolve(r); }
    var hex = '';
    for (var i = 0; i < Math.min(20, d2.length); i++) {
      var h = d2[i].toString(16);
      hex += (h.length < 2 ? '0' : '') + h + ' ';
    }
    r.stdout = hex;
    return Promise.resolve(r);
  }

  m = cmd.match(/^unzip -t '([^']*)' >\/dev\/null 2>&1 && echo OK \|\| echo BAD$/);
  if (m) { r.stdout = 'OK'; return Promise.resolve(r); }

  m = cmd.match(/^unzip -p '([^']*)' manifest\.json 2>\/dev\/null$/);
  if (m) { r.stdout = SEED.manifestText; return Promise.resolve(r); }

  m = cmd.match(/^unzip -l '([^']*)' 2>\/dev\/null$/);
  if (m) { r.stdout = SEED.listText; return Promise.resolve(r); }

  m = cmd.match(/^unzip -v '([^']*)' 2>\/dev\/null$/);
  if (m) { r.stdout = SEED.vText; return Promise.resolve(r); }

  m = cmd.match(/^unzip -p '([^']*)' '([^']*)' 2>\/dev\/null \| wc -c$/);
  if (m) { r.stdout = String(SEED.cviSize); return Promise.resolve(r); }

  m = cmd.match(/^unzip -p '([^']*)' '([^']*)' > '([^']*)' 2>\/dev\/null$/);
  if (m) {
    var st = copyPath(SEED.extractedDir + '/' + m[2], m[3]);
    r.code = st >= 0 ? 0 : 1;
    r.ok = r.code === 0;
    return Promise.resolve(r);
  }

  m = cmd.match(/^cd '([^']*)' && unzip -o '([^']*)' >\/dev\/null 2>&1$/);
  if (m) {
    var dest = m[1];
    ensureDir(dest);
    for (var k = 0; k < SEED.files.length; k++) {
      var rel = SEED.files[k];
      var to = dest + '/' + rel;
      var slash = to.lastIndexOf('/');
      if (slash > 0) ensureDir(to.substring(0, slash));
      copyPath(SEED.extractedDir + '/' + rel, to);
    }
    return Promise.resolve(r);
  }

  m = cmd.match(/^printf %s '([^']*)' \| base64 -d > '([^']*)'$/);
  if (m) {
    r.code = writeAll(m[2], b64Decode(m[1]), false) >= 0 ? 0 : 1;
    r.ok = r.code === 0;
    return Promise.resolve(r);
  }

  m = cmd.match(/^printf %s '([^']*)' \| base64 -d >> '([^']*)'$/);
  if (m) {
    r.code = writeAll(m[2], b64Decode(m[1]), true) >= 0 ? 0 : 1;
    r.ok = r.code === 0;
    return Promise.resolve(r);
  }

  m = cmd.match(/^cat '([^']*)' >> '([^']*)'$/);
  if (m) {
    var d3 = readAll(m[1]);
    if (d3 === null) { r.code = 1; r.ok = false; return Promise.resolve(r); }
    writeAll(m[2], d3, true);
    return Promise.resolve(r);
  }

  m = cmd.match(/^cp '([^']*)' '([^']*)'$/);
  if (m) {
    r.code = copyPath(m[1], m[2]) >= 0 ? 0 : 1;
    r.ok = r.code === 0;
    return Promise.resolve(r);
  }

  m = cmd.match(/^mkdir -p '([^']*)'$/);
  if (m) { ensureDir(m[1]); return Promise.resolve(r); }

  m = cmd.match(/^rm -f '([^']*)'$/);
  if (m) { try { os.remove(m[1]); } catch (e) { } return Promise.resolve(r); }

  m = cmd.match(/^rm -rf '([^']*)'$/);
  if (m) {
    for (var q = 0; q < SEED.files.length; q++) {
      try { os.remove(m[1] + '/' + SEED.files[q]); } catch (e) { }
    }
    try { os.remove(m[1]); } catch (e2) { }
    return Promise.resolve(r);
  }

  m = cmd.match(/^find '([^']*)' -maxdepth 3 -name "\*\.amr" -type f 2>\/dev\/null$/);
  if (m) { r.stdout = SEED.amrFindText; return Promise.resolve(r); }

  if (cmd.indexOf('find . -type f') >= 0) {
    r.stdout = SEED.files.join('\n');
    return Promise.resolve(r);
  }

  r.code = 127;
  r.ok = false;
  r.stderr = 'unhandled: ' + cmd;
  return Promise.resolve(r);
}

// ---------------------------------------------------------------- run
var T0 = Date.now();
var LOGS = [];
portAmr(SEED.amrPath, SEED.cviSo, {
  onProgress: function (p, msg) { LOGS.push('[' + p + '%] ' + msg); },
  onLog: function (m) { LOGS.push('      ' + m); }
}).then(function (res) {
  for (var i = 0; i < LOGS.length; i++) print(LOGS[i]);
  print('');
  print('=== SUCCESS ===');
  print('output : ' + res.outputPath);
  print('size   : ' + res.outputSize + ' (' + res.outputSizeStr + ')');
  print('entries: ' + res.entries);
  print('removed: ' + (res.removed ? res.removed.length : 0));
  print('elapsed: ' + ((Date.now() - T0) / 1000).toFixed(1) + ' s');
}).catch(function (e) {
  for (var i = 0; i < LOGS.length; i++) print(LOGS[i]);
  print('');
  print('=== FAILED ===');
  print(String(e));
  if (e && e.stack) print(e.stack);
});
