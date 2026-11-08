// player-13790b74.js — 深挖 __JSAPI / _modules / _serviceMap
var _log = function (m) {
  try { console.warn('[player-adapter] ' + m); } catch (e) {}
};

function _keysOf(o, label) {
  try {
    if (!o || typeof o !== 'object') { _log(label + ' = ' + (typeof o)); return; }
    var ks = [];
    for (var k in o) { ks.push(k); }
    _log(label + ' keys(' + ks.length + '): ' + ks.join('|'));
  } catch (e) { _log(label + ' err ' + e); }
}

function _dump() {
  _log('=== deep dump ===');

  _keysOf($falcon.__JSAPI, '__JSAPI');
  _keysOf($falcon._modules, '_modules');
  _keysOf($falcon._serviceMap, '_serviceMap');
  _keysOf($falcon.$app, '$app');

  // __JSAPI 里是否有 Video / bridge
  try {
    var j = $falcon.__JSAPI;
    if (j && typeof j === 'object') {
      _log('__JSAPI.Video=' + (typeof j.Video));
      _log('__JSAPI.bridge=' + (typeof j.bridge));
      _log('__JSAPI.player=' + (typeof j.player));
    }
  } catch (e) {}

  // $app 里是否有 bridges
  try {
    var a = $falcon.$app;
    if (a && typeof a === 'object') {
      var ak = [];
      for (var k2 in a) { ak.push(k2); }
      _log('$app keys(' + ak.length + '): ' + ak.join('|'));
    }
  } catch (e) {}

  _log('=== deep dump end ===');
}

_dump();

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
