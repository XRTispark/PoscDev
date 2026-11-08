// player-13790b74.js — 探测 $falcon.jsapi 里的 core 模块
var _log = function (m) {
  try { console.warn('[player-adapter] ' + m); } catch (e) {}
};

function _probe() {
  try {
    var j = $falcon.jsapi;
    _log('jsapi type=' + (typeof j));
    if (j && typeof j === 'object') {
      var ks = [];
      for (var k in j) { ks.push(k); }
      _log('jsapi keys(' + ks.length + '): ' + ks.join(','));
    }
  } catch (e) { _log('jsapi err ' + e); }

  try {
    var b = $falcon.jsapi && $falcon.jsapi.bridge;
    _log('jsapi.bridge=' + (typeof b));
    if (b && typeof b === 'object') {
      var bk = [];
      for (var k2 in b) { bk.push(k2); }
      _log('bridge keys(' + bk.length + '): ' + bk.join(','));
      var v = b.Video;
      _log('bridge.Video=' + (typeof v));
      if (v && typeof v === 'object') {
        var vk = [];
        for (var k3 in v) { vk.push(k3); }
        _log('Video methods(' + vk.length + '): ' + vk.join(','));
      }
    }
  } catch (e2) { _log('bridge err ' + e2); }

  try {
    var mm = $falcon._modules;
    _log('_modules=' + (typeof mm));
    if (mm && typeof mm === 'object') {
      var mk = [];
      for (var k4 in mm) { mk.push(k4); }
      _log('_modules keys(' + mk.length + '): ' + mk.join(','));
    }
  } catch (e3) { _log('_modules err ' + e3); }
}

_probe();

var playerModule = {
  openSession: function () { return { id: 1 }; },
  open: function () { return { ok: false }; },
  pause: function () { return { ok: true }; },
  resume: function () { return { ok: true }; },
  seek: function () { return { ok: false }; },
  stop: function () { return { ok: true }; },
  release: function () { return { ok: true }; },
  pauseRender: function () { return { ok: true }; },
  resumeRender: function () { return { ok: true }; },
  writeDm: function () { return { ok: true }; },
  redraw: function () { return { ok: true }; },
  info: function () { return {}; },
  download: function () { return { ok: false }; },
  downloadStatus: function () { return { ok: false }; }
};

export default playerModule;

export {
  playerModule as a, playerModule as b, playerModule as c, playerModule as d,
  playerModule as e, playerModule as f, playerModule as g, playerModule as h,
  playerModule as i, playerModule as j, playerModule as k, playerModule as l,
  playerModule as m, playerModule as n, playerModule as o, playerModule as p,
  playerModule as q, playerModule as r, playerModule as s, playerModule as t,
  playerModule as u, playerModule as v, playerModule as w, playerModule as x,
  playerModule as y, playerModule as z,
  playerModule as A, playerModule as B, playerModule as C, playerModule as D,
  playerModule as E, playerModule as F, playerModule as G, playerModule as H,
  playerModule as I, playerModule as J, playerModule as K, playerModule as L,
  playerModule as M, playerModule as N, playerModule as O, playerModule as P,
  playerModule as Q, playerModule as R, playerModule as S, playerModule as T,
  playerModule as U, playerModule as V, playerModule as W, playerModule as X,
  playerModule as Y, playerModule as Z,
  playerModule as player
};
