// 探针页面：检查设备注入的 bridge 上有哪些模块、Video 有哪些方法
// 用于确认移植接口是否成立

var __indexComponent = {
  name: 'index',
  data: function () {
    return {
      line1: 'probing...',
      line2: '',
      line3: ''
    };
  },
  mounted: function () {
    var info = [];
    try {
      info.push('bridge=' + (typeof bridge));
      var keys = [];
      if (typeof bridge === 'object' && bridge) {
        for (var k in bridge) { keys.push(k); }
      }
      info.push('modules=[' + keys.join(',') + ']');
    } catch (e) {
      info.push('bridge err:' + e);
    }
    this.line1 = info.join(' ');

    var m = [];
    var v = null;
    try {
      v = (typeof bridge === 'object' && bridge) ? bridge.Video : null;
      if (v && typeof v === 'object') {
        for (var k2 in v) { m.push(k2); }
      }
    } catch (e2) {
      m.push('ERR:' + e2);
    }
    this.line2 = 'Video(' + (typeof v) + ')[' + m.length + ']:' + m.join(',');

    try {
      var env = $falcon.env || {};
      this.line3 = 'viewport=' + env.screenWidth + 'x' + env.screenHeight;
    } catch (e3) {
      this.line3 = 'env err:' + e3;
    }

    console.warn('[PROBE] ' + this.line1);
    console.warn('[PROBE] ' + this.line2);
    console.warn('[PROBE] ' + this.line3);
  },
  render: function () {
    var self = this;
    var line1 = self.line1;
    var line2 = self.line2;
    var line3 = self.line3;
    return _c('div', { staticClass: 'probe' }, [
      _c('text', { staticClass: 't' }, [_v(_s(line1))]),
      _c('text', { staticClass: 't' }, [_v(_s(line2))]),
      _c('text', { staticClass: 't' }, [_v(_s(line3))])
    ]);
  },
  staticRenderFns: []
};
