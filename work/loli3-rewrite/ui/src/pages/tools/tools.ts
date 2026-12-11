// 工具箱 页 —— P0-A 占位实现（仅用于解除构建阻塞，无业务逻辑）。
// 替换为真实功能时，保持本文件导出一个 defineComponent 对象、由同名 .vue 引入即可。

import { defineComponent } from 'vue';
import { theme } from '../../utils/store';

export type toolsOptions = {};

const tools = defineComponent({
  data() {
    const t = theme();
    return {
      $page: {} as FalconPage<toolsOptions>,
      bg: t.bg,
      textColor: t.text,
      sub: t.sub,
      accent: t.accent
    };
  },
  methods: {
    back() {
      this.$page.$falcon.closePageByName('tools');
    }
  },
  onShow() {
    // 占位页无刷新逻辑
  }
});

export default tools;