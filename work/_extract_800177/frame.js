import { browserPlayer } from 'browser';
import globalModule from 'global';

const DEFAULT_URL = 'https://m.baidu.com/';
const DEFAULT_VIEWPORT = '960x266';
const DEFAULT_ROTATION = 270;
const DEFAULT_DRM_MODE = '480x960';
const DEFAULT_BROWSER_MODE = 'native';

const ROTATE_270_MODE = 'rotate270';
const ROTATE_MODE_DELTA = 270;
const HARD_FALLBACK_DISPLAY = {
  panelSize: DEFAULT_VIEWPORT,
  drmMode: DEFAULT_DRM_MODE,
  rotation: DEFAULT_ROTATION,
};

function normalizeBrowserMode(value) {
  const mode = `${value || ''}`;
  return mode === ROTATE_270_MODE ? ROTATE_270_MODE : DEFAULT_BROWSER_MODE
}

function normalizeRotationValue(value, fallback) {
  const rotation = Number(value);
  if (rotation === 0 || rotation === 90 || rotation === 180 || rotation === 270) return rotation
  return fallback
}

function rotateByDelta(rotation, delta) {
  return normalizeRotationValue((Number(rotation) + Number(delta)) % 360, normalizeRotationValue(rotation, 0))
}

function parseSizeSpec(value) {
  if (!value) return null
  if (typeof value === 'object') {
    const width = Math.round(Number(value.width));
    const height = Math.round(Number(value.height));
    if (width >= 64 && height >= 64 && width <= 4096 && height <= 4096) {
      return { width, height }
    }
    return null
  }
  const match = `${value}`.trim().match(/^(\d+)\s*[xX,]\s*(\d+)$/);
  if (!match) return null
  const width = Math.round(Number(match[1]));
  const height = Math.round(Number(match[2]));
  if (width < 64 || height < 64 || width > 4096 || height > 4096) return null
  return { width, height }
}

function sizeSpec(size) {
  return size && size.width > 0 && size.height > 0 ? `${size.width}x${size.height}` : ''
}

function normalizeForRotation(size, rotation) {
  if (!size) return null
  const rotated = Number(rotation) === 90 || Number(rotation) === 270;
  if (rotated && size.width < size.height) {
    return { width: size.height, height: size.width }
  }
  return { width: size.width, height: size.height }
}

function parseSystemDisplayConfig(raw) {
  if (!raw) return null
  let config = raw;
  if (typeof raw === 'string') {
    try {
      config = JSON.parse(raw);
    } catch (err) {
      console.warn(`parse system display config failed ${err}`);
      return null
    }
  }
  return config && typeof config === 'object' ? config : null
}

function aspectDistance(a, b) {
  if (!a || !b || !a.width || !a.height || !b.width || !b.height) return 0
  const ratioA = a.width / a.height;
  const ratioB = b.width / b.height;
  if (!ratioA || !ratioB) return 0
  return Math.abs(ratioA - ratioB) / ratioB
}

function sameSize(a, b) {
  return !!(a && b && a.width === b.width && a.height === b.height)
}

function isDrmTransportSize(size, drmSize) {
  return !!(size && drmSize && sameSize(size, drmSize))
}

function isSwappedDrmSize(size, drmSize) {
  return !!(size && drmSize && size.width === drmSize.height && size.height === drmSize.width)
}

function isLikelyFullResolutionDrm(drmSize) {
  if (!drmSize) return false
  return Math.max(drmSize.width, drmSize.height) >= 1000 &&
    Math.min(drmSize.width, drmSize.height) >= 540
}

function falconEnv() {
  try {
    if (typeof $falcon !== 'undefined' && $falcon && $falcon.env) return $falcon.env
  } catch (err) {
    console.warn(`read falcon env failed ${err}`);
  }
  try {
    if (typeof globalThis !== 'undefined' && globalThis.$falcon && globalThis.$falcon.env) {
      return globalThis.$falcon.env
    }
  } catch (err) {
    console.warn(`read global falcon env failed ${err}`);
  }
  return {}
}

function appMeta() {
  try {
    if (typeof $falcon !== 'undefined' && $falcon && $falcon.__AppClazz && $falcon.__AppClazz.meta) {
      return $falcon.__AppClazz.meta
    }
  } catch (err) {
    console.warn(`read app meta failed ${err}`);
  }
  return {}
}

function keyboardBackendOverride() {
  const props = appMeta().props || {};
  const value = `${props.keyboard_backend || 'auto'}`.toLowerCase();
  return value === 'textarea' || value === 'global' ? value : 'auto'
}

function deviceSkuKey() {
  const env = falconEnv();
  const custom = env && env.custom ? env.custom : {};
  const values = [
    custom.sku,
    custom.product,
    custom.model,
    env.deviceModel,
    env.model,
  ];
  for (let i = 0; i < values.length; i += 1) {
    const value = values[i] ? `${values[i]}`.toLowerCase() : '';
    if (value) return value
  }
  return ''
}

function pickSkuConfig(map) {
  if (!map || typeof map !== 'object') return null
  const sku = deviceSkuKey();
  if (sku) {
    const keys = Object.keys(map);
    for (let i = 0; i < keys.length; i += 1) {
      const key = `${keys[i]}`.toLowerCase();
      if (key !== 'default' && sku.indexOf(key) >= 0) return map[keys[i]]
    }
  }
  return map.default || null
}

function normalizeDisplayConfig(value) {
  const config = value && typeof value === 'object' ? value : {};
  const panel = parseSizeSpec(config.panelSize || config.viewport || config.panel);
  const drm = parseSizeSpec(config.drmMode || config.drm || config.screen);
  const rotation = Number(config.rotation);
  return {
    panelSize: sizeSpec(panel) || HARD_FALLBACK_DISPLAY.panelSize,
    drmMode: sizeSpec(drm) || HARD_FALLBACK_DISPLAY.drmMode,
    rotation: Number.isFinite(rotation) ? rotation : HARD_FALLBACK_DISPLAY.rotation,
  }
}

function dataRootPath() {
  if (typeof $dataDir === 'string' && $dataDir) return $dataDir
  if (typeof $falcon !== 'undefined' && $falcon && typeof $falcon.$dataDir === 'string' && $falcon.$dataDir) {
    return $falcon.$dataDir
  }
  try {
    if (typeof globalThis !== 'undefined' && typeof globalThis.$dataDir === 'string' && globalThis.$dataDir) {
      return globalThis.$dataDir
    }
  } catch (err) {
    console.warn(`read data dir failed ${err}`);
  }
  return '/tmp/wpe-browser-data'
}

function workspacePath(page) {
  if (page && typeof page.$workspace === 'string' && page.$workspace) return page.$workspace
  try {
    if (typeof globalThis !== 'undefined' && typeof globalThis.$workspace === 'string' && globalThis.$workspace) {
      return globalThis.$workspace
    }
  } catch (err) {
    console.warn(`read workspace failed ${err}`);
  }
  if (typeof $falcon !== 'undefined' && $falcon && typeof $falcon.$workspace === 'string' && $falcon.$workspace) {
    return $falcon.$workspace
  }
  if (typeof $workspace === 'string' && $workspace) return $workspace
  const dataRoot = dataRootPath();
  if (dataRoot.slice(-5) === '/data') return dataRoot.slice(0, -5) + '/a'
  return ''
}

function browserDataPath(name) {
  return dataRootPath() + '/browser/' + name
}

function fallbackDisplayConfig() {
  const props = appMeta().props || {};
  const selected = pickSkuConfig(props.browser_display_sku);
  return normalizeDisplayConfig(selected)
}

function readSystemDisplayConfig(browserPlayer) {
  if (!browserPlayer.getSystemDisplayConfig) return null
  try {
    return parseSystemDisplayConfig(browserPlayer.getSystemDisplayConfig() || '')
  } catch (err) {
    console.warn(`read system display config failed ${err}`);
  }
  return null
}

function readDrmMode(browserPlayer, options, fallback) {
  const optionMode = parseSizeSpec(options && options.drmMode);
  if (optionMode) return sizeSpec(optionMode)
  try {
    if (browserPlayer.getDrmScreenSize) {
      const mode = parseSizeSpec(browserPlayer.getDrmScreenSize() || '');
      if (mode) return sizeSpec(mode)
    }
  } catch (err) {
    console.warn(`read drm mode failed ${err}`);
  }
  return fallback.drmMode || DEFAULT_DRM_MODE
}

function rejectPanelCandidate(size, fallbackPanel, drmSize) {
  if (!size) return 'invalid'
  if (isDrmTransportSize(size, drmSize)) return 'drm_transport'
  const distance = aspectDistance(size, fallbackPanel);
  if (distance > 0.30 && isSwappedDrmSize(size, drmSize) && isLikelyFullResolutionDrm(drmSize)) {
    return ''
  }
  if (fallbackPanel && distance > 0.30) return `aspect_conflict_${Math.round(distance * 100)}`
  return ''
}

async function nextTick() {
  return new Promise((resolve) => setTimeout(resolve, 0))
}

async function readHoleSize(component) {
  await nextTick();
  let rectResult = null;
  try {
    const dom = component.$page && component.$page.$dom ? component.$page.$dom : null;
    if (!dom || !dom.getComponentRect) return null
    rectResult = dom.getComponentRect(component.$refs.browserHole);
    if (rectResult && rectResult.then) {
      rectResult = await Promise.race([
        rectResult,
        new Promise((resolve) => setTimeout(() => resolve(null), 300)),
      ]);
    }
  } catch (err) {
    console.warn(`get hole rect failed ${err}`);
  }
  const size = rectResult && (rectResult.size || rectResult);
  return parseSizeSpec(size)
}

function readEnvSize() {
  const env = falconEnv();
  return parseSizeSpec({
    width: env.deviceWidth,
    height: env.deviceHeight,
  })
}

async function resolveDisplayConfig(component, browserPlayer, options) {
  const fallback = fallbackDisplayConfig();
  const browserMode = normalizeBrowserMode(options && options.browserMode);
  const systemConfig = readSystemDisplayConfig(browserPlayer);
  const legacyRotation = Number(options && options.rotation);
  const hasLegacyRotation = !(options && options.browserMode) && Number.isFinite(legacyRotation);
  if (systemConfig && Number(systemConfig.width) > 0 && Number(systemConfig.height) > 0) {
    const rawPanel = parseSizeSpec({
      width: systemConfig.width,
      height: systemConfig.height,
    });
    const nativeRotation = normalizeRotationValue(systemConfig.frameworkRotation, fallback.rotation);
    const nativeTouchRotation = normalizeRotationValue(systemConfig.touchRotation, nativeRotation);
    const rotation = hasLegacyRotation
      ? normalizeRotationValue(legacyRotation, nativeRotation)
      : (browserMode === ROTATE_270_MODE ? rotateByDelta(nativeRotation, ROTATE_MODE_DELTA) : nativeRotation);
    const panel = normalizeForRotation(rawPanel, rotation);
    const panelSize = sizeSpec(panel) || fallback.panelSize || HARD_FALLBACK_DISPLAY.panelSize;
    const drmMode = sizeSpec(parseSizeSpec(systemConfig.drmMode)) || readDrmMode(browserPlayer, options || {}, fallback);
    const touchRotation = hasLegacyRotation
      ? normalizeRotationValue(systemConfig.touchRotation, rotation)
      : (browserMode === ROTATE_270_MODE ? rotateByDelta(nativeTouchRotation, ROTATE_MODE_DELTA) : nativeTouchRotation);
    const displaySource = `system_cfg:${browserMode}`;
    console.warn(`display_resolve source=${displaySource} raw=${systemConfig.width}x${systemConfig.height} direction=${systemConfig.frameworkRotation} video_direction=${systemConfig.videoRotation} tp_direction=${systemConfig.touchRotation} panel=${panelSize} drm_mode=${drmMode} viewport=${panelSize} rotation=${rotation} touch_rotation=${touchRotation}`);
    return {
      panelSize,
      drmMode,
      viewport: panelSize,
      rotation,
      touchRotation,
      touchDevice: systemConfig.touchDevice || '',
      touchOffsetX: Number(systemConfig.touchOffsetX) || 0,
      touchOffsetY: Number(systemConfig.touchOffsetY) || 0,
      fpsMax: Number(systemConfig.fpsMax) || 0,
      browserMode,
      displaySource,
    }
  }

  const optionRotation = Number(options && options.rotation);
  const rotation = Number.isFinite(optionRotation)
    ? normalizeRotationValue(optionRotation, fallback.rotation)
    : (browserMode === ROTATE_270_MODE ? rotateByDelta(fallback.rotation, ROTATE_MODE_DELTA) : fallback.rotation);
  const drmMode = readDrmMode(browserPlayer, options || {}, fallback);
  const drmSize = parseSizeSpec(drmMode);
  const fallbackPanel = parseSizeSpec((options && options.panelSize) || fallback.panelSize) || parseSizeSpec(HARD_FALLBACK_DISPLAY.panelSize);
  const candidates = [
    { source: 'dom', size: await readHoleSize(component) },
    { source: 'env', size: readEnvSize() },
  ];
  if (isLikelyFullResolutionDrm(drmSize)) {
    candidates.push({ source: 'drm_mode', size: drmSize });
  }

  for (let i = 0; i < candidates.length; i += 1) {
    const candidate = candidates[i];
    const normalized = normalizeForRotation(candidate.size, rotation);
    const reject = rejectPanelCandidate(normalized, fallbackPanel, drmSize);
    if (!reject) {
      const panelSize = sizeSpec(normalized);
      console.warn(`display_resolve source=${candidate.source}:${browserMode} panel=${panelSize} drm_mode=${drmMode} viewport=${panelSize} rotation=${rotation}`);
      return {
        panelSize,
        drmMode,
        viewport: panelSize,
        rotation,
        touchRotation: rotation,
        browserMode,
        displaySource: `${candidate.source}:${browserMode}`,
      }
    }
    if (candidate.size) {
      console.warn(`display_resolve reject source=${candidate.source} size=${sizeSpec(candidate.size)} normalized=${sizeSpec(normalized)} reason=${reject}`);
    }
  }

  const panelSize = sizeSpec(fallbackPanel) || HARD_FALLBACK_DISPLAY.panelSize;
  const source = fallbackPanel ? 'app_config' : 'hard_fallback';
  console.warn(`display_resolve source=${source}:${browserMode} panel=${panelSize} drm_mode=${drmMode} viewport=${panelSize} rotation=${rotation}`);
  return {
    panelSize,
    drmMode,
    viewport: panelSize,
    rotation,
    touchRotation: rotation,
    browserMode,
    displaySource: `${source}:${browserMode}`,
  }
}

async function browserOptions(component, browserPlayer, options) {
  let runtimePath = options.runtimePath || '';
  if (!runtimePath) {
    runtimePath = browserPlayer.prepareRuntime({
      workspace: workspacePath(component),
      dataDir: dataRootPath(),
    });
  }
  const display = await resolveDisplayConfig(component, browserPlayer, options);
  return {
    runtimePath,
    workdir: options.workdir || browserDataPath(''),
    logPath: options.logPath || browserDataPath('wpe-drm.log'),
    url: options.url || DEFAULT_URL,
    viewport: options.viewport || display.viewport || DEFAULT_VIEWPORT,
    panelSize: options.panelSize || display.panelSize || DEFAULT_VIEWPORT,
    drmMode: options.drmMode || display.drmMode || DEFAULT_DRM_MODE,
    displaySource: display.displaySource || 'unknown',
    rotation: Number.isFinite(Number(display.rotation)) ? Number(display.rotation) : DEFAULT_ROTATION,
    browserMode: display.browserMode || normalizeBrowserMode(options.browserMode),
    touchRotation: Number.isFinite(Number(display.touchRotation)) ? Number(display.touchRotation) : Number(display.rotation),
    touchDevice: options.touchDevice || display.touchDevice || '',
    touchOffsetX: Number.isFinite(Number(display.touchOffsetX)) ? Number(display.touchOffsetX) : 0,
    touchOffsetY: Number.isFinite(Number(display.touchOffsetY)) ? Number(display.touchOffsetY) : 0,
    fpsMax: Number.isFinite(Number(display.fpsMax)) ? Number(display.fpsMax) : 0,
    drm: options.drm || '/dev/dri/card0',
    gpuMode: options.gpuMode || 'auto',
    useOverlay: true,
    overlayZpos: 0,
  }
}

function createBrowserLifecycleState() {
  return {
    running: false,
    starting: false,
    leaving: false,
    startToken: 0,
    watchdogTimer: null,
  }
}

class BrowserLifecycle {
  constructor(component, browserPlayer, keyboardBridge) {
    this.component = component;
    this.browserPlayer = browserPlayer;
    this.keyboardBridge = keyboardBridge;
  }

  get state() {
    return this.component.browser
  }

  pageOptions() {
    return this.component.pageOptions()
  }

  workdir() {
    const options = this.pageOptions();
    return options.workdir || browserDataPath('')
  }

  async resolveOptions() {
    return browserOptions(this.component, this.browserPlayer, this.pageOptions())
  }

  start() {
    if (this.state.starting || this.state.leaving) return
    try {
      if (this.browserPlayer.isBrowserRunning && this.browserPlayer.isBrowserRunning({ workdir: this.workdir() })) {
        this.state.running = true;
        this.startWatchdog();
        if (this.keyboardBridge) this.keyboardBridge.startPolling();
        return
      }
    } catch (err) {
      console.warn(`check browser running failed ${err}`);
    }

    this.state.starting = true;
    const token = this.state.startToken + 1;
    this.state.startToken = token;
    setTimeout(() => {
      if (token !== this.state.startToken || this.state.leaving) return
      this.resolveOptions().then((launchOptions) => {
        if (token !== this.state.startToken || this.state.leaving) return
        const pid = this.browserPlayer.startBrowser(launchOptions);
        this.state.running = Number(pid) > 0;
        console.warn(`wpe browser pid ${pid}`);
        if (this.state.running) {
          this.startWatchdog();
          if (this.keyboardBridge) this.keyboardBridge.startPolling();
        } else {
          this.leaveFrame('start failed');
        }
      }).catch((err) => {
        console.warn(`start browser failed ${err}`);
        this.state.running = false;
        this.leaveFrame(err && err.message ? err.message : 'start exception');
      }).then(() => {
        this.state.starting = false;
      });
    }, 0);
  }

  startWatchdog() {
    if (this.state.watchdogTimer) return
    this.state.watchdogTimer = setInterval(() => this.watch(), 1000);
  }

  stopWatchdog() {
    if (this.state.watchdogTimer) {
      clearInterval(this.state.watchdogTimer);
      this.state.watchdogTimer = null;
    }
  }

  watch() {
    if (this.state.starting || this.state.leaving) return
    let running = false;
    try {
      running = this.browserPlayer.isBrowserRunning({ workdir: this.workdir() });
    } catch (err) {
      console.warn(`watch browser failed ${err}`);
    }
    if (running) {
      this.state.running = true;
      return
    }
    this.state.running = false;
    this.leaveFrame('browser exited');
  }

  stop() {
    this.stopWatchdog();
    this.state.startToken += 1;
    this.state.starting = false;
    this.state.running = false;
    if (this.keyboardBridge) {
      this.keyboardBridge.stopPolling();
      this.keyboardBridge.cancelActiveRequest('stop browser');
    }
    try {
      this.browserPlayer.stopBrowser({ workdir: this.workdir() });
    } catch (err) {
      console.warn(`stop browser failed ${err}`);
    }
  }

  stopOnlyAndReturn() {
    const options = this.pageOptions();
    this.state.leaving = true;
    console.warn('wpe stop-only frame');
    let status = '浏览器已停止';
    try {
      this.stop();
    } catch (err) {
      status = err && err.message ? err.message : `${err}`;
      console.warn(`stop-only failed ${status}`);
    }
    setTimeout(() => {
      try {
        $falcon.navTo(options.returnPage || 'index', {
          browserStatus: status,
          browserMode: options.browserMode || DEFAULT_BROWSER_MODE,
        });
      } catch (err) {
        console.warn(`stop-only nav index failed ${err}`);
      }
    }, 100);
  }

  leaveFrame(reason) {
    if (this.state.leaving) return
    this.state.leaving = true;
    console.warn(`wpe leave frame: ${reason}`);
    const options = this.pageOptions();
    this.stop();
    setTimeout(() => {
      try {
        $falcon.navTo(options.returnPage || 'index', {
          browserStatus: reason || 'stopped',
          browserMode: options.browserMode || DEFAULT_BROWSER_MODE,
        });
      } catch (err) {
        console.warn(`nav index failed ${err}`);
      }
    }, 100);
  }
}

const MAX_EVENT_DEPTH = 5;

function hasOwn(value, key) {
  return !!(value && Object.prototype.hasOwnProperty.call(value, key))
}

function decodeKeyboardValue(value, depth) {
  if (depth > MAX_EVENT_DEPTH) return { found: false, text: '' }
  if (typeof value === 'string') {
    const trimmed = value.trim();
    if (trimmed.charAt(0) === '{' || trimmed.charAt(0) === '[') {
      try {
        const decoded = decodeKeyboardValue(JSON.parse(value), depth + 1);
        if (decoded.found) return decoded
      } catch (err) {
        // A normal input string may begin with a brace.
      }
    }
    return { found: true, text: value }
  }
  if (typeof value === 'number' || typeof value === 'boolean') {
    return { found: true, text: `${value}` }
  }
  if (!value || typeof value !== 'object') return { found: false, text: '' }
  if (Array.isArray(value)) {
    for (let i = 0; i < value.length; i += 1) {
      const result = decodeKeyboardValue(value[i], depth + 1);
      if (result.found) return result
    }
    return { found: false, text: '' }
  }

  const directKeys = ['value', 'text', 'contents'];
  for (let i = 0; i < directKeys.length; i += 1) {
    const key = directKeys[i];
    if (!hasOwn(value, key)) continue
    const result = decodeKeyboardValue(value[key], depth + 1);
    if (result.found) return result
  }

  const wrappers = ['detail', 'target', 'currentTarget'];
  for (let i = 0; i < wrappers.length; i += 1) {
    const key = wrappers[i];
    if (!hasOwn(value, key)) continue
    const result = decodeKeyboardValue(value[key], depth + 1);
    if (result.found) return result
  }

  if (Array.isArray(value.records)) {
    for (let i = 0; i < value.records.length; i += 1) {
      const result = decodeKeyboardValue(value.records[i], depth + 1);
      if (result.found) return result
    }
  }
  return { found: false, text: '' }
}

function normalizeKeyboardEvent(value) {
  return decodeKeyboardValue(value, 0)
}

function decodeTextEditResult(value, depth) {
  if (depth > MAX_EVENT_DEPTH) return null
  let payload = value;
  if (typeof payload === 'string') {
    try {
      payload = JSON.parse(payload || '{}');
    } catch (err) {
      return null
    }
  }
  if (!payload || typeof payload !== 'object') return null
  if (hasOwn(payload, 'editConfirmed')) {
    const text = normalizeKeyboardEvent(payload);
    const confirmed = payload.editConfirmed === true ||
      payload.editConfirmed === 1 ||
      `${payload.editConfirmed}`.toLowerCase() === 'true';
    return {
      terminal: true,
      confirmed,
      found: text.found,
      text: text.text,
    }
  }
  const wrappers = Array.isArray(payload)
    ? payload
    : ['detail', 'target', 'currentTarget', 'value', 'records'];
  for (let i = 0; i < wrappers.length; i += 1) {
    const nested = Array.isArray(payload) ? wrappers[i] : payload[wrappers[i]];
    if (!Array.isArray(payload) && !hasOwn(payload, wrappers[i])) continue
    const result = decodeTextEditResult(nested, depth + 1);
    if (result) return result
  }
  return null
}

function parseTextEditResult(value) {
  const result = decodeTextEditResult(value, 0);
  if (result) return result
  const text = normalizeKeyboardEvent(value);
  return {
    terminal: false,
    confirmed: false,
    found: text.found,
    text: text.text,
  }
}

let globalManager = null;

function getGlobalModule() {
  if (!globalManager) {
    globalManager = new globalModule.Global();
  }
  return globalManager
}

function clampMaxlength(value) {
  let maxlength = value == null ? 100 : Number(value);
  if (!Number.isFinite(maxlength)) maxlength = 100;
  if (maxlength !== -1) maxlength = Math.max(1, Math.min(maxlength || 100, 4096));
  return maxlength
}

class KeyboardSession {
  constructor({ onConfirm, onCancel } = {}) {
    this.activeUuid = '';
    this.editFinished = null;
    this.onConfirm = onConfirm;
    this.onCancel = onCancel;
    this.stripNewlines = true;
    this.closeDelayMs = 350;
    this.closedUuids = {};
    this.closeTimers = {};
  }

  mount() {
    if (this.editFinished) return
    const gm = getGlobalModule();
    this.editFinished = (uuid, jsonData) => {
      if (!this.activeUuid || uuid !== this.activeUuid) {
        if (uuid) console.warn(`keyboard global result ignored uuid=${uuid} active=${this.activeUuid}`);
        return
      }
      const result = parseTextEditResult(jsonData);
      setTimeout(() => {
        if (!this.activeUuid || uuid !== this.activeUuid) return
        if (result.confirmed) {
          this.finish(result.found ? result.text : '');
        } else {
          this.cancel();
        }
      }, 0);
    };
    if (gm.textEditFinished && gm.textEditFinished.on) {
      gm.textEditFinished.on(this.editFinished);
      console.warn('keyboard global listener mounted');
    } else {
      console.warn('keyboard global listener unavailable');
    }
  }

  unmount() {
    const gm = getGlobalModule();
    if (gm.textEditFinished && gm.textEditFinished.off && this.editFinished) {
      gm.textEditFinished.off(this.editFinished);
    }
    this.editFinished = null;
    this.close();
  }

  open(options = {}) {
    if (this.activeUuid) return this.activeUuid
    this.stripNewlines = options.stripNewlines !== false;
    this.closeDelayMs = options.closeDelayMs == null ? 350 : options.closeDelayMs;
    const gm = getGlobalModule();
    if (!gm.startTextEdit) {
      console.warn('keyboard global startTextEdit unavailable');
      return ''
    }

    const config = {
      text: `${options.text || ''}`,
      placeholder: options.placeholder || '',
      autofocus: true,
      maxlength: clampMaxlength(options.maxlength),
      showCursor: true,
      cursorColor: options.cursorColor || '#008CFF',
      cursorSize: options.cursorSize || 3,
      confirmButtonDisabledOnTextEmpty: options.confirmButtonDisabledOnTextEmpty !== false,
      inputType: options.inputType || 'ZhCNPreferred',
      multiLinesEditVisible: !!options.multiLinesEditVisible,
      capsLockSwitchOn: false,
      enterButtonText: options.enterButtonText || '确认',
    };

    try {
      this.activeUuid = gm.startTextEdit(JSON.stringify(config)) || '';
      console.warn(`keyboard global startTextEdit string uuid ${this.activeUuid || 'empty'}`);
    } catch (err) {
      this.activeUuid = '';
      console.warn(`keyboard global startTextEdit string failed ${err}`);
    }
    return this.activeUuid
  }

  finish(text) {
    if (!this.activeUuid) return
    const uuid = this.activeUuid;
    const value = `${text || ''}`;
    const cleaned = this.stripNewlines ? value.replace(/\n/g, '') : value;
    try {
      if (this.onConfirm) this.onConfirm(cleaned);
    } catch (err) {
      console.warn(`keyboard confirm handler failed ${err}`);
    }
    this.deferClose(uuid);
    this.activeUuid = '';
  }

  cancel() {
    if (!this.activeUuid) return
    const uuid = this.activeUuid;
    try {
      if (this.onCancel) this.onCancel();
    } catch (err) {
      console.warn(`keyboard cancel handler failed ${err}`);
    }
    this.deferClose(uuid);
    this.activeUuid = '';
  }

  deferClose(uuid) {
    if (!uuid || this.closedUuids[uuid] || this.closeTimers[uuid]) return
    this.closeTimers[uuid] = setTimeout(() => {
      delete this.closeTimers[uuid];
      this.closeUuid(uuid, 'deferred');
    }, this.closeDelayMs);
  }

  closeUuid(uuid, reason) {
    if (!uuid || this.closedUuids[uuid]) return
    if (this.closeTimers[uuid]) {
      clearTimeout(this.closeTimers[uuid]);
      delete this.closeTimers[uuid];
    }
    this.closedUuids[uuid] = true;
    setTimeout(() => { delete this.closedUuids[uuid]; }, 60000);
    const gm = getGlobalModule();
    if (!gm.closeTextEdit) return
    try {
      gm.closeTextEdit(uuid);
      console.warn(`keyboard global closeTextEdit uuid=${uuid} reason=${reason || ''}`);
    } catch (err) {
      console.warn(`keyboard closeTextEdit failed ${err}`);
    }
  }

  close() {
    const uuid = this.activeUuid;
    if (!uuid) return
    this.activeUuid = '';
    this.closeUuid(uuid, 'session close');
  }

  isActive() {
    return !!this.activeUuid
  }
}

const TEXTAREA_PROBE_MS = 1500;
const BACKEND_SWITCH_SETTLE_MS = 250;
const TEXTAREA_RETURN_CANCEL_MS = 800;
const COMPLETION_TIMEOUT_MS = 15000;

function createKeyboardBridgeState() {
  return {
    profileMode: 'auto',
    profileSource: 'probe',
    profileOverride: 'auto',
    phase: 'idle',
    session: null,
    pollTimer: null,
    pollTick: 0,
    activeRequest: null,
    activeBackend: '',
    attemptedBackends: {},
    probeTimer: null,
    backendSwitchTimer: null,
    returnCancelTimer: null,
    sequence: 0,
    lastUpdateText: null,
    completionDeadline: 0,
    completedRequestIds: {},
    textareaVisible: false,
    textareaFocused: false,
    textareaBlurred: false,
    textareaValue: '',
    textareaInputType: 'ZhCNPreferred',
    textareaMaxlength: 512,
    textareaSeenInput: false,
  }
}

class KeyboardBridge {
  constructor(component, browserPlayer, workdirGetter, runningGetter) {
    this.component = component;
    this.browserPlayer = browserPlayer;
    this.workdirGetter = workdirGetter;
    this.runningGetter = runningGetter;
  }

  get state() {
    return this.component.keyboard
  }

  workdir() {
    return this.workdirGetter ? this.workdirGetter() : ''
  }

  setup() {
    this.readProfile();
    if (this.state.session) return
    this.state.session = new KeyboardSession({
      onConfirm: (text) => this.finishRequest(true, text),
      onCancel: () => this.finishRequest(false, ''),
    });
    this.state.session.mount();
  }

  teardown() {
    this.stopPolling();
    this.clearBackendTimers();
    if (this.state.activeRequest && this.state.phase !== 'responding') {
      this.writeResponse(false, '');
    }
    this.closeLocalKeyboard();
    this.resetActiveRequest('teardown', false);
    if (this.state.session) {
      this.state.session.unmount();
      this.state.session = null;
    }
  }

  readProfile() {
    let profile = null;
    this.state.profileOverride = keyboardBackendOverride();
    try {
      if (this.browserPlayer.getKeyboardProfile) {
        const raw = this.browserPlayer.getKeyboardProfile({
          workdir: this.workdir(),
          override: this.state.profileOverride,
        }) || '';
        profile = raw ? JSON.parse(raw) : null;
      }
    } catch (err) {
      console.warn(`read keyboard profile failed ${err}`);
    }
    const mode = profile && `${profile.mode || ''}`;
    this.state.profileMode = mode === 'textarea' || mode === 'global' ? mode : 'auto';
    this.state.profileSource = profile && profile.source ? `${profile.source}` : 'probe';
    console.warn(`keyboard profile mode=${this.state.profileMode} source=${this.state.profileSource} override=${this.state.profileOverride}`);
  }

  reportBackend(backend, successful, evidence) {
    if (!this.browserPlayer.reportKeyboardBackend || this.state.profileOverride !== 'auto') return
    try {
      this.browserPlayer.reportKeyboardBackend({
        workdir: this.workdir(),
        backend,
        successful: !!successful,
        evidence: evidence || '',
      });
    } catch (err) {
      console.warn(`report keyboard backend failed ${err}`);
    }
  }

  markBackendSuccess(backend, evidence) {
    if (!backend || this.state.activeBackend !== backend) return
    if (backend === 'textarea') this.clearProbeTimer();
    if (this.state.profileOverride === 'auto') {
      const shouldPersist = this.state.profileMode !== backend ||
        this.state.profileSource !== 'learned';
      this.state.profileMode = backend;
      this.state.profileSource = 'learned';
      if (shouldPersist) this.reportBackend(backend, true, evidence);
    }
    console.warn(`keyboard backend ready backend=${backend} evidence=${evidence || ''}`);
  }

  startPolling() {
    if (this.state.pollTimer) return
    this.state.pollTimer = setInterval(() => this.onPollTick(), 200);
    this.pollRequest();
  }

  stopPolling() {
    if (!this.state.pollTimer) return
    clearInterval(this.state.pollTimer);
    this.state.pollTimer = null;
  }

  onPollTick() {
    this.state.pollTick += 1;
    this.pruneCompletedRequests();
    if (this.state.activeRequest) {
      this.pollCompletion();
      if (this.state.phase === 'responding' && this.state.completionDeadline > 0 &&
          Date.now() >= this.state.completionDeadline) {
        console.warn(`keyboard completion timeout id=${this.state.activeRequest.id}`);
        this.resetActiveRequest('completion timeout');
      }
      return
    }
    if (this.state.pollTick % 3 === 0) this.pollRequest();
  }

  reconcileActiveRequest() {
    if (this.state.activeRequest) {
      this.pollCompletion();
      return false
    }
    this.pollRequest();
    return false
  }

  pollCompletion() {
    const request = this.state.activeRequest;
    if (!request || !request.id || !this.browserPlayer.pollKeyboardCompletion) return
    let raw = '';
    try {
      raw = this.browserPlayer.pollKeyboardCompletion({
        workdir: this.workdir(),
        id: request.id,
      }) || '';
    } catch (err) {
      console.warn(`poll keyboard completion failed ${err}`);
      return
    }
    if (!raw) return
    let completion = null;
    try {
      completion = JSON.parse(raw);
    } catch (err) {
      console.warn(`parse keyboard completion failed id=${request.id} ${err}`);
      return
    }
    if (!completion || `${completion.id || ''}` !== `${request.id}` || !completion.status) return
    try {
      if (this.browserPlayer.ackKeyboardCompletion) {
        this.browserPlayer.ackKeyboardCompletion({
          workdir: this.workdir(),
          id: request.id,
        });
      }
    } catch (err) {
      console.warn(`ack keyboard completion failed id=${request.id} ${err}`);
      return
    }
    console.warn(`keyboard completion id=${request.id} status=${completion.status} detail=${completion.detail || ''}`);
    this.resetActiveRequest(`native ${completion.status}`);
  }

  optionsForRequest(request) {
    const kind = request && request.kind ? `${request.kind}` : '';
    const text = request && request.text != null ? `${request.text}` : '';
    const placeholder = request && request.placeholder
      ? `${request.placeholder}`
      : (kind === 'web_input' ? '请输入内容' : '输入网址或搜索');
    const inputType = request && request.inputType
      ? `${request.inputType}`
      : (kind === 'web_input' ? 'ZhCNPreferred' : 'EnUSPreferred');
    let maxlength = request && request.maxlength != null ? Number(request.maxlength) : 512;
    if (!Number.isFinite(maxlength)) maxlength = 512;
    return {
      text,
      placeholder,
      maxlength,
      inputType,
      multiLinesEditVisible: !!(request && request.multiLinesEditVisible),
      stripNewlines: !(request && request.multiLinesEditVisible),
      confirmButtonDisabledOnTextEmpty: false,
      enterButtonText: '确认',
    }
  }

  preferredBackend() {
    return this.state.profileMode === 'global' ? 'global' : 'textarea'
  }

  openBackend(request, backend) {
    if (!this.isCurrentRequest(request.id)) return false
    this.state.activeBackend = backend;
    this.state.attemptedBackends[backend] = true;
    return backend === 'textarea' ? this.openTextarea(request) : this.openGlobal(request)
  }

  openTextarea(request) {
    const options = this.optionsForRequest(request);
    this.state.textareaValue = options.text;
    this.state.textareaInputType = options.inputType;
    this.state.textareaMaxlength = options.maxlength || 512;
    this.state.textareaVisible = true;
    this.state.textareaFocused = false;
    this.state.textareaBlurred = false;
    this.state.textareaSeenInput = false;
    this.state.phase = 'opening';
    console.warn(`keyboard textarea request id=${request.id} kind=${request.kind || ''} type=${options.inputType}`);
    setTimeout(() => {
      if (!this.isCurrentRequest(request.id) || this.state.activeBackend !== 'textarea' ||
          this.state.phase !== 'opening') return
      this.state.textareaFocused = true;
      try {
        const field = this.component.$refs.keyboardTextarea;
        if (field && field.focus) field.focus();
      } catch (err) {
        console.warn(`keyboard textarea focus failed ${err}`);
        this.failBackend('textarea', 'focus_error');
        return
      }
      this.startTextareaProbe(request.id);
    }, 0);
    return true
  }

  startTextareaProbe(requestId) {
    this.clearProbeTimer();
    this.state.probeTimer = setTimeout(() => {
      this.state.probeTimer = null;
      if (!this.isCurrentRequest(requestId) || this.state.activeBackend !== 'textarea') return
      console.warn(`keyboard textarea probe timeout id=${requestId}`);
      this.failBackend('textarea', 'probe_timeout');
    }, TEXTAREA_PROBE_MS);
  }

  openGlobal(request) {
    if (!this.state.session) return false
    this.closeTextarea();
    this.state.phase = 'opening';
    const uuid = this.state.session.open(this.optionsForRequest(request));
    if (uuid) {
      this.state.phase = 'active';
      this.markBackendSuccess('global', 'uuid');
    }
    console.warn(`keyboard global request id=${request.id} kind=${request.kind || ''} uuid=${uuid || ''}`);
    if (!uuid) this.failBackend('global', 'empty_uuid');
    return !!uuid
  }

  failBackend(backend, evidence) {
    const request = this.state.activeRequest;
    if (!request || this.state.activeBackend !== backend || this.state.phase === 'responding') return
    this.reportBackend(backend, false, evidence);
    if (backend === 'global' && this.state.session && this.state.session.isActive()) {
      this.state.session.close();
    }
    if (backend === 'textarea') this.closeTextarea();
    const fallback = backend === 'textarea' ? 'global' : 'textarea';
    const allowFallback = this.state.profileOverride === 'auto' && !this.state.attemptedBackends[fallback];
    if (!allowFallback) {
      this.finishRequest(false, '');
      return
    }
    this.state.phase = 'opening';
    this.clearBackendSwitchTimer();
    this.state.backendSwitchTimer = setTimeout(() => {
      this.state.backendSwitchTimer = null;
      if (!this.isCurrentRequest(request.id) || this.state.phase !== 'opening') return
      console.warn(`keyboard backend fallback from=${backend} to=${fallback} id=${request.id}`);
      this.openBackend(request, fallback);
    }, BACKEND_SWITCH_SETTLE_MS);
  }

  clearProbeTimer() {
    if (!this.state.probeTimer) return
    clearTimeout(this.state.probeTimer);
    this.state.probeTimer = null;
  }

  clearBackendSwitchTimer() {
    if (!this.state.backendSwitchTimer) return
    clearTimeout(this.state.backendSwitchTimer);
    this.state.backendSwitchTimer = null;
  }

  clearReturnCancelTimer() {
    if (!this.state.returnCancelTimer) return
    clearTimeout(this.state.returnCancelTimer);
    this.state.returnCancelTimer = null;
  }

  clearBackendTimers() {
    this.clearProbeTimer();
    this.clearBackendSwitchTimer();
    this.clearReturnCancelTimer();
  }

  closeTextarea() {
    this.clearProbeTimer();
    this.state.textareaFocused = false;
    this.state.textareaVisible = false;
    this.state.textareaBlurred = false;
    this.state.textareaSeenInput = false;
  }

  closeLocalKeyboard() {
    if (this.state.session && this.state.session.isActive()) this.state.session.close();
    this.closeTextarea();
  }

  onTextareaInput(value) {
    if (!this.state.activeRequest || this.state.activeBackend !== 'textarea' ||
        this.state.phase === 'responding') return
    const normalized = normalizeKeyboardEvent(value);
    if (!normalized.found) {
      console.warn('keyboard textarea input ignored: no text field');
      return
    }
    this.markBackendSuccess('textarea', 'input');
    this.state.phase = 'active';
    this.state.textareaValue = normalized.text;
    this.state.textareaSeenInput = true;
    if (this.state.lastUpdateText === normalized.text) return
    this.state.lastUpdateText = normalized.text;
    this.state.sequence += 1;
    this.updateRequest(normalized.text, this.state.sequence);
  }

  onTextareaConfirm(value) {
    if (!this.state.activeRequest || this.state.activeBackend !== 'textarea' ||
        this.state.phase === 'responding') return
    const normalized = normalizeKeyboardEvent(value);
    this.markBackendSuccess('textarea', 'confirm');
    const text = this.state.textareaSeenInput
      ? this.state.textareaValue
      : (normalized.found ? normalized.text : this.state.textareaValue);
    this.finishRequest(true, text);
  }

  onTextareaFinished(value) {
    if (!this.state.activeRequest || this.state.activeBackend !== 'textarea' ||
        this.state.phase === 'responding') return
    const result = parseTextEditResult(value);
    if (!result.terminal) {
      if (result.found) this.onTextareaInput(result.text);
      return
    }
    this.markBackendSuccess('textarea', 'textEditFinished');
    if (!result.confirmed) {
      this.finishRequest(false, '');
      return
    }
    const text = this.state.textareaSeenInput
      ? this.state.textareaValue
      : (result.found ? result.text : this.state.textareaValue);
    this.finishRequest(true, text);
  }

  onTextareaFocus() {
    this.state.textareaFocused = true;
    this.state.textareaBlurred = false;
    this.clearReturnCancelTimer();
    console.warn('keyboard textarea focused');
  }

  onTextareaBlur() {
    this.state.textareaFocused = false;
    this.state.textareaBlurred = true;
    console.warn('keyboard textarea blurred; waiting for page return or terminal event');
  }

  onPageHide() {
    if (!this.isActive()) return false
    if (this.state.activeBackend === 'textarea' &&
        (this.state.phase === 'opening' || this.state.phase === 'active')) {
      this.markBackendSuccess('textarea', 'page_hide');
      this.state.phase = 'active';
    }
    return true
  }

  onPageShow() {
    this.clearReturnCancelTimer();
    if (!this.state.activeRequest || this.state.activeBackend !== 'textarea' ||
        !this.state.textareaBlurred || this.state.phase === 'responding') return
    const requestId = this.state.activeRequest.id;
    this.state.returnCancelTimer = setTimeout(() => {
      this.state.returnCancelTimer = null;
      if (!this.isCurrentRequest(requestId) || this.state.textareaFocused ||
          !this.state.textareaBlurred || this.state.phase === 'responding') return
      console.warn(`keyboard textarea cancelled after page return id=${requestId}`);
      this.finishRequest(false, '');
    }, TEXTAREA_RETURN_CANCEL_MS);
  }

  updateRequest(text, sequence) {
    const request = this.state.activeRequest;
    if (!request || !request.id || !this.browserPlayer.updateKeyboardRequest) return
    try {
      this.browserPlayer.updateKeyboardRequest({
        workdir: this.workdir(),
        id: request.id,
        sequence,
        text,
      });
      console.warn(`keyboard update id=${request.id} backend=${this.state.activeBackend} kind=${request.kind || ''} sequence=${sequence} bytes=${text.length}`);
    } catch (err) {
      console.warn(`update keyboard request failed ${err}`);
    }
  }

  pollRequest() {
    if (this.component.browser.leaving || this.state.phase !== 'idle') return
    if (!this.browserPlayer.pollKeyboardRequest || !this.state.session) return
    if (this.runningGetter && !this.runningGetter()) return

    let raw = '';
    try {
      raw = this.browserPlayer.pollKeyboardRequest({ workdir: this.workdir() }) || '';
    } catch (err) {
      console.warn(`poll keyboard request failed ${err}`);
      return
    }
    if (!raw) return
    let request = null;
    try {
      request = JSON.parse(raw);
    } catch (err) {
      console.warn(`parse keyboard request failed ${err}`);
      return
    }
    if (!request || !request.id || this.state.completedRequestIds[request.id]) return

    this.state.activeRequest = request;
    this.state.activeBackend = '';
    this.state.attemptedBackends = {};
    this.state.sequence = 0;
    this.state.lastUpdateText = request.text == null ? '' : `${request.text}`;
    this.state.completionDeadline = 0;
    console.warn(`keyboard request id=${request.id} kind=${request.kind || ''} preferred=${this.preferredBackend()}`);
    this.openBackend(request, this.preferredBackend());
  }

  writeResponse(confirmed, text) {
    const request = this.state.activeRequest;
    if (!request || !request.id) return false
    try {
      this.browserPlayer.respondKeyboardRequest({
        workdir: this.workdir(),
        id: request.id,
        sequence: this.state.sequence,
        confirmed: !!confirmed,
        text: confirmed ? text : '',
      });
      console.warn(`keyboard ${confirmed ? 'confirmed' : 'cancelled'} id=${request.id} backend=${this.state.activeBackend} kind=${request.kind || ''} sequence=${this.state.sequence}`);
      return true
    } catch (err) {
      console.warn(`respond keyboard request failed ${err}`);
      return false
    }
  }

  finishRequest(confirmed, value) {
    if (!this.state.activeRequest || this.state.phase === 'responding') return
    const normalized = normalizeKeyboardEvent(value);
    const text = normalized.found ? normalized.text : '';
    if (confirmed && text !== this.state.lastUpdateText) {
      this.state.lastUpdateText = text;
      this.state.sequence += 1;
    }
    this.state.phase = 'responding';
    this.state.completionDeadline = Date.now() + COMPLETION_TIMEOUT_MS;
    this.clearBackendTimers();
    this.writeResponse(confirmed, text);
    this.closeLocalKeyboard();
  }

  resetActiveRequest(reason, notify = true) {
    const request = this.state.activeRequest;
    if (request && request.id) this.state.completedRequestIds[request.id] = Date.now() + 10000;
    this.clearBackendTimers();
    this.closeLocalKeyboard();
    this.state.activeRequest = null;
    this.state.activeBackend = '';
    this.state.attemptedBackends = {};
    this.state.sequence = 0;
    this.state.lastUpdateText = null;
    this.state.completionDeadline = 0;
    this.state.phase = 'idle';
    console.warn(`keyboard session reset reason=${reason || ''}`);
    if (notify) this.notifyInactive();
  }

  pruneCompletedRequests() {
    const now = Date.now();
    Object.keys(this.state.completedRequestIds).forEach((id) => {
      if (this.state.completedRequestIds[id] <= now) delete this.state.completedRequestIds[id];
    });
  }

  isCurrentRequest(id) {
    return !!(this.state.activeRequest && `${this.state.activeRequest.id}` === `${id}`)
  }

  notifyInactive() {
    if (!this.component || !this.component.onKeyboardBridgeInactive) return
    setTimeout(() => this.component.onKeyboardBridgeInactive(), 0);
  }

  cancelActiveRequest(reason) {
    if (!this.state.activeRequest) {
      this.closeLocalKeyboard();
      return
    }
    console.warn(`keyboard cancel active reason=${reason || ''} id=${this.state.activeRequest.id}`);
    if (this.state.phase !== 'responding') this.writeResponse(false, '');
    this.resetActiveRequest(reason || 'cancelled');
  }

  isActive() {
    return this.state.phase !== 'idle' ||
      !!(this.state.session && this.state.session.isActive()) ||
      this.state.textareaVisible
  }
}

//

var script = {
  name: 'frame',
  data() {
    return {
      browser: createBrowserLifecycleState(),
      keyboard: createKeyboardBridgeState(),
      browserLifecycle: null,
      keyboardBridge: null,
      pageVisible: true,
      keyboardHideTimer: null,
    }
  },
  mounted() {
    this.ensureControllers();
    if (this.isStopOnly()) {
      this.browserLifecycle.stopOnlyAndReturn();
      return
    }
    this.keyboardBridge.setup();
    this.browserLifecycle.start();
  },
  beforeDestroy() {
    this.teardownControllers();
  },
  methods: {
    ensureControllers() {
      if (!this.keyboardBridge) {
        this.keyboardBridge = new KeyboardBridge(
          this,
          browserPlayer,
          () => this.browserWorkdir(),
          () => this.browser.running || this.browser.starting,
        );
      }
      if (!this.browserLifecycle) {
        this.browserLifecycle = new BrowserLifecycle(this, browserPlayer, this.keyboardBridge);
      }
    },
    teardownControllers() {
      this.clearKeyboardHideTimer();
      if (this.keyboardBridge) {
        this.keyboardBridge.teardown();
      }
      if (this.browserLifecycle) {
        this.browserLifecycle.stopWatchdog();
      }
    },
    pageOptions() {
      return this.$page && this.$page.options ? this.$page.options : {}
    },
    isStopOnly() {
      const options = this.pageOptions();
      return options.stopOnly === 1 || options.stopOnly === '1' || options.stopOnly === true || options.stopOnly === 'true'
    },
    browserWorkdir() {
      const options = this.pageOptions();
      return options.workdir || browserDataPath('')
    },
    onKeyboardTextareaInput(value) {
      this.ensureControllers();
      this.keyboardBridge.onTextareaInput(value);
    },
    onKeyboardTextareaConfirm(value) {
      this.ensureControllers();
      this.keyboardBridge.onTextareaConfirm(value);
    },
    onKeyboardTextareaFinished(value) {
      this.ensureControllers();
      this.keyboardBridge.onTextareaFinished(value);
    },
    onKeyboardTextareaFocus() {
      this.ensureControllers();
      this.keyboardBridge.onTextareaFocus();
    },
    onKeyboardTextareaBlur() {
      this.ensureControllers();
      this.keyboardBridge.onTextareaBlur();
    },
    clearKeyboardHideTimer() {
      if (!this.keyboardHideTimer) return
      clearTimeout(this.keyboardHideTimer);
      this.keyboardHideTimer = null;
    },
    onKeyboardBridgeInactive() {
      this.clearKeyboardHideTimer();
      this.keyboardHideTimer = setTimeout(() => {
        this.keyboardHideTimer = null;
        if (this.pageVisible || this.keyboardBridge.isActive()) return
        console.warn('wpe hidden after keyboard closed; stopping browser');
        this.browserLifecycle.stop();
      }, 15000);
    },
    onShow() {
      if (this.isStopOnly()) return
      this.ensureControllers();
      this.pageVisible = true;
      this.clearKeyboardHideTimer();
      this.keyboardBridge.onPageShow();
      this.keyboardBridge.reconcileActiveRequest();
      if (!this.browser.leaving) {
        this.browserLifecycle.start();
      }
    },
    onHide() {
      console.warn('wpe frame onHide');
      this.ensureControllers();
      this.pageVisible = false;
      if (this.keyboardBridge.onPageHide()) {
        console.warn('wpe frame onHide ignored while keyboard active');
        return
      }
      this.browserLifecycle.stop();
    },
    onUnload() {
      console.warn('wpe frame onUnload');
      this.ensureControllers();
      this.pageVisible = false;
      this.clearKeyboardHideTimer();
      this.browserLifecycle.stop();
      this.teardownControllers();
    },
  },
};

var style_0 = { "_": {
  "frame-page": {
    "width": "100vw",
    "height": "100vh",
    "backgroundColor": "#000000"
  },
  "browser-hole": {
    "width": "100vw",
    "height": "100vh"
  },
  "keyboard-bridge-textarea": {
    "position": "absolute",
    "left": 0,
    "top": 0,
    "width": "2px",
    "height": "2px",
    "opacity": 0.01,
    "color": "rgba(0,0,0,0)",
    "backgroundColor": "rgba(0,0,0,0)",
    "fontSize": "1px"
  }
} };

var render = function (){
var _vm=this;var _h=_vm.$createElement;var _c=_vm._self._c||_h;
  return _c('div', {
    staticClass: ["frame-page"]
  }, [_c('hole', {
    ref: "browserHole",
    staticClass: ["browser-hole"]
  }), (_vm.keyboard.textareaVisible) ? _c('textarea', {
    ref: "keyboardTextarea",
    staticClass: ["keyboard-bridge-textarea"],
    attrs: {
      "value": _vm.keyboard.textareaValue,
      "focus": _vm.keyboard.textareaFocused,
      "maxlength": _vm.keyboard.textareaMaxlength,
      "inputType": _vm.keyboard.textareaInputType,
      "showCursor": true,
      "softInputEnable": true,
      "placeholder": "请输入内容",
      "placeholderColor": "#878A99",
      "cursorColor": "#008CFF",
      "cursorSize": 3
    },
    on: {
      "input": _vm.onKeyboardTextareaInput,
      "confirm": _vm.onKeyboardTextareaConfirm,
      "textChanged": _vm.onKeyboardTextareaInput,
      "textEditFinished": _vm.onKeyboardTextareaFinished,
      "focus": _vm.onKeyboardTextareaFocus,
      "blur": _vm.onKeyboardTextareaBlur
    }
  }) : _vm._e()], 1)
};

var staticRenderFns=[];
render._withStripped = true;
  
const __file = 'src/pages/frame/frame.vue';
const _scopeId = 'data-v-4b3d3df7';

const _exports = script;

_exports.render = render;
_exports.staticRenderFns = staticRenderFns;
_exports._compiled = true;
_exports._scopeId = _scopeId;
_exports.themes = {};
_exports.style = Object.assign({}, style_0['_']);
_exports.__file = __file;

export { _exports as default };
