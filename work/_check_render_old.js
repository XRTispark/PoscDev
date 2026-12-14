// 临时：用 _check_render.js 同一套规则统计 HEAD~1 版 index.js
const { execSync } = require('child_process');
const fs = require('fs');
const src = execSync('git show HEAD~1:projects/randompic/pages/index/index.js',
  { cwd: 'E:/A CODING/LoliCVi', maxBuffer: 1 << 26 }).toString('utf8');

const iData = src.indexOf('  data: function () {');
const iComputed = src.indexOf('  computed: {');
const iMethods = src.indexOf('  methods: {');
const iStyle = src.indexOf('var style_0 = {');
const iRender = src.indexOf('var render = function');
const iEnd = src.indexOf('var staticRenderFns');

const set = { data: new Set(), computed: new Set(), methods: new Set(), style: new Set() };
{
  const block = src.slice(iData, iComputed);
  const re = /^\s{6}([A-Za-z_$][\w$]*):/gm; let m;
  while ((m = re.exec(block)) !== null) set.data.add(m[1]);
}
{
  const block = src.slice(iComputed, iMethods);
  const re = /^\s{4}([A-Za-z_$][\w$]*):/gm; let m;
  while ((m = re.exec(block)) !== null) set.computed.add(m[1]);
}
{
  const block = src.slice(iMethods, iStyle);
  const re = /^\s{4}([A-Za-z_$][\w$]*): function/gm; let m;
  while ((m = re.exec(block)) !== null) set.methods.add(m[1]);
}
{
  const block = src.slice(iStyle, iRender);
  const re = /^\s{2}([A-Za-z_$][\w$]*): \{/gm; let m;
  while ((m = re.exec(block)) !== null) set.style.add(m[1]);
}
const render = src.slice(iRender, iEnd);
const used = new Map();
{
  const re = /_vm\.([A-Za-z_$][\w$]*)/g; let m;
  while ((m = re.exec(render)) !== null) used.set(m[1], (used.get(m[1]) || 0) + 1);
}
const usedCls = new Map();
{
  const re = /staticClass:\s*(\[[^\]]*\]|'[^']*')/g; let m;
  while ((m = re.exec(render)) !== null) {
    const re2 = /'([\w-]+)'/g; let m2;
    while ((m2 = re2.exec(m[1])) !== null) usedCls.set(m2[1], (usedCls.get(m2[1]) || 0) + 1);
  }
}
console.log('HEAD~1: data=%d computed=%d methods=%d style=%d | render 成员 %d 样式类 %d',
  set.data.size, set.computed.size, set.methods.size, set.style.size, used.size, usedCls.size);
console.log('bytes=%d lines=%d', Buffer.byteLength(src, 'utf8'), src.split('\n').length);
