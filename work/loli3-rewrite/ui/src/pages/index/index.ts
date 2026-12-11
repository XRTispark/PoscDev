// 计算器页 —— 表面是普通四则运算计算器，实为桌面启动器入口。
// 输入 1–12 位数字口令（须与设置页保存的 entrySecret 一致）后按 "=" 解锁并进入桌面。
// 无口令时按 "=" 直接进入桌面（首次使用）。
// 全部逻辑用 method + 字符串状态机实现，不依赖任何原生模块 / DOM。

import { defineComponent } from 'vue';
import { store, theme, fontSize } from '../../utils/store';

export type indexOptions = {};

// 仅四则运算的安全求值：把表达式切成数字与运算符两段，逐项累计，避免 eval。
function calc(expr: string): string {
  const tokens = expr.match(/(\d+\.?\d*|[+\-*/])/g);
  if (!tokens || tokens.length === 0) return '0';
  let total = parseFloat(tokens[0]);
  if (isNaN(total)) return '错误';
  for (let i = 1; i < tokens.length; i += 2) {
    const op = tokens[i];
    const num = parseFloat(tokens[i + 1]);
    if (isNaN(num)) return '错误';
    if (op === '+') total += num;
    else if (op === '-') total -= num;
    else if (op === '*') total *= num;
    else if (op === '/') {
      if (num === 0) return '错误';
      total /= num;
    } else return '错误';
  }
  if (!isFinite(total)) return '错误';
  const r = Math.round(total * 100000000) / 100000000;
  return String(r);
}

const KEYS: string[][] = [
  ['C', '(', ')', '/'],
  ['7', '8', '9', '*'],
  ['4', '5', '6', '-'],
  ['1', '2', '3', '+'],
  ['0', '.', '⌫', '=']
];

const index = defineComponent({
  data() {
    const t = theme();
    return {
      $page: {} as FalconPage<indexOptions>,
      expr: '0',
      hint: '',
      keys: KEYS,
      ready: false,
      bg: t.bg,
      card: t.card,
      textColor: t.text,
      subColor: t.sub,
      accentColor: t.accent,
      keyBg: t.key,
      opBg: t.op,
      dispSize: fontSize() + 18,
      keySize: fontSize() + 6
    };
  },

  methods: {
    syncTheme() {
      const t = theme();
      this.bg = t.bg;
      this.card = t.card;
      this.textColor = t.text;
      this.subColor = t.sub;
      this.accentColor = t.accent;
      this.keyBg = t.key;
      this.opBg = t.op;
      this.dispSize = fontSize() + 18;
      this.keySize = fontSize() + 6;
    },
    isOp(k: string): boolean {
      return k === '/' || k === '*' || k === '-' || k === '+' || k === '=';
    },
    isCtrl(k: string): boolean {
      return k === 'C' || k === '⌫' || k === '(' || k === ')';
    },
    onKey(k: string) {
      this.hint = '';
      if (k === 'C') { this.expr = '0'; return; }
      if (k === '⌫') {
        this.expr = this.expr.length <= 1 ? '0' : this.expr.slice(0, -1);
        return;
      }
      if (k === '=') { this.onEquals(); return; }
      const last = this.expr.slice(-1);
      const lastIsOp = /[+\-*/]/.test(last);
      if (/[+\-*/]/.test(k) && lastIsOp) return;   // 不连续运算符
      if (this.expr === '0' && /[0-9]/.test(k)) this.expr = k;
      else if (this.expr === '0' && k === '(') this.expr = k;
      else this.expr += k;
    },
    onEquals() {
      // 先按计算器求值（用于显示），再判断是否是解锁口令
      const isPureSecret = /^\d{1,12}$/.test(this.expr);
      const secret = store.get('entrySecret');
      const result = calc(this.expr);
      if (isPureSecret && secret !== '' && this.expr === secret) {
        store.set('unlocked', '1');
        this.expr = '0';
        this.hint = '已解锁';
        $falcon.navTo('desktop', {});
        return;
      }
      if (isPureSecret && secret === '') {
        // 尚未设置口令：首次按数字 + = 直接进入桌面
        store.set('unlocked', '1');
        this.expr = '0';
        $falcon.navTo('desktop', {});
        return;
      }
      this.expr = result;
      if (isPureSecret && secret !== '') this.hint = '口令错误';
    },
    openSettings() {
      if (store.get('unlocked') !== '1' && store.get('entrySecret') !== '') {
        this.hint = '请先输入解锁口令';
        return;
      }
      $falcon.navTo('settings', {});
    },
    goDesktop() {
      // 已解锁时提供一个直接回桌面的入口
      if (store.get('unlocked') === '1') {
        this.expr = '0';
        $falcon.navTo('desktop', {});
      } else {
        this.hint = '输入解锁口令后按 =';
      }
    },
    // BasePage.onShow() 会调用 $root.onShow()（$root 即本 Vue 实例）
    onShow() {
      store.init().then(() => { this.syncTheme(); });
    }
  },

  mounted() {
    store.init().then(() => { this.ready = true; this.syncTheme(); });
  }
});

export default index;
