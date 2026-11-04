<template>
  <div class="page">
    <div class="hud" @click="run">
      <text class="hud-text">点击运行</text>
    </div>
    <text class="out">{{ output }}</text>
  </div>
</template>

<script>
// ===== 用户代码从这里开始 =====
__USER_JS__
// ===== 用户代码到这里结束 =====

export default {
  name: 'index',
  data() {
    return {
      output: '就绪'
    }
  },
  methods: {
    run() {
      const self = this
      try {
        self.output = String(main())
      } catch (e) {
        self.output = '出错: ' + e
      }
    }
  }
}
</script>

<style lang="less" scoped>
@import "base.less";

.page {
  width: 100%;
  height: 100%;
  flex-direction: column;
  background-color: #101010;
  align-items: center;
  justify-content: center;
}

.hud {
  width: 400px;
  height: 80px;
  background-color: #d03030;
  border-radius: 12px;
  align-items: center;
  justify-content: center;
}

.hud-text {
  font-size: 32px;
  color: #FFFFFF;
  font-weight: 700;
}

.out {
  margin-top: 30px;
  font-size: 26px;
  color: #dddddd;
}
</style>