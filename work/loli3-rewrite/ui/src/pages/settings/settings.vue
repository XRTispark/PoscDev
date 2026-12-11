<template>
    <div class="page" :style="{backgroundColor: bg}">
        <div class="topbar">
            <text class="title" :style="{color: textColor, fontSize: titleSize + 'px'}">设置</text>
            <text class="action" :style="{color: accentColor}" @click="lock">回到计算器</text>
        </div>

        <text class="hint" :style="{color: accentColor}">{{ hint }}</text>

        <scroller class="body" scroll-direction="vertical" :show-scrollbar="true">
            <div class="section">
                <text class="section-title" :style="{color: accentColor}">桌面入口</text>
                <text class="desc" :style="{color: subColor, fontSize: bodySize + 'px'}">更改计算器中的解锁口令 · 1–12 位数字</text>
                <div class="row">
                    <input class="input" type="number" v-model="secretInput" placeholder="输入 1–12 位数字口令" />
                </div>
                <div class="row">
                    <text class="btn" :style="{backgroundColor: accentColor}" @click="setSecret">保存口令</text>
                    <text class="btn" :style="{backgroundColor: opBg}" @click="clearSecret">清除</text>
                </div>
            </div>

            <div class="section">
                <text class="section-title" :style="{color: accentColor}">强调色</text>
                <div class="row">
                    <text class="btn" :style="{backgroundColor: accent==='moon'?accentColor:card, color: accent==='moon'?'#ffffff':textColor}" @click="chooseAccent('moon')">月光灰</text>
                    <text class="btn" :style="{backgroundColor: accent==='sand'?accentColor:card, color: accent==='sand'?'#ffffff':textColor}" @click="chooseAccent('sand')">暖砂</text>
                    <text class="btn" :style="{backgroundColor: accent==='lilac'?accentColor:card, color: accent==='lilac'?'#ffffff':textColor}" @click="chooseAccent('lilac')">淡紫</text>
                </div>
            </div>

            <div class="section">
                <text class="section-title" :style="{color: accentColor}">界面字体</text>
                <div class="row">
                    <text class="btn" :style="{backgroundColor: font==='noto'?accentColor:card, color: font==='noto'?'#ffffff':textColor}" @click="chooseFont('noto')">Noto Sans</text>
                    <text class="btn" :style="{backgroundColor: font==='classic'?accentColor:card, color: font==='classic'?'#ffffff':textColor}" @click="chooseFont('classic')">经典字体</text>
                </div>
            </div>

            <div class="section">
                <text class="section-title" :style="{color: accentColor}">动画效果</text>
                <text class="desc" :style="{color: subColor, fontSize: bodySize + 'px'}">页面切换与触摸反馈</text>
                <div class="row">
                    <text class="btn" :style="{backgroundColor: motion==='1'?accentColor:card, color: motion==='1'?'#ffffff':textColor}" @click="toggleMotion">{{ motion==='1' ? '已开启' : '已关闭' }}</text>
                </div>
            </div>

            <div class="section">
                <text class="section-title" :style="{color: accentColor}">桌面方向</text>
                <text class="desc" :style="{color: subColor, fontSize: bodySize + 'px'}">竖屏桌面、哔哩与小说</text>
                <div class="row">
                    <text class="btn" :style="{backgroundColor: card, color: textColor}" @click="toggleOrientation">{{ orientation==='portrait' ? '竖屏' : '横屏' }}</text>
                </div>
            </div>

            <div class="section">
                <text class="section-title" :style="{color: accentColor}">账户</text>
                <text class="desc" :style="{color: subColor, fontSize: bodySize + 'px'}">尚未连接账户 · 当前为普通账户</text>
                <text class="desc" :style="{color: subColor, fontSize: bodySize + 'px'}">会员状态待确认 · 管理账户 / 刷新状态</text>
            </div>

            <div class="section">
                <text class="section-title" :style="{color: accentColor}">设备</text>
                <text class="desc" :style="{color: subColor, fontSize: bodySize + 'px'}">设备信息 · 设备存储 · 运行内存</text>
                <text class="desc" :style="{color: subColor, fontSize: bodySize + 'px'}">网络、蓝牙、声音与显示</text>
                <text class="desc" :style="{color: subColor, fontSize: bodySize + 'px'}">Loli · 让小屏幕，也有好体验</text>
            </div>
        </scroller>

        <div class="footbar">
            <text class="foot" :style="{color: subColor}" @click="back">返回桌面</text>
        </div>
    </div>
</template>

<style lang="less" scoped>
@import url('settings.less');
</style>

<script>
import settings from './settings';
export default settings;
</script>
