// 绕过 cli.js 顶层 require('./cli-actions/web')（webpack-dev-server 2.x -> spdy -> http-deceiver
// 用了 Node 24 已移除的 process.binding('http_parser')）。build 命令本身不需要 dev-server。
const path = require('path');
const AppInfo = require('aiot-vue-cli/src/libs/appinfo');
const deviceBuild = require('aiot-vue-cli/src/cli-actions/build');

(async () => {
  const root = process.cwd();
  const ok = await AppInfo.init(root);
  if (!ok) { console.error('AppInfo.init failed for', root); process.exit(2); }
  const cmd = { compress: true, qjsc: true, pack: true, mock: false, env: undefined };
  const ret = await deviceBuild(cmd);
  console.log('deviceBuild return:', ret);
})().catch(e => { console.error(e && e.stack || e); process.exit(1); });
