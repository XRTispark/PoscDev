<template>
  <div class="page" @click="onClick">
    <text class="title">{{ message }}</text>
    <text class="sub">点击屏幕测试</text>
  </div>
</template>

<script>
var __indexComponent = {
  name: 'index',
  data: function() {
    return {
      message: 'CVI移植工具 v1.0',
      counter: 0
    }
  },
  methods: {
    onClick: function() {
      var self = this
      self.counter++
      self.message = '点击 ' + self.counter + ' 次'
    }
  },
  mounted: function() {
    var self = this
    // 启动后延迟扫描
    setTimeout(function() {
      self.message = '已就绪，点击开始'
    }, 500)
  }
}

export default __indexComponent
</script>

<style lang="less" scoped>
.page {
  width: 100%;
  height: 100%;
  flex-direction: column;
  background-color: #1a1a2e;
  align-items: center;
  justify-content: center;
}

.title {
  font-size: 24px;
  font-weight: 700;
  color: #e94560;
}

.sub {
  margin-top: 20px;
  font-size: 16px;
  color: #bdc3c7;
}
</style>
