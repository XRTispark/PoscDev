// 课程表 页 —— P0-A 占位实现（仅用于解除构建阻塞，无业务逻辑）。
// 替换为真实功能时，保持本文件导出一个 defineComponent 对象、由同名 .vue 引入即可。

import { defineComponent } from 'vue';
import { theme } from '../../utils/store';

export type timetableOptions = {};

const timetable = defineComponent({
  data() {
    const t = theme();
    return {
      $page: {} as FalconPage<timetableOptions>,
      bg: t.bg,
      textColor: t.text,
      sub: t.sub,
      accent: t.accent
    };
  },
  methods: {
    back() {
      // 与 settings.ts / desktop.ts 同一写法：返回桌面（本工程已验证可用）
      $falcon.navTo('desktop', {});
    },
    // BasePage.onShow() 会调用 $root.onShow()
    onShow() {
      // 占位页无刷新逻辑
    }
  },
  mounted() {
    // 与 settings.ts 同构：物理返回键回桌面
    try {
      this.$page.$npage.setSupportBack(true);
      this.$page.$npage.on('backpressed', this.back);
    } catch (e) { console.warn(e); }
  },
  beforeDestroy() {
    try {
      this.$page.$npage.off('backpressed', this.back);
    } catch (e) { console.warn(e); }
  }
});

export default timetable;
