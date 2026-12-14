# -*- coding: utf-8 -*-
"""从既有 atoms.json（0_5_63，与 0_5_64 的 index.js.bin 逐字节相同）抽取 13 个应用的功能线索。"""
import json, re, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

A = json.load(open(r'E:\A CODING\LoliCVi\.analysis\atoms.json', encoding='utf-8'))
print('FILES:', {k: len(v) for k, v in A.items()})

idx = A.get('index.js.bin', [])
print('\n### index.js.bin atoms:', len(idx))

# 1) routes / page ids
print('\n=== ROUTE-LIKE ATOMS (apps_/tools_/pages_/_page) ===')
for i, s in enumerate(idx):
    if re.search(r'(apps_|tools_|pages?/|_page|_route|route)', s) and len(s) < 60:
        print(f'  {i}: {s}')

# 2) URLs / endpoints
print('\n=== URL / ENDPOINT ATOMS ===')
seen = set()
for i, s in enumerate(idx):
    if ('http' in s or '.loliyc' in s or 'wss' in s or '/api/' in s) and len(s) < 120:
        if s not in seen:
            seen.add(s); print(f'  {i}: {s}')

# 3) app keyword contexts
APPS = {
    'QQ': ['QQ', 'qq', 'NapCat', 'accessToken', 'qqgw', 'tesbin', '消息', '联系人', '群', '聊天', '发送', '撤回', '好友'],
    '文件管理': ['文件', '回收站', 'loli-frame-trash', '目录', '路径', '重命名', '删除', '复制', '移动', 'amr', '安装', '存储', '粘贴'],
    'Chaty': ['Chaty', 'chaty', '对话', '会话', 'prompt', '系统提示', '模型', 'temperature'],
    '应用商店': ['应用商店', '商店', '下载', '安装', '更新', '版本', '卸载', '榜单', '推荐'],
    '相机': ['相机', '拍照', 'camera', '摄像', '快门', '预览', '闪光灯'],
    '相册': ['相册', 'gallery', '图片', '照片', '浏览', '缩略图'],
    '课程表': ['课程', '课表', 'timetable', '星期', '周', '节', '上课', '教室', '老师', '第.*节'],
    '工具箱': ['工具', 'toolbox', '换算', '单位', '计算器', '计时', '秒表', '随机数', '手电', '指南针'],
    'CC远程': ['远程', 'yuanchengkongzhi', 'remote', '控制', '投屏', '被控'],
    '笔上AI': ['笔上 AI', 'assis', '助手', 'AI', 'qwen', 'deepseek', 'thinking', 'vl-plus', '思考'],
    '哔哩': ['哔哩', 'bili', 'B站', '视频', '投币', '点赞', '收藏', '弹幕', 'UP', '分区', '推荐', 'wbi', 'GenWebTicket', '历史'],
    '音乐': ['音乐', 'music', '播放', '歌词', '歌单', '暂停', '下一首', '进度', '专辑', '歌手'],
    '小说': ['小说', 'novel', '阅读', '章节', '书架', '翻页', '书城', '正文', '目录', '书签'],
}
for app, kws in APPS.items():
    print(f'\n=== {app} ===')
    hits = []
    pat = re.compile('|'.join(re.escape(k) for k in kws))
    for i, s in enumerate(idx):
        if pat.search(s) and len(s) < 80:
            hits.append((i, s))
    for i, s in hits[:40]:
        print(f'  {i}: {s}')
    if len(hits) > 40:
        print(f'  ... ({len(hits)-40} more)')
    print(f'  [total {len(hits)}]')
