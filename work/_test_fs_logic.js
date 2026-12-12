// 全屏触摸状态机离线测试：把 index.js 里真实的 fs 相关方法抽出来，用假 vm 跑一遍手势序列。
// 目的：在没有设备的情况下证明「滑动不会关闭预览」「轻点仍然会关闭」。
const fs = require('fs');
const path = require('path');
const load = require('module')._load;

const SRC = path.join(__dirname, '..', 'projects', 'randompic', 'pages', 'index', 'index.js');
const src = fs.readFileSync(SRC, 'utf8');

// 抽 methods 对象里 fs 相关的方法体（从 "// ============ 全屏 ============" 到 "// ============ 帮助 ============"）
const startMark = '// ============ 全屏 ============';
const endMark = '// ============ 帮助 ============';
const a = src.indexOf(startMark);
const b = src.indexOf(endMark);
if (a < 0 || b < 0) throw new Error('找不到全屏方法块');
let block = src.slice(a, b);

// 去掉注释行、把方法包进一个对象字面量，方法之间的逗号保留
block = block.split('\n').filter(l => !/^\s*\/\//.test(l)).join('\n');
const body = block.trim().replace(/,\s*$/, '');
const factory = new Function('console', 'setTimeout', 'clearTimeout', 'Date',
  'var vm = {\n' + body + '\n};\nreturn vm;');

// ---- 假环境 ----
let clock = 1000;
const timers = [];
const FakeDate = function () {};
FakeDate.now = () => clock;
function fakeSetTimeout(fn, ms) { const t = { fn, at: clock + ms }; timers.push(t); return t; }
function fakeClearTimeout(t) { const i = timers.indexOf(t); if (i >= 0) timers.splice(i, 1); }
function advance(ms) {
  clock += ms;
  for (const t of timers.slice()) {
    if (t.at <= clock) { timers.splice(timers.indexOf(t), 1); t.fn(); }
  }
}
const quietConsole = { warn() {}, log() {} };

const vm = factory(quietConsole, fakeSetTimeout, fakeClearTimeout, FakeDate);

// 补上 data 初始值（与 index.js data() 里的一致）
Object.assign(vm, {
  fullscreen: false, imgUrl: 'file:///a.jpg', fsScale: 1, fsX: 0, fsY: 0,
  fsTimer: null, fsDrag: null, fsSuppress: false, fsMoved: false, fsLastMove: 0,
  fsStartX: 0, fsStartY: 0, fsStartSet: false, fsStartT: 0, fsSawTouch: false,
  fsSupTimer: null, fsZoomText: '', fsCanvasStyle: '', fsOpenT: 0,
});
vm.clampFs = function () { this.updateFsText(); };

function touch(x, y) { return { changedTouches: [{ pageX: x, pageY: y }], touches: [{ pageX: x, pageY: y }] }; }

let fails = 0;
function check(name, cond) {
  if (!cond) { fails++; console.log('❌ ' + name); } else { console.log('✅ ' + name); }
}

// 场景 1：滑动（横向 120px）后设备补发一次 click -> 不能关闭
vm.openFullscreen();
vm.onFsTouchStart(touch(300, 400));
advance(6);
vm.onFsTouchMove(touch(360, 400));
advance(6);
vm.onFsTouchMove(touch(420, 400));
advance(6);
vm.onFsTouchEnd(touch(420, 400));
check('滑动后 fsMoved 置位过', vm.fsLastMove > 0);
vm.onFsStageClick();                  // 设备立刻补发的 click
check('滑动后的合成 click 不关闭预览（立即）', vm.fullscreen === true);
advance(1200);
vm.onFsStageClick();                  // 迟到的 click（>900ms）
check('迟到 click 也不关闭预览', vm.fullscreen === true);
advance(5);
vm.onFsStageClick();                  // 更晚的 click（touch 模式下一律不关）
check('touch 模式下任意 click 都不关闭', vm.fullscreen === true);

// 场景 2：轻点（无位移）-> 关闭
vm.closeFullscreen();
vm.openFullscreen();
vm.onFsTouchStart(touch(500, 500));
advance(80);
vm.onFsTouchEnd(touch(500, 500));
check('轻点（<700ms 无位移）关闭预览', vm.fullscreen === false);
vm.onFsStageClick();
check('关闭后 click 不会重开', vm.fullscreen === false);

// 场景 3：长按（>700ms 无位移）-> 不关闭
vm.openFullscreen();
vm.onFsTouchStart(touch(500, 500));
advance(1500);
vm.onFsTouchEnd(touch(500, 500));
check('长按 1.5s 不关闭预览', vm.fullscreen === true);

// 场景 4：固件不派发 touchmove，只靠 touchend 落点也能识别滑动
vm.closeFullscreen();
vm.openFullscreen();
vm.onFsTouchStart(touch(200, 700));
advance(60);
vm.onFsTouchEnd(touch(300, 700));     // 100px 位移，但中间没有 touchmove
check('无 touchmove 时 touchend 落点兜底判为滑动', vm.fullscreen === true);

// 场景 5：复位后重新进预览，旧抑制标记不得残留
vm.closeFullscreen();
vm.openFullscreen();
check('重开后 fsSuppress 已清', vm.fsSuppress === false);
vm.onFsTouchStart(touch(400, 400));
advance(50);
vm.onFsTouchEnd(touch(400, 400));
check('重开后的第一次轻点仍能关闭', vm.fullscreen === false);

// 场景 6：完全没有 touch 事件的环境，click 兜底关闭（但要避开刚打开的 500ms 保护期）
vm.openFullscreen();
vm.fsSawTouch = false;
vm.onFsStageClick();
check('刚打开 500ms 内的 click 被吞掉（防止开图那一下立刻关）', vm.fullscreen === true);
advance(600);
vm.onFsStageClick();
check('无 touch 环境 click 可关闭（兜底）', vm.fullscreen === false);

console.log(fails === 0 ? '\nALL PASS' : '\n' + fails + ' FAILED');
process.exit(fails === 0 ? 0 : 1);
