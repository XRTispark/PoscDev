<template>
    <div class="page" :style="{backgroundColor: bg}">
        <div class="topbar">
            <text class="title" :style="{color: textColor}">计算器</text>
            <text class="gear" :style="{color: accentColor}" @click="openSettings">设置</text>
        </div>

        <div class="display" :style="{backgroundColor: card}">
            <text class="expr" :style="{color: textColor, fontSize: dispSize + 'px'}">{{ expr }}</text>
            <text class="hint" :style="{color: accentColor}">{{ hint }}</text>
        </div>

        <div class="pad">
            <div class="row" v-for="(row, ri) in keys" :key="ri">
                <text class="key"
                      v-for="(k, ki) in row" :key="ki"
                      :style="{backgroundColor: isOp(k)?opBg:keyBg, color: isCtrl(k)?subColor:textColor, fontSize: keySize + 'px'}"
                      @click="onKey(k)">{{ k }}</text>
            </div>
        </div>

        <div class="footbar">
            <text class="foot" :style="{color: subColor}" @click="goDesktop">Loli · 让小屏幕，也有好体验</text>
        </div>
    </div>
</template>

<style lang="less" scoped>
@import url('index.less');
</style>

<script>
import index from './index';
export default index;
</script>
