<template>
    <div class="page" :style="{backgroundColor: bg}">
        <div class="topbar">
            <text class="title" :style="{color: textColor}">桌面</text>
            <text class="action" :style="{color: accentColor}" @click="lock">回到计算器</text>
        </div>
        <text class="desc" :style="{color: subColor}">隐藏桌面并清除当前算式</text>
        <text class="hint" :style="{color: accentColor}">{{ hint }}</text>

        <scroller class="grid" scroll-direction="vertical" :show-scrollbar="true">
            <div class="grid-inner">
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(0)">
                    <image class="icon" resize="contain" :src="require('./images/qq2.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">笔上 QQ</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(1)">
                    <image class="icon" resize="contain" :src="require('./images/files1.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">文件管理</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(2)">
                    <image class="icon" resize="contain" :src="require('./images/chaty1.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">Chaty</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(3)">
                    <image class="icon" resize="contain" :src="require('./images/shop2.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">应用商店</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(4)">
                    <image class="icon" resize="contain" :src="require('./images/xj1.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">相机</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(5)">
                    <image class="icon" resize="contain" :src="require('./images/xc1.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">相册</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(6)">
                    <image class="icon" resize="contain" :src="require('./images/timetable1.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">课程表</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(7)">
                    <image class="icon" resize="contain" :src="require('./images/tools0.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">工具箱</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(8)">
                    <image class="icon" resize="contain" :src="require('./images/yuanchengkongzhi.icon.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">CC 远程</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(9)">
                    <image class="icon" resize="contain" :src="require('./images/assis0.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">笔上 AI</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(10)">
                    <image class="icon" resize="contain" :src="require('./images/bili5.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">哔哩</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(11)">
                    <image class="icon" resize="contain" :src="require('./images/music1.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">音乐</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(12)">
                    <image class="icon" resize="contain" :src="require('./images/novel.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">小说</text>
                </div>
                <div class="cell" :style="{backgroundColor: card}" @click="onApp(13)">
                    <image class="icon" resize="contain" :src="require('./images/settings1.png')" />
                    <text class="label" :style="{color: textColor, fontSize: labelSize + 'px'}">系统设置</text>
                </div>
            </div>
        </scroller>

        <div class="footbar">
            <text class="foot" :style="{color: subColor}" @click="goSettings">Loli · 让小屏幕，也有好体验</text>
        </div>
    </div>
</template>

<style lang="less" scoped>
@import url('desktop.less');
</style>

<script>
import desktop from './desktop';
export default desktop;
</script>
