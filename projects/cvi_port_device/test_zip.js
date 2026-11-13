// 在 qjs 中用内存模拟 shell，验证 ZIP 写入器结构正确（可用 Python zipfile 读回）
// qjs --std test_zip.js

var __FS = {};          // 虚拟文件系统: path -> array of byte numbers
var __CMDLOG = [];

function bytesToStr(b) { return b; }

// ---- 模拟 sh：只支持本测试用到的命令 ----
function sh(cmd) {
  __CMDLOG.push(cmd);
  return new Promise(function (resolve) {
    // printf %s <b64> | base64 -d >> out
    var mAppend = cmd.match(/^printf %s '([^']*)' \| base64 -d >> '([^']*)'$/);
    if (mAppend) {
      var data = b64Decode(mAppend[1]);
      var p = mAppend[2];
      __FS[p] = (__FS[p] || []).concat(data);
      return resolve({ code: 0, stdout: '', stderr: '', ok: true });
    }
    // dd if='x' bs=1 skip=N count=M 2>/dev/null | base64
    var mDd = cmd.match(/^dd if='([^']*)' bs=1 skip=(\d+) count=(\d+) 2>\/dev\/null \| base64$/);
    if (mDd) {
      var src = __FS[mDd[1]] || [];
      var skip = parseInt(mDd[2], 10);
      var cnt = parseInt(mDd[3], 10);
      var slice = src.slice(skip, skip + cnt);
      return resolve({ code: 0, stdout: b64Encode(slice), stderr: '', ok: true });
    }
    // wc -c < 'x'
    var mWc = cmd.match(/^wc -c < '([^']*)' 2>\/dev\/null$/);
    if (mWc) {
      var sz = (__FS[mWc[1]] || []).length;
      return resolve({ code: 0, stdout: String(sz), stderr: '', ok: true });
    }
    // rm -f 'x'
    var mRm = cmd.match(/^rm -f '([^']*)'$/);
    if (mRm) { delete __FS[mRm[1]]; return resolve({ code: 0, stdout: '', stderr: '', ok: true }); }
    // cat 'src' >> 'dst'
    var mCat = cmd.match(/^cat '([^']*)' >> '([^']*)'$/);
    if (mCat) {
      __FS[mCat[2]] = (__FS[mCat[2]] || []).concat(__FS[mCat[1]] || []);
      return resolve({ code: 0, stdout: '', stderr: '', ok: true });
    }
    // cd 'x' && find . -type f | sed ...   -> 返回文件列表
    var mFind = cmd.match(/^cd '([^']*)' && find \. -type f 2>\/dev\/null \| sed "s\|/g);
    if (cmd.indexOf('find . -type f') >= 0) {
      var prefix = cmd.match(/^cd '([^']*)'/)[1] + '/';
      var names = Object.keys(__FS).filter(function (k) {
        return k.indexOf(prefix) === 0;
      }).map(function (k) { return k.substring(prefix.length); });
      return resolve({ code: 0, stdout: names.join('\n'), stderr: '', ok: true });
    }
    return resolve({ code: 127, stdout: '', stderr: 'unsupported: ' + cmd, ok: false });
  });
}

function shq(s) { return "'" + String(s).replace(/'/g, "'\\''") + "'"; }

// ---- 载入待测实现 ----
var src = std.loadFile('projects/cvi_port_device/src/zip_writer.js');
eval(src);

// ---- 准备测试数据 ----
var dir = '/tmp/src';
__FS[dir + '/manifest.json'] = utf8Bytes('{"appid":"8001687764241341","v":1}\n');
__FS[dir + '/app.js.bin'] = utf8Bytes('var a=1; // hello 中文\n');
__FS[dir + '/libs/libjsapi_bridge.so'] = (function () {
  var b = [];
  for (var i = 0; i < 5000; i++) b.push(i & 0xFF);   // 大于一个 CHUNK 的假二进制
  return b;
})();

var out = '/tmp/out.amr';

packZip(dir, out, null).then(function (entries) {
  print('entries: ' + entries.length);
  for (var i = 0; i < entries.length; i++) {
    var e = entries[i];
    print('  ' + e.name + '  size=' + e.size +
          '  crc=0x' + e.crc.toString(16) + '  md5=' + e.md5 +
          '  offset=' + e.offset);
  }
  var buf = __FS[out] || [];
  print('');
  print('output bytes: ' + buf.length);

  // 写出到磁盘，交给 Python zipfile 验证
  var f = std.open('projects/cvi_port_device/_test_out.amr', 'wb');
  var arr = new Uint8Array(buf.length);
  for (var j = 0; j < buf.length; j++) arr[j] = buf[j];
  f.write(arr.buffer, 0, arr.length);
  f.close();
  print('written: projects/cvi_port_device/_test_out.amr');
}).catch(function (e) {
  print('ERROR: ' + e + '\n' + e.stack);
});
