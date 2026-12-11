// 桌面页 —— 14 个图标的启动器网格。
// 图标与标签顺序对齐原包 atoms(2998-3024) / assets/runtime/assets/desktop/。
// 13 个应用 + 系统设置 均通过 APP_ROUTES 导航到对应重写页。
// 「回到计算器」= 原包 loliLock：隐藏桌面并清除当前算式（解锁状态归零）。

import { defineComponent } from 'vue';
import { store, theme, fontSize } from '../../utils/store';

export type desktopOptions = {};

// 与 desktop.vue 内联 require 数组顺序严格一致
const APP_LABELS: string[] = [
  '笔上 QQ', '文件管理', 'Chaty', '应用商店', '相机', '相册', '课程表',
  '工具箱', 'CC 远程', '笔上 AI', '哔哩', '音乐', '小说', '系统设置'
];

// 13 个应用 + 设置页，索引与 APP_LABELS / desktop.vue 的 onApp(N) 一致
const APP_ROUTES: string[] = [
  'qq', 'files', 'chaty', 'shop', 'camera', 'gallery', 'timetable',
  'tools', 'remote', 'ai', 'bili', 'music', 'novel', 'settings'
];

const desktop = defineComponent({
  data() {
    const t = theme();
    return {
      $page: {} as FalconPage<desktopOptions>,
      labels: APP_LABELS,
      hint: '',
      bg: t.bg,
      card: t.card,
      textColor: t.text,
      subColor: t.sub,
      accentColor: t.accent,
      labelSize: fontSize() - 8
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
      this.labelSize = fontSize() - 8;
    },
    onApp(i: number) {
      this.hint = '';
      const route = APP_ROUTES[i];
      if (!route) { return; }
      $falcon.navTo(route, {});
    },
    goSettings() {
      $falcon.navTo('settings', {});
    },
    lock() {
      // 隐藏桌面并清除当前算式：解锁状态归零，回计算器页
      store.set('unlocked', '0');
      this.hint = '';
      $falcon.navTo('index', {});
    },
    // BasePage.onShow() 调用 $root.onShow()（$root 即本组件实例）
    onShow() {
      store.init().then(() => { this.syncTheme(); });
    }
  },

  mounted() {
    store.init().then(() => { this.syncTheme(); });
  }
});

export default desktop;
