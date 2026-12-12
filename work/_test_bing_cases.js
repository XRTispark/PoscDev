// 用真实 index.js 里的 parseSearch/parseGif 逐条验证 Bing 场景
const fs = require('fs');
const os = require('os');
const path = require('path');
const TMP = os.tmpdir();

// 从源码中抽出 parseSearch 的 bing 分支与 parseGif 的 bing 分支，保持逐字一致
function parseBing(s, limit) {
  var out = [], m;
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

const cases = [
  ['bing_plain.html', '普通搜索（关键词 猫）'],
  ['bing_plain_qft.html', '普通搜索 + qft 过滤'],
  ['bing_gif_nofilter.html', '关键词「猫 gif」无 qft'],
  ['bing_gif_qft.html', '关键词「猫 gif」+ qft'],
];

for (const [file, desc] of cases) {
  const p = path.join(TMP, file);
  if (!fs.existsSync(p)) { console.log('缺文件', file); continue; }
  const html = fs.readFileSync(p, 'utf8');
  const list = parseBing(html, 60);
  const gifs = list.filter(x => /\.gif(\?|$)/i.test(x.full));
  const ogc = list.filter(x => x.full.indexOf('bing.com/th/id/OGC') > 0);
  console.log(`${desc}\n  条目=${list.length}  含 .gif=${gifs.length}  OGC包装=${ogc.length}  有标题=${list.filter(x=>x.label).length}  有缩略图=${list.filter(x=>x.thumb && x.thumb!==x.full).length}`);
  if (gifs.length) console.log('   首个 gif:', gifs[0].full.slice(0, 100));
}
