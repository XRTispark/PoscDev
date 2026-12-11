// 设置页 —— 复刻原包 loliSettings 分组：桌面入口 / 界面字体 / 强调色 / 动画效果 / 桌面方向 / 账户 / 设备。
// 纯 falcon jsapi.storage 持久化，不依赖任何原生模块。
// 文案直接取自原包 atoms(9340-9409 / 9690-9693)。

import { defineComponent } from 'vue';
import { store, theme, fontSize } from '../../utils/store';

export type settingsOptions = {};

const settings = defineComponent({
  data() {
    const t = theme();
    return {
      $page: {} as FalconPage<settingsOptions>,
      secretInput: '',
      hint: '',
      accent: 'moon',
      font: 'noto',
      motion: '1',
      orientation: 'portrait',
      bg: t.bg,
      card: t.card,
      textColor: t.text,
      subColor: t.sub,
      accentColor: t.accent,
      opBg: t.op,
      bodySize: fontSize() - 4,
      titleSize: fontSize() + 2
    };
  },

  methods: {
    sync() {
      this.accent = store.get('accent');
      this.font = store.get('font');
      this.motion = store.get('motion');
      this.orientation = store.get('orientation');
      const t = theme();
      this.bg = t.bg;
      this.card = t.card;
      this.textColor = t.text;
      this.subColor = t.sub;
      this.accentColor = t.accent;
      this.bodySize = fontSize() - 4;
      this.titleSize = fontSize() + 2;
    },
    setSecret() {
      const s = this.secretInput.trim();
      if (!/^\d{1,12}$/.test(s)) {
        this.hint = '口令需为 1–12 位数字';
        return;
      }
      store.set('entrySecret', s);
      store.set('desktopEntrySecret', s);
      this.hint = '入口口令已更新';
      this.secretInput = '';
    },
    clearSecret() {
      store.set('entrySecret', '');
      store.set('desktopEntrySecret', '');
      this.hint = '已清除口令（按 = 直接进入桌面）';
    },
    chooseAccent(v: string) {
      store.set('accent', v);
      this.hint = '强调色已更新';
      this.sync();
    },
    chooseFont(v: string) {
      store.set('font', v);
      this.hint = v === 'classic' ? '经典字体' : 'Noto Sans · 中文清晰度优化已启用';
      this.sync();
    },
    toggleMotion() {
      store.set('motion', this.motion === '1' ? '0' : '1');
      this.sync();
    },
    toggleOrientation() {
      store.set('orientation', this.orientation === 'portrait' ? 'landscape' : 'portrait');
      this.sync();
    },
    back() {
      $falcon.navTo('desktop', {});
    },
    lock() {
      // 隐藏桌面并清除当前算式
      store.set('unlocked', '0');
      $falcon.navTo('index', {});
    },
    onShow() {
      store.init().then(() => { this.sync(); });
    }
  },

  mounted() {
    store.init().then(() => { this.sync(); });
    // 与 about.ts 同构：back 键返回桌面
    try {
      this.$page.$npage.setSupportBack(true);
      this.$page.$npage.on('backpressed', this.back);
    } catch (e) { console.log(e); }
  },

  beforeDestroy() {
    try {
      this.$page.$npage.off('backpressed', this.back);
    } catch (e) { console.log(e); }
  }
});

export default settings;
