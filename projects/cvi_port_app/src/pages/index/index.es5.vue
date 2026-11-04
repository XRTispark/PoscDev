<template>
  <div class="page" @click="onPageClick">
    <div class="header">
      <text class="title">CVI移植工具</text>
      <text class="subtitle">X7P -&gt; S6P</text>
    </div>

    <div class="content">
      <!-- 列表视图 -->
      <div class="list-view" v-if="view === 'list'">
        <div class="list-header">
          <text class="header-text">选择 .amr 文件</text>
          <text class="scan-btn" @click="scanFiles">刷新</text>
        </div>
        <div class="list-body">
          <div class="file-item" v-for="(item, i) in files" :key="i" @click="onFileClick(item)">
            <text class="file-name">{{ item.name }}</text>
            <text class="file-size">{{ item.sizeStr }}</text>
          </div>
          <div class="empty" v-if="files.length === 0 && !loading">
            <text class="empty-text">未找到 .amr 文件
点击刷新按钮扫描</text>
          </div>
          <div class="empty" v-if="loading">
            <text class="empty-text">扫描中...</text>
          </div>
        </div>
      </div>

      <!-- 分析视图 -->
      <div class="detail-view" v-if="view === 'detail'">
        <text class="back-btn" @click="goBack">返回</text>
        <text class="detail-title">{{ curFile.name }}</text>
        <div class="info-list">
          <text class="info-line">应用: {{ info.appName }}</text>
          <text class="info-line">版本: {{ info.version }}</text>
          <text class="info-line">架构: {{ info.soArch }}</text>
        </div>
        <div class="result-box" :class="info.canPort ? 'ok' : 'no'">
          <text class="result-text">{{ info.canPort ? '可以移植' : '不可移植' }}</text>
          <text class="result-reason" v-if="!info.canPort">{{ info.reason }}</text>
        </div>
        <div class="port-btn" v-if="info.canPort" @click="startPort">
          <text class="btn-text">开始移植</text>
        </div>
      </div>

      <!-- 移植中 -->
      <div class="porting-view" v-if="view === 'porting'">
        <text class="port-title">移植中 {{ progress }}%</text>
        <div class="progress-bg">
          <div class="progress-fg" :style="{ width: progress + '%' }"></div>
        </div>
        <text class="port-step">{{ curStep }}</text>
        <div class="log-box">
          <text class="log-line" v-for="(l, i) in logs" :key="i">{{ l }}</text>
        </div>
      </div>

      <!-- 结果 -->
      <div class="result-view" v-if="view === 'result'">
        <text class="result-big" :class="portOk ? 'ok' : 'err'">{{ portOk ? '成功' : '失败' }}</text>
        <text class="result-info" v-if="portOk">{{ outName }}</text>
        <text class="result-info" v-if="portOk">{{ outSize }}</text>
        <text class="result-err" v-if="!portOk">{{ errMsg }}</text>
        <div class="result-actions">
          <div class="back-btn2" @click="goBack">
            <text class="btn-text">返回</text>
          </div>
        </div>
      </div>
    </div>

    <div class="footer">
      <text class="footer-text">{{ statusText }}</text>
    </div>
  </div>
</template>

<script>
var __indexComponent = {
  name: 'index',
  data: function() {
    return {
      view: 'list',
      files: [],
      loading: false,
      curFile: null,
      info: { appName: '', version: '', soArch: '', canPort: false, reason: '' },
      progress: 0,
      curStep: '',
      logs: [],
      portOk: false,
      outName: '',
      outSize: '',
      errMsg: '',
      statusText: '就绪'
    }
  },
  methods: {
    onPageClick: function() {
      // 防止冒泡
    },
    scanFiles: function() {
      var self = this
      self.loading = true
      self.files = []
      self.statusText = '扫描中...'

      // 初始化工作目录
      self._shellExec('mkdir -p /userdisk/cvi_port', function() {
        // 复制 cvi_bridge.so 到工作目录
        self._shellExec('cp libs/cvi_bridge.so /userdisk/cvi_port/cvi_bridge.so 2>/dev/null', function() {
          // 扫描 .amr 文件
          self._shellExec('find /userdisk -maxdepth 2 -name "*.amr" -type f 2>/dev/null', function(r) {
            var lines = r.stdout ? r.stdout.trim().split('\n') : []
            var result = []
            var processed = 0

            if (lines.length === 0 || (lines.length === 1 && !lines[0])) {
              self.loading = false
              self.statusText = '未找到文件'
              return
            }

            // 逐个获取文件大小
            for (var i = 0; i < lines.length; i++) {
              (function(path) {
                path = path.trim()
                if (!path || path.indexOf('.amr') < 0) {
                  processed++
                  if (processed >= lines.length) done()
                  return
                }
                var name = path.substring(path.lastIndexOf('/') + 1)
                self._shellExec('ls -la "' + path + '"', function(r2) {
                  var sz = 0
                  if (r2.stdout) {
                    var parts = r2.stdout.trim().split(/\s+/)
                    for (var j = 0; j < parts.length; j++) {
                      var n = parseInt(parts[j])
                      if (!isNaN(n) && n > 1000) { sz = n; break }
                    }
                  }
                  result.push({ path: path, name: name, size: sz, sizeStr: self._fmtSize(sz) })
                  processed++
                  if (processed >= lines.length) done()
                })
              })(lines[i])
            }

            function done() {
              result.sort(function(a, b) { return b.size - a.size })
              self.files = result
              self.loading = false
              self.statusText = '找到 ' + result.length + ' 个文件'
            }
          })
        })
      })
    },

    onFileClick: function(file) {
      var self = this
      self.curFile = file
      self.view = 'detail'
      self.statusText = '分析中...'
      self.info = { appName: '', version: '', soArch: '', canPort: false, reason: '' }

      var tmpDir = '/userdisk/cvi_port/atmp'
      self._shellExec('rm -rf "' + tmpDir + '" && mkdir -p "' + tmpDir + '"', function() {
        // 读取 manifest
        self._shellExec('unzip -p "' + file.path + '" manifest.json 2>/dev/null', function(mr) {
          if (mr.stdout && mr.stdout.indexOf('{') >= 0) {
            try {
              var json = mr.stdout
              if (json.charCodeAt(0) === 0xFEFF) json = json.substring(1)
              var m = JSON.parse(json)
              self.info.appName = m.appName || ''
              self.info.version = m.version || ''
            } catch(e) { self.info.reason = 'manifest解析失败' }
          }

          // 提取 .so 检查架构
          var soTmp = tmpDir + '/s.so'
          self._shellExec('unzip -p "' + file.path + '" libs/libjsapi_bridge.so > "' + soTmp + '" 2>/dev/null', function() {
            self._shellExec('test -f "' + soTmp + '" && echo 1 || echo 0', function(exr) {
              if (exr.stdout.trim() === '1') {
                // 读 ELF class byte
                self._shellExec('head -c5 "' + soTmp + '" | tail -c1 | od -An -tu1', function(cr) {
                  var cls = parseInt(cr.stdout.trim())
                  if (cls === 1) {
                    self.info.soArch = '32-bit (CVI)'
                    self.info.canPort = false
                    self.info.reason = '已是CVI架构'
                  } else if (cls === 2) {
                    self.info.soArch = '64-bit (X7P)'
                    // 检查 .so 数量
                    self._shellExec('unzip -l "' + file.path + '" 2>/dev/null | grep -c ".so"', function(lr) {
                      var cnt = parseInt(lr.stdout.trim()) || 0
                      if (cnt === 1) {
                        self.info.canPort = true
                      } else {
                        self.info.canPort = false
                        self.info.reason = cnt + '个原生库'
                      }
                      self.statusText = self.info.canPort ? '可移植' : '不可移植'
                      self._cleanup()
                    })
                    return
                  }
                  self.statusText = '分析完成'
                  self._cleanup()
                })
              } else {
                self.info.canPort = false
                self.info.reason = '无bridge.so'
                self.statusText = '分析完成'
                self._cleanup()
              }
            })
          })
        })
      })
    },

    _cleanup: function() {
      this._shellExec('rm -rf /userdisk/cvi_port/atmp', function() {})
    },

    goBack: function() {
      var self = this
      self.view = 'list'
      self.statusText = '就绪'
    },

    startPort: function() {
      var self = this
      self.view = 'porting'
      self.progress = 0
      self.curStep = '准备中...'
      self.logs = []
      self.statusText = '移植中'

      var file = self.curFile
      var cviSo = '/userdisk/cvi_port/cvi_bridge.so'
      var tmpDir = '/userdisk/cvi_port/ptmp'
      var outDir = '/userdisk/cvi_port/out'

      function addLog(msg) {
        self.logs.push(msg)
        if (self.logs.length > 10) self.logs.shift()
      }

      function setProgress(p, step) {
        self.progress = p
        if (step) self.curStep = step
      }

      // 步骤1: 准备
      self._shellExec('rm -rf "' + tmpDir + '" "' + outDir + '" && mkdir -p "' + tmpDir + '" "' + outDir + '"', function() {
        addLog('工作目录就绪')
        setProgress(10, '解压文件...')

        // 步骤2: 解压
        self._shellExec('unzip -o "' + file.path + '" -d "' + tmpDir + '" > /dev/null 2>&1', function() {
          addLog('解压完成')
          setProgress(25, '读取manifest...')

          // 步骤3: 读 manifest
          self._shellExec('cat "' + tmpDir + '/manifest.json"', function(cr) {
            var manifest
            try {
              var js = cr.stdout
              if (js.charCodeAt(0) === 0xFEFF) js = js.substring(1)
              manifest = JSON.parse(js)
            } catch(e) {
              self._portFail('manifest解析失败')
              return
            }
            addLog('应用: ' + (manifest.appName || '?'))
            setProgress(40, '校验文件...')

            // 步骤4: 校验完整性
            var cert = manifest.cert || {}
            var keys = Object.keys(cert)
            var removed = 0
            var idx = 0

            function checkNext() {
              if (idx >= keys.length) {
                if (removed > 0) addLog('移除' + removed + '个不完整文件')
                else addLog('全部校验通过')
                manifest.cert = cert
                doReplaceSo()
                return
              }
              var fname = keys[idx]
              var fpath = tmpDir + '/' + fname
              self._shellExec('test -f "' + fpath + '" && echo 1 || echo 0', function(exr) {
                if (exr.stdout.trim() !== '1') {
                  delete cert[fname]; removed++
                } else {
                  self._shellExec('wc -c < "' + fpath + '"', function(sr) {
                    var sz = parseInt(sr.stdout.trim()) || 0
                    if (sz !== cert[fname].size) {
                      delete cert[fname]; removed++
                    }
                    idx++
                    checkNext()
                  })
                  return
                }
                idx++
                checkNext()
              })
            }
            checkNext()

            function doReplaceSo() {
              setProgress(60, '替换CVI .so...')
              var soDest = tmpDir + '/libs/libjsapi_bridge.so'
              self._shellExec('cp "' + cviSo + '" "' + soDest + '"', function() {
                self._shellExec('wc -c < "' + cviSo + '"', function(sr) {
                  var cviSize = parseInt(sr.stdout.trim()) || 0
                  self._shellExec('md5sum "' + cviSo + '"', function(mr) {
                    var cviMd5 = mr.stdout.trim().split(' ')[0] || ''
                    cert['libs/libjsapi_bridge.so'] = { size: cviSize, md5: cviMd5 }
                    addLog('CVI .so已替换: ' + self._fmtSize(cviSize))
                    setProgress(75, '更新manifest...')

                    // 写回 manifest (用 heredoc)
                    var newM = JSON.stringify(manifest, null, 2)
                    var scriptPath = tmpDir + '/_w.sh'
                    var heredoc = 'cat > "' + scriptPath + '" << \'ENDOFMANIFEST\'\n' + newM + '\nENDOFMANIFEST'
                    self._shellExec(heredoc, function() {
                      self._shellExec('mv "' + scriptPath + '" "' + tmpDir + '/manifest.json"', function() {
                        setProgress(85, '重新打包...')
                        addLog('打包中...')

                        var outName = file.name.replace('.amr', '_cvi.amr')
                        var outPath = outDir + '/' + outName
                        self._shellExec('cd "' + tmpDir + '" && zip -r "' + outPath + '" . > /dev/null 2>&1', function() {
                          setProgress(95, '验证输出...')
                          self._shellExec('wc -c < "' + outPath + '"', function(sr) {
                            var outSz = parseInt(sr.stdout.trim()) || 0
                            addLog('输出大小: ' + self._fmtSize(outSz))

                            // 验证 .so
                            self._shellExec('unzip -p "' + outPath + '" libs/libjsapi_bridge.so | md5sum', function(vr) {
                              var vmd5 = vr.stdout.trim().split(' ')[0]
                              if (vmd5 === cviMd5) {
                                addLog('校验通过')
                                // 移动到 /userdisk
                                var finalPath = '/userdisk/' + outName
                                self._shellExec('cp "' + outPath + '" "' + finalPath + '"', function() {
                                  setProgress(100, '完成!')
                                  addLog('保存到: ' + finalPath)
                                  self.portOk = true
                                  self.outName = outName
                                  self.outSize = self._fmtSize(outSz)
                                  self.view = 'result'
                                  self.statusText = '移植成功'
                                })
                              } else {
                                self._portFail('.so校验失败')
                              }
                            })
                          })
                        })
                      })
                    })
                  })
                })
              })
            }
          })
        })
      })
    },

    _portFail: function(msg) {
      var self = this
      self.portOk = false
      self.errMsg = msg
      self.view = 'result'
      self.statusText = '失败'
    },

    _fmtSize: function(b) {
      if (b < 1024) return b + 'B'
      if (b < 1048576) return Math.round(b / 1024 * 10) / 10 + 'K'
      return Math.round(b / 1048576 * 100) / 100 + 'M'
    },

    _shellExec: function(cmd, callback) {
      try {
        $falcon.shell.exec(cmd, function(r) {
          if (r && r.code !== undefined) {
            callback({ code: r.code, stdout: r.stdout || '', stderr: r.stderr || '' })
          } else {
            callback({ code: 0, stdout: String(r), stderr: '' })
          }
        })
      } catch (e) {
        try {
          var res = $falcon.shell.exec(cmd)
          callback({ code: 0, stdout: String(res), stderr: '' })
        } catch (e2) {
          callback({ code: -1, stdout: '', stderr: String(e2) })
        }
      }
    }
  },

  mounted: function() {
    var self = this
    setTimeout(function() {
      self.scanFiles()
    }, 300)
  }
}

export default __indexComponent
</script>

<style lang="less" scoped>
.page {
  width: 100%;
  height: 100%;
  flex-direction: column;
  background-color: #1a1a2e;
}

.header {
  width: 100%;
  height: 44px;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  padding-left: 16px;
  padding-right: 16px;
  background-color: #16213e;
  border-bottom-width: 1px;
  border-bottom-color: #0f3460;
}

.title {
  font-size: 20px;
  font-weight: 700;
  color: #e94560;
}

.subtitle {
  font-size: 12px;
  color: #7f8c8d;
}

.content {
  flex: 1;
  flex-direction: column;
  padding: 8px 12px;
}

.list-header {
  width: 100%;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.header-text {
  font-size: 14px;
  color: #bdc3c7;
  font-weight: 600;
}

.scan-btn {
  font-size: 12px;
  color: #3498db;
  padding: 4px 10px;
  background-color: #0f3460;
  border-radius: 6px;
}

.list-body {
  flex: 1;
  flex-direction: column;
}

.file-item {
  width: 100%;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  background-color: #16213e;
  border-radius: 6px;
  margin-bottom: 4px;
}

.file-name {
  font-size: 13px;
  color: #ecf0f1;
  flex: 1;
}

.file-size {
  font-size: 11px;
  color: #7f8c8d;
}

.empty {
  flex: 1;
  align-items: center;
  justify-content: center;
}

.empty-text {
  font-size: 13px;
  color: #7f8c8d;
  text-align: center;
}

.detail-view {
  flex: 1;
  flex-direction: column;
}

.back-btn {
  font-size: 13px;
  color: #3498db;
  margin-bottom: 6px;
}

.detail-title {
  font-size: 16px;
  font-weight: 700;
  color: #ecf0f1;
  margin-bottom: 8px;
}

.info-list {
  width: 100%;
  background-color: #16213e;
  border-radius: 6px;
  padding: 10px;
  margin-bottom: 8px;
}

.info-line {
  font-size: 12px;
  color: #bdc3c7;
  margin-bottom: 3px;
}

.result-box {
  width: 100%;
  padding: 10px;
  border-radius: 6px;
  margin-bottom: 10px;
  align-items: center;
}

.result-box.ok {
  background-color: rgba(46, 204, 113, 0.2);
}

.result-box.no {
  background-color: rgba(231, 76, 60, 0.2);
}

.result-text {
  font-size: 15px;
  font-weight: 700;
}

.result-box.ok .result-text { color: #2ecc71; }
.result-box.no .result-text { color: #e74c3c; }

.result-reason {
  font-size: 11px;
  color: #bdc3c7;
  margin-top: 3px;
}

.port-btn {
  width: 100%;
  height: 40px;
  background-color: #e94560;
  border-radius: 8px;
  align-items: center;
  justify-content: center;
}

.btn-text {
  font-size: 15px;
  font-weight: 700;
  color: #ffffff;
}

.porting-view {
  flex: 1;
  flex-direction: column;
  align-items: center;
  padding-top: 12px;
}

.port-title {
  font-size: 16px;
  font-weight: 700;
  color: #ecf0f1;
  margin-bottom: 10px;
}

.progress-bg {
  width: 80%;
  height: 10px;
  background-color: #2c3e50;
  border-radius: 5px;
  overflow: hidden;
}

.progress-fg {
  height: 100%;
  background-color: #e94560;
  border-radius: 5px;
}

.port-step {
  font-size: 13px;
  color: #bdc3c7;
  margin-top: 6px;
  margin-bottom: 8px;
}

.log-box {
  width: 100%;
  flex: 1;
  background-color: #0d1117;
  border-radius: 6px;
  padding: 6px;
  flex-direction: column;
}

.log-line {
  font-size: 10px;
  color: #8b949e;
  font-family: monospace;
  margin-bottom: 1px;
}

.result-view {
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.result-big {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 12px;
}

.result-big.ok { color: #2ecc71; }
.result-big.err { color: #e74c3c; }

.result-info {
  font-size: 13px;
  color: #bdc3c7;
  margin-bottom: 3px;
}

.result-err {
  font-size: 12px;
  color: #e74c3c;
  margin-bottom: 16px;
}

.result-actions {
  width: 100%;
  flex-direction: row;
  justify-content: center;
  margin-top: 16px;
}

.back-btn2 {
  width: 160px;
  height: 38px;
  background-color: #2c3e50;
  border-radius: 8px;
  align-items: center;
  justify-content: center;
}

.footer {
  width: 100%;
  height: 24px;
  align-items: center;
  justify-content: center;
  background-color: #0d1117;
}

.footer-text {
  font-size: 10px;
  color: #6e7681;
}
</style>
