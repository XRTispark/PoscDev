// 离线验证 index.js 里的 parseSearch / parseGif 解析逻辑（不依赖设备）
const fs = require('fs');
const os = require('os');
const path = require('path');

const TMP = os.tmpdir();
const bingHtml = fs.readFileSync(path.join(TMP, 'bing_sample.html'), 'utf8');
const gifHtml = fs.readFileSync(path.join(TMP, 'bing_gif.html'), 'utf8');

// ---- 复制 index.js 中的 Bing 解析块（保持与源码一致） ----
function parseBing(s, limit) {
  var out = [], m, i;
  var reItem = /\sm="(\{[^"]*?\})"/g;
  while ((m = reItem.exec(s)) !== null && out.length < limit) {
    var raw = m[1]
      .replace(/&quot;/g, '"')
      .replace(/&amp;/g, '&')
      .replace(/&lt;/g, '<')
      .replace(/&gt;/g, '>')
      .replace(/&#39;/g, "'");
    var j = null;
    try { j = JSON.parse(raw); } catch (e) { continue; }
    var full0 = j.murl || '';
    if (!full0 || full0.indexOf('http') !== 0) continue;
    out.push({ thumb: j.turl || full0, full: full0, label: (j.t || '').slice(0, 40) });
  }
  return out;
}

// ---- 复制 parseGif 的 bing 分支 ----
function parseGifBing(s, limit) {
  var out = [], m;
  var reItem = /\sm="(\{[^"]*?\})"/g;
  while ((m = reItem.exec(s)) !== null && out.length < limit) {
    var raw = m[1].replace(/&quot;/g, '"').replace(/&amp;/g, '&');
    var j = null;
    try { j = JSON.parse(raw); } catch (e) { continue; }
    var full0 = j.murl || '';
    if (!/\.gif(\?|$)/i.test(full0)) continue;
    out.push({ thumb: j.turl || full0, full: full0, label: (j.t || '').slice(0, 40) });
  }
  return out;
}

const A = parseBing(bingHtml, 60);
console.log('bing 普通搜索 items =', A.length);
console.log('  sample 1:', JSON.stringify(A[0], null, 0).slice(0, 240));
console.log('  has thumb:', A.filter(x => x.thumb && x.thumb !== x.full).length);
console.log('  has label:', A.filter(x => x.label).length);

const B = parseGifBing(gifHtml, 60);
console.log('bing 动图搜索 gif items =', B.length);
console.log('  sample 1:', JSON.stringify(B[0], null, 0).slice(0, 240));

// 断言
let bad = 0;
if (A.length < 20) { console.log('FAIL: 普通搜索少于 20 条'); bad++; }
if (A.some(x => !x.full.startsWith('http'))) { console.log('FAIL: full 非 http'); bad++; }
if (B.length < 10) { console.log('FAIL: 动图少于 10 条'); bad++; }
if (B.some(x => !/\.gif/i.test(x.full))) { console.log('FAIL: 动图条目含非 gif'); bad++; }
console.log(bad === 0 ? 'ALL PASS' : 'FAILED ' + bad);
