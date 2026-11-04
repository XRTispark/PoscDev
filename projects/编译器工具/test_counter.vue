<template>
  <div class="page">
    <div class="btn" @click="add">
      <text class="btn-text">点我 +1</text>
    </div>
    <text class="cnt">计数: {{ count }}</text>
  </div>
</template>

<script>
export default {
  name: 'index',
  data() {
    return {
      count: 0
    }
  },
  methods: {
    add() {
      this.count = this.count + 1
    }
  }
}
</script>

<style lang="less" scoped>
@import "base.less";

.page {
  width: 100%;
  height: 100%;
  background-color: #102030;
  align-items: center;
  justify-content: center;
}

.btn {
  width: 300px;
  height: 100px;
  background-color: #d03030;
  border-radius: 14px;
  align-items: center;
  justify-content: center;
}

.btn-text {
  font-size: 36px;
  color: #FFFFFF;
  font-weight: 700;
}

.cnt {
  margin-top: 30px;
  font-size: 30px;
  color: #FFD700;
}
</style>