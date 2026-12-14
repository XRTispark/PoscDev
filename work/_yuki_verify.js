// 验证 yuki 源：buildUrl 拼参 + parseJson 解析 + 图片 URL 可下载
const https = require('https');
const http = require('http');

function proxyUrl(u) {
  if (!u) return '';
  const proxy = 'i.pixiv.re';
  if (u.indexOf('i.pixiv.re') >= 0) return u;
  if (u.indexOf('pixiv.yuki.sh') >= 0) return u;
  if (u.indexOf('pximg') < 0 && u.indexOf('pixiv') < 0) return u;
  const m = /^https?:\/\/[^\/]+\/(.*)$/.exec(u);
  if (m && proxy) return 'https://' + proxy + '/' + m[1];
  return u;
}

function buildUrl(cfg, seq) {
  const endpoint = 'https://pixiv.yuki.sh/api/recommend';
  const parts = [];
  parts.push('type=json');
  parts.push('size=' + encodeURIComponent(cfg.size || 'regular'));
  parts.push('proxy=' + encodeURIComponent(cfg.proxy || 'i.pixiv.re'));
  parts.push('_rp=' + Date.now() + '_' + seq);
  return endpoint + '?' + parts.join('&');
}

function parseJson(obj, cfg) {
  const d0 = obj.data || obj;
  if (d0.isAvailable === false) return null;
  const urls0 = d0.urls || {};
  const want = cfg.size || 'regular';
  let u = urls0[want] || urls0.regular || urls0.original || urls0.small || '';
  if (!u) u = d0.url || d0.original_url || '';
  if (!u) return null;
  const meta = [];
  if (d0.title) meta.push(d0.title);
  if (d0.user && d0.user.name) meta.push(d0.user.name);
  else if (d0.author) meta.push(d0.author);
  if (d0.id) meta.push('PID:' + d0.id);
  if (d0.tags && d0.tags.length) meta.push(d0.tags.slice(0, 3).join(','));
  return { url: proxyUrl(u), meta: meta.join(' · ') };
}

function get(url, timeout) {
  return new Promise((resolve, reject) => {
    const mod = url.startsWith('https') ? https : http;
    const req = mod.get(url, { headers: { 'User-Agent': 'okhttp/3.12.0' } }, (res) => {
      if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
        res.resume();
        resolve(get(res.headers.location, timeout));
        return;
      }
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => resolve({ status: res.statusCode, type: res.headers['content-type'], body: Buffer.concat(chunks) }));
    });
    req.setTimeout(timeout || 25000, () => { req.destroy(new Error('timeout')); });
    req.on('error', reject);
  });
}

(async () => {
  for (const size of ['regular', 'small', 'original']) {
    const url = buildUrl({ size, proxy: 'i.pixiv.re' }, 1);
    let r;
    try {
      r = await get(url);
    } catch (e) {
      console.log(`[${size}] JSON 请求失败: ${e.message}`);
      continue;
    }
    const txt = r.body.toString('utf8');
    let obj = null;
    try { obj = JSON.parse(txt); } catch (e) { console.log(`[${size}] not-json len=${txt.length} first=${txt.slice(0, 60)}`); continue; }
    const info = parseJson(obj, { size });
    if (!info) { console.log(`[${size}] 解析失败 obj=${txt.slice(0, 120)}`); continue; }
    console.log(`[${size}] ok meta=${info.meta}`);
    console.log(`        img=${info.url}`);
    try {
      const im = await get(info.url);
      console.log(`        img status=${im.status} type=${im.type} bytes=${im.body.length}`);
    } catch (e) {
      console.log(`        img 失败: ${e.message}`);
    }
  }
})();
