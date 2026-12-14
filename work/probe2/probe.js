function main() {
  var out = [];
  var api = (typeof $falcon !== 'undefined' && $falcon.jsapi) ? $falcon.jsapi : null;
  if (!api) { console.warn('[P] no jsapi'); return 'no jsapi'; }
  var keys = Object.keys(api);
  console.warn('[P] jsapi keys: ' + keys.join(','));
  for (var i = 0; i < keys.length; i++) {
    var k = keys[i];
    var v = api[k];
    if (v && typeof v === 'object') {
      console.warn('[P]   ' + k + ' -> ' + Object.keys(v).join(','));
    } else {
      console.warn('[P]   ' + k + ' -> ' + (typeof v));
    }
  }
  return 'ok';
}
console.warn('[P] probe start, falcon=' + (typeof $falcon));
main();
