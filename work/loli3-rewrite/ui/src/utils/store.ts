// 跨页持久化封装：只走 falcon jsapi.storage（key 与 data 均为 string）。
// 在设备 QuickJS 上 Promise 可用；全部用 then/catch，不依赖顶层 await。
// 每个页面是独立 JS 上下文，CACHE 可能不共享，因此 init() 每次都从持久化重读，
// 保证设置页改动能被其它页的 onShow 立刻看到。

type Dict = { [key: string]: string };

const DEFAULTS: Dict = {
  entrySecret: "",          // 计算器解锁口令（空 = 未设置）
  desktopEntrySecret: "",   // 桌面入口口令（空 = 未设置）
  unlocked: "0",           // 本次会话是否已解锁
  accent: "moon",          // moon | sand | lilac
  font: "noto",            // noto | classic
  motion: "1",             // 动画效果
  orientation: "portrait"  // portrait | landscape
};

const CACHE: Dict = Object.assign({}, DEFAULTS);

function readAll(): Promise<Dict> {
  const result: Dict = Object.assign({}, DEFAULTS);
  const keys = Object.keys(DEFAULTS);
  return Promise.all(
    keys.map((k) =>
      $falcon.jsapi.storage.getStorage({ key: k })
        .then((r: any) => {
          if (r && r.data !== undefined && r.data !== null && r.data !== "") {
            result[k] = String(r.data);
          }
        })
        .catch(() => {})
    )
  ).then(() => {
    for (const k of keys) CACHE[k] = result[k];
    return result;
  });
}

export const store = {
  // 总是重读，用于页面 onShow 时跨页同步
  init(): Promise<Dict> {
    return readAll();
  },
  get(k: string): string {
    return CACHE[k] !== undefined ? CACHE[k] : (DEFAULTS[k] || "");
  },
  set(k: string, v: string): Promise<any> {
    CACHE[k] = String(v);
    return $falcon.jsapi.storage.setStorage({ key: k, data: String(v) }).catch(() => {});
  },
  // 应用自定义数据：直接读写持久化，不经过 CACHE/DEFAULTS，
  // 保证跨页面、跨重启都能拿到（13 个应用各自的数据都走这两个方法）。
  load(k: string): Promise<string> {
    return $falcon.jsapi.storage.getStorage({ key: k })
      .then((r: any) => (r && r.data !== undefined && r.data !== null) ? String(r.data) : "")
      .catch(() => "");
  },
  save(k: string, v: string): Promise<any> {
    return $falcon.jsapi.storage.setStorage({ key: k, data: String(v) }).catch(() => {});
  },
  isUnlocked(): boolean { return CACHE.unlocked === "1"; },
  defaults(): Dict { return Object.assign({}, DEFAULTS); }
};

export type Theme = { bg: string; card: string; text: string; sub: string; accent: string; key: string; op: string };

export const THEMES: { [key: string]: Theme } = {
  moon:  { bg: "#f5f5f2", card: "#ffffff", text: "#1c1c1e", sub: "#8a8a8e", accent: "#a1a1ad", key: "#ffffff", op: "#e8e8ea" },
  sand:  { bg: "#f7f1e6", card: "#fffaf0", text: "#3a3226", sub: "#9a8b73", accent: "#c08a5a", key: "#fff6e6", op: "#efe2cc" },
  lilac: { bg: "#f3f0f8", card: "#fbf9ff", text: "#2e2840", sub: "#8e86a3", accent: "#9b8bc4", key: "#f4efff", op: "#e6def5" }
};

export function theme(): Theme {
  return THEMES[CACHE.accent] || THEMES.moon;
}

export function fontSize(): number {
  return CACHE.font === "classic" ? 20 : 22;
}
