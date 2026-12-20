omorashi.org 词典笔中转服务（Windows）
======================================

文件必须放在同一目录：
  relay.py / cookies.py / fetch.py / parse.py / start_relay.cmd

启动：
  1) 安装 Python 3（勾选 Add python.exe to PATH）
  2) 双击 start_relay.cmd
     （首次会自动安装 websocket-client，并会拉起有头 Edge 过 Cloudflare 挑战）
  3) 或命令行：cd 到本目录后执行
     py -3 relay.py --port 3080
  4) 浏览器打开 http://127.0.0.1:3080/api/health 确认 cfOk=true

常见问题：
  - relay.py 不能单独拷出来运行，会报 No module named 'cookies'。
  - 缺少依赖 websocket-client：py -3 -m pip install websocket-client
  - cf_clearance 过期（全站 403 / cf_expired）：py -3 cookies.py --force
  - 登录失败时 /api/login 会返回 {ok:false, error, message, detail}，
    message 里是具体原因（账号密码错 / 缺 csrfKey / cookie 未保持等）。
  - 设备 POST 发不出 body，客户端登录走 GET /api/login?auth=&password=；
    relay 同时兼容 POST /api/login。
