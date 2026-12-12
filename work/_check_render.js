// 静态一致性检查：render() 里用到的 _vm.xxx 是否都有定义（methods / data / computed）
const fs = require('fs');
const P = 'E:/A CODING/LoliCVi/projects/randompic/pages/index/index.js';
const src = fs.readFileSync(P, 'utf8');

function lineOf(idx) { return src.slice(0, idx).split('\n').length; }

// 区块定位
const iData = src.indexOf('  data: function () {');
const iComputed = src.indexOf('  computed: {');
const iMethods = src.indexOf('  methods: {');
const iStyle = src.indexOf('var style_0 = {');
const iRender = src.indexOf('var render = function');
const iEnd = src.indexOf('var staticRenderFns');

console.log('blocks:', { data: lineOf(iData), computed: lineOf(iComputed), methods: lineOf(iMethods), style: lineOf(iStyle), render: lineOf(iRender) });

const set = { data: new Set(), computed: new Set(), methods: new Set(), style: new Set() };

// data 键（6 空格缩进）
{
  const block = src.slice(iData, iComputed);
  const re = /^\s{6}([A-Za-z_$][\w$]*):/gm; let m;
  while ((m = re.exec(block)) !== null) set.data.add(m[1]);
}
// computed（4 空格，值可以是函数表达式）
{
  const block = src.slice(iComputed, iMethods);
  const re = /^\s{4}([A-Za-z_$][\w$]*):/gm; let m;
  while ((m = re.exec(block)) !== null) set.computed.add(m[1]);
}
// methods（4 空格）
{
  const block = src.slice(iMethods, iStyle > 0 ? iStyle : src.length);
  const re = /^\s{4}([A-Za-z_$][\w$]*): function/gm; let m;
  while ((m = re.exec(block)) !== null) set.methods.add(m[1]);
}
// style_0 键（2 空格缩进，因为在 var style_0 = { '_': { ... } } 里）
{
  const block = src.slice(iStyle, iRender > 0 ? iRender : src.length);
  const re = /^\s{2}([A-Za-z_$][\w$]*): \{/gm; let m;
  while ((m = re.exec(block)) !== null) set.style.add(m[1]);
}

const members = new Set([...set.data, ...set.computed, ...set.methods]);
const render = src.slice(iRender, iEnd > 0 ? iEnd : src.length);

// render 里用到的 _vm.xxx
const used = new Map();
{
  const re = /_vm\.([A-Za-z_$][\w$]*)/g; let m;
  while ((m = re.exec(render)) !== null) used.set(m[1], (used.get(m[1]) || 0) + 1);
}
const missingMembers = [...used.entries()]
  .filter(([n]) => !n.startsWith('$') && !n.startsWith('_') && !members.has(n))
  .map(([n, c]) => n + ' x' + c);

// render 里 staticClass 用到的样式名
const usedCls = new Map();
{
  const re = /staticClass:\s*(\[[^\]]*\]|'[^']*')/g; let m;
  while ((m = re.exec(render)) !== null) {
    const body = m[1];
    const re2 = /'([\w-]+)'/g; let m2;
    while ((m2 = re2.exec(body)) !== null) usedCls.set(m2[1], (usedCls.get(m2[1]) || 0) + 1);
  }
}
const missingCls = [...usedCls.keys()].filter(c => !set.style.has(c));

console.log('data=%d computed=%d methods=%d style=%d', set.data.size, set.computed.size, set.methods.size, set.style.size);
console.log('render 引用成员 %d 个，样式类 %d 个', used.size, usedCls.size);
console.log(missingMembers.length ? '❌ 未定义成员: ' + missingMembers.join(', ') : '✅ 成员全部有定义');
console.log(missingCls.length ? '❌ 缺样式: ' + missingCls.join(', ') : '✅ 样式类全部存在');

// 反向检查：定义了但 render 从未引用的 data 键（信息性）
const unusedData = [...set.data].filter(k => !used.has(k));
console.log('（信息）render 未用到的 data 键 %d 个: %s', unusedData.length, unusedData.join(', '));
