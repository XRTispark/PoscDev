<template>
    <div class="page" :style="{backgroundColor: bg}">
        <div class="topbar">
            <text class="title" :style="{color: textColor}">课程表</text>
            <text class="action" :style="{color: accent}" @click="back">返回</text>
        </div>
        <div class="body">
            <text class="hint" :style="{color: sub}">本页待开发</text>
            <text class="desc" :style="{color: sub}">占位实现：用于解除构建阻塞，后续按 §七 顺序替换为真实功能</text>
        </div>
    </div>
</template>

<style lang="less" scoped>
@import url('timetable.less');
</style>

<script>
import timetable from './timetable';
export default timetable;
</script>