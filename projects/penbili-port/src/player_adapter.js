// player.js — PenBili 的 player 模块适配层
// 对外保持 PenBili 原有的 player 接口（会话式），
// 内部把播放动作转交给 loli 的 bridge.Video（命令式，自带横竖屏处理）。

var __playerSession = null;
var __playerLastOpen = null;

function _log(msg) {
  try { console.warn('[player-adapter] ' + msg); } catch (e) {}
}

function _video() {
  try {
    if (typeof bridge !== 'undefined' && bridge && bridge.Video) {
      return bridge.Video;
    }
  } catch (e) {}
  return null;
}

function _num(v, dflt) {
  var n = Number(v);
  return (isFinite(n) && n >= 0) ? n : dflt;
}

// PenBili 的 open 参数：
//   input, startMs, durationMs, fps, audio, transpose, x, y, w, h[, audioDevice]
// loli 的 play 参数（按 loli 自身约定给出最常见形态）：
//   play(path, rotation, x, y, w, h)
function buildPlayArgs(input, startMs, transpose, x, y, w, h) {
  // loli 用 rotation 标志（0/1/2/3）来表达旋转，PenBili 用 transpose(0/1/2/3)
  // 两者语义都基于 ffmpeg transpose 约定，直接映射
  var rot = _num(transpose, 0);
  return [input, rot, _num(x, 0), _num(y, 0), _num(w, 0), _num(h, 0)];
}

function openSession(opts) {
  _log('openSession');
  var v = _video();
  if (!v) {
    return { ok: false, error: 'PLAYER_NATIVE_MISSING' };
  }
  __playerSession = {
    id: 1,
    opened: false,
    input: null,
    startMs: 0,
    durationMs: 0,
    transpose: 0,
    rect: [0, 0, 0, 0],
    playing: false
  };
  return __playerSession;
}

function open(input, startMs, durationMs, fps, audio, transpose, x, y, w, h, audioDevice) {
  _log('open: ' + String(input).substring(0, 60) +
       ' transpose=' + transpose + ' rect=' + [x, y, w, h].join(','));
  var v = _video();
  if (!v) {
    return { ok: false, error: 'PLAYER_NATIVE_MISSING' };
  }

  __playerLastOpen = {
    input: input,
    startMs: _num(startMs, 0),
    durationMs: _num(durationMs, 0),
    fps: _num(fps, 0),
    audio: !!audio,
    transpose: _num(transpose, 0),
    rect: [_num(x, 0), _num(y, 0), _num(w, 0), _num(h, 0)],
    audioDevice: audioDevice
  };

  var args = buildPlayArgs(input, startMs, transpose, x, y, w, h);
  try {
    var r = v.play.apply(v, args);
    _log('Video.play -> ' + JSON.stringify(r === undefined ? 'ok' : r));
    if (__playerSession) {
      __playerSession.opened = true;
      __playerSession.playing = true;
      __playerSession.input = input;
    }
    return { ok: true, result: r };
  } catch (e) {
    _log('Video.play FAILED: ' + e);
    return { ok: false, error: String(e) };
  }
}

function pause() {
  _log('pause');
  var v = _video();
  try {
    if (v && v.pauseAudio) { v.pauseAudio(); }
  } catch (e) { _log('pause err ' + e); }
  if (__playerSession) { __playerSession.playing = false; }
  return { ok: true };
}

function resume() {
  _log('resume');
  var v = _video();
  try {
    if (v && v.resumeAudio) { v.resumeAudio(); }
  } catch (e) { _log('resume err ' + e); }
  if (__playerSession) { __playerSession.playing = true; }
  return { ok: true };
}

function seek(positionMs) {
  _log('seek ' + positionMs);
  var v = _video();
  try {
    if (v && v.seek) { return { ok: true, result: v.seek(_num(positionMs, 0)) }; }
    if (v && v.seekAudio) { return { ok: true, result: v.seekAudio(_num(positionMs, 0)) }; }
  } catch (e) {
    _log('seek err ' + e);
    return { ok: false, error: String(e) };
  }
  return { ok: false, error: 'NO_SEEK' };
}

function stop() {
  _log('stop');
  var v = _video();
  try {
    if (v && v.stop) { v.stop(); }
  } catch (e) { _log('stop err ' + e); }
  if (__playerSession) { __playerSession.playing = false; }
  return { ok: true };
}

function release() {
  _log('release');
  return stop();
}

function pauseRender() { _log('pauseRender'); return { ok: true }; }
function resumeRender() { _log('resumeRender'); return { ok: true }; }
function writeDm(idx, text) { return { ok: true }; }
function redraw() { return { ok: true }; }

function info() {
  var v = _video();
  var out = {
    state: __playerSession ? (__playerSession.playing ? 'PLAYING' : 'PAUSED') : 'IDLE',
    input: __playerLastOpen ? __playerLastOpen.input : null,
    transpose: __playerLastOpen ? __playerLastOpen.transpose : 0,
    rect: __playerLastOpen ? __playerLastOpen.rect : [0, 0, 0, 0]
  };
  try {
    if (v && v.getInfo) { out.native = v.getInfo(); }
  } catch (e) { out.native = String(e); }
  return out;
}

function download() { return { ok: false, error: 'NOT_SUPPORTED' }; }
function downloadStatus() { return { ok: false, error: 'NOT_SUPPORTED' }; }

// 模块导出（PenBili 通过 require('player') 取）
var __playerModule = {
  openSession: openSession,
  open: open,
  pause: pause,
  resume: resume,
  seek: seek,
  stop: stop,
  release: release,
  pauseRender: pauseRender,
  resumeRender: resumeRender,
  writeDm: writeDm,
  redraw: redraw,
  info: info,
  download: download,
  downloadStatus: downloadStatus
};

_log('player adapter loaded, bridge.Video=' + (typeof _video()));
