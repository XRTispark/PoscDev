// 用真实 .so 体量测算：分块 base64 与 MD5 的计算开销
// qjs --std bench.js

var src = std.loadFile('projects/cvi_port_device/src/zip_writer.js');
eval(src);

// 模拟一个 512KB 的「文件分块」，测 MD5+CRC 的吞吐
var N = 512 * 1024;
var bytes = [];
for (var i = 0; i < N; i++) bytes.push(i & 0xFF);

var t0 = Date.now();
var ctx = new Md5Ctx();
ctx.update(bytes);
var md5 = ctx.digest();
var t1 = Date.now();

var crc = 0xFFFFFFFF;
crc = crc32Update(crc, bytes, 0, bytes.length);
crc = (crc ^ 0xFFFFFFFF) >>> 0;
var t2 = Date.now();

print('512KB md5 : ' + (t1 - t0) + ' ms');
print('512KB crc : ' + (t2 - t1) + ' ms');
print('total     : ' + (t2 - t0) + ' ms');

// 外推 9.4MB
var factor = (9 * 1024 * 1024) / N;
print('');
print('9.4MB 外推 md5 : ' + Math.round((t1 - t0) * factor) + ' ms');
print('9.4MB 外推 crc : ' + Math.round((t2 - t1) * factor) + ' ms');
print('9.4MB 外推合计 : ' + Math.round((t2 - t0) * factor / 1000 * 10) / 10 + ' s');
print('');
print('注：设备 ARM32 约为本机的 1/10~1/20，实际可能更慢');

// base64 解码开销
var b64 = b64Encode(bytes);
var t3 = Date.now();
var back = b64Decode(b64);
var t4 = Date.now();
print('');
print('512KB base64 decode: ' + (t4 - t3) + ' ms, len ok=' + (back.length === bytes.length));

// dd+base64 的分块次数
print('');
print('9.4MB / 64KB = ' + Math.ceil((9 * 1024 * 1024) / (64 * 1024)) + ' 次 shell 调用');
