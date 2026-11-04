<template>
  <div class="page">
    <!-- 标题栏 -->
    <div class="header">
      <text class="title">CVI 移植工具</text>
      <text class="subtitle">X7P → S6P</text>
    </div>

    <!-- 主内容区 -->
    <div class="content" @click="onContentClick">
      <!-- 扫描/文件列表 -->
      <div class="file-list" v-if="view === 'list'">
        <div class="section-title">
          <text class="section-text">/userdisk 中的 .amr 文件</text>
          <text class="refresh-btn" @click="scanFiles">刷新</text>
        </div>
        <div class="scroll-area">
          <div class="file-item" v-for="(file, idx) in fileList" :key="idx" @click="selectFile(file)">
            <text class="file-name">{{ file.name }}</text>
            <text class="file-size">{{ file.size }}</text>
          </div>
          <div class="empty-tip" v-if="fileList.length === 0 && !scanning">
            <text>{{ scanTip }}</text>
          </div>
          <div class="loading-tip" v-if="scanning">
            <text>扫描中...</text>
          </div>
        </div>
      </div>

      <!-- 分析结果 -->
      <div class="analyze-view" v-if="view === 'analyze'">
        <text class="back-btn" @click="goBack">← 返回</text>
        <text class="analyze-title">{{ selectedFile.name }}</text>
        <div class="info-box">
          <text class="info-line">应用名: {{ analyzeResult.appName }}</text>
          <text class="info-line">appid: {{ analyzeResult.appid }}</text>
          <text class="info-line">版本: {{ analyzeResult.version }}</text>
          <text class="info-line">文件数: {{ analyzeResult.fileCount }}</text>
          <text class="info-line">.so 架构: {{ analyzeResult.soArch }}</text>
          <text class="info-line">.so 大小: {{ analyzeResult.soSize }}</text>
        </div>
        <div class="status-box" :class="canPort ? 'ok' : 'fail'">
          <text class="status-text">{{ canPort ? '✓ 可以移植' : '✗ 不可移植' }}</text>
          <text class="status-reason" v-if="!canPort">{{ analyzeResult.reason }}</text>
        </div>
        <div class="action-btn port-btn" v-if="canPort" @click="startPort">
          <text class="btn-text">开始移植</text>
        </div>
      </div>

      <!-- 移植进度 -->
      <div class="port-view" v-if="view === 'porting'">
        <text class="port-title">移植中...</text>
        <div class="progress-bar">
          <div class="progress-fill" :style="{ width: progress + '%' }"></div>
        </div>
        <text class="progress-text">{{ progress }}%</text>
        <text class="port-step">{{ currentStep }}</text>
        <div class="log-area">
          <text class="log-line" v-for="(line, idx) in portLog" :key="idx">{{ line }}</text>
        </div>
      </div>

      <!-- 结果 -->
      <div class="result-view" v-if="view === 'result'">
        <div class="result-icon" :class="portSuccess ? 'ok' : 'fail'">
          <text class="icon-text">{{ portSuccess ? '✓' : '✗' }}</text>
        </div>
        <text class="result-title">{{ portSuccess ? '移植成功!' : '移植失败' }}</text>
        <text class="result-info" v-if="portSuccess">{{ outputFile }}</text>
        <text class="result-info" v-if="portSuccess">{{ outputSize }}</text>
        <text class="result-err" v-if="!portSuccess">{{ errorMsg }}</text>
        <div class="result-actions">
          <div class="action-btn secondary" @click="goBack">
            <text class="btn-text">返回列表</text>
          </div>
          <div class="action-btn primary" v-if="portSuccess" @click="installApp">
            <text class="btn-text">安装到笔</text>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部状态栏 -->
    <div class="footer">
      <text class="footer-text">{{ statusText }}</text>
    </div>
  </div>
</template>

<script>
// ========== 核心移植逻辑 ==========

// 常量
const CVI_SO_NAME = 'cvi_bridge.so'
const SO_KEY = 'libs/libjsapi_bridge.so'
const WORK_DIR = '/userdisk/cvi_port'
const SCAN_DIR = '/userdisk'

// Shell 执行封装
function shellExec(cmd) {
  return new Promise((resolve, reject) => {
    try {
      $falcon.shell.exec(cmd, (result) => {
        if (result && result.code !== undefined) {
          resolve({
            code: result.code,
            stdout: result.stdout || '',
            stderr: result.stderr || ''
          })
        } else {
          resolve({ code: 0, stdout: String(result), stderr: '' })
        }
      })
    } catch (e) {
      // 兼容不同的 ShellBridge API
      try {
        const res = $falcon.shell.exec(cmd)
        resolve({ code: 0, stdout: String(res), stderr: '' })
      } catch (e2) {
        reject(e2)
      }
    }
  })
}

// 简易 MD5（通过 busybox md5sum）
async function md5File(path) {
  const r = await shellExec('md5sum "' + path + '" 2>/dev/null')
  if (r.code === 0 && r.stdout) {
    return r.stdout.split(' ')[0].trim()
  }
  return ''
}

// 获取文件大小
async function fileSize(path) {
  const r = await shellExec('wc -c < "' + path + '" 2>/dev/null')
  if (r.code === 0 && r.stdout) {
    return parseInt(r.stdout.trim())
  }
  return 0
}

// 检查文件是否存在
async function fileExists(path) {
  const r = await shellExec('test -f "' + path + '" && echo yes || echo no')
  return r.stdout.trim() === 'yes'
}

// 扫描目录中的 .amr 文件
async function scanAmrFiles(dir) {
  const files = []
  const r = await shellExec('find "' + dir + '" -maxdepth 3 -name "*.amr" -type f 2>/dev/null')
  if (r.code === 0 && r.stdout) {
    const lines = r.stdout.trim().split('\n')
    for (let line of lines) {
      line = line.trim()
      if (line && line.endsWith('.amr')) {
        const szR = await shellExec('ls -la "' + line + '" 2>/dev/null | awk "{print \\$5}"')
        let sz = 0
        if (szR.stdout) {
          sz = parseInt(szR.stdout.trim())
        }
        const name = line.split('/').pop()
        files.push({
          path: line,
          name: name,
          size: sz,
          sizeStr: formatSize(sz)
        })
      }
    }
  }
  files.sort((a, b) => b.size - a.size)
  return files
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(2) + ' MB'
}

// 分析 .amr 文件
async function analyzeAmr(filePath) {
  const result = {
    appName: '',
    appid: '',
    version: '',
    fileCount: 0,
    soArch: '未知',
    soSize: 0,
    soSizeStr: '',
    canPort: false,
    reason: '',
    soFiles: []
  }

  // 尝试读取 manifest（通过 unzip）
  const tmpDir = WORK_DIR + '/analyze_tmp'
  await shellExec('rm -rf "' + tmpDir + '" && mkdir -p "' + tmpDir + '"')

  const unzipR = await shellExec('unzip -l "' + filePath + '" 2>&1 | head -50')
  if (unzipR.code !== 0 && !unzipR.stdout) {
    result.reason = '无法读取 ZIP 文件'
    return result
  }

  // 提取 manifest.json
  const manifestR = await shellExec('unzip -p "' + filePath + '" manifest.json 2>/dev/null')
  if (manifestR.code === 0 && manifestR.stdout && manifestR.stdout.indexOf('{') >= 0) {
    try {
      // 清理 BOM
      let jsonStr = manifestR.stdout
      if (jsonStr.charCodeAt(0) === 0xFEFF) {
        jsonStr = jsonStr.substring(1)
      }
      const m = JSON.parse(jsonStr)
      result.appName = m.appName || ''
      result.appid = m.appid || ''
      result.version = m.version || ''
      result.fileCount = m.cert ? Object.keys(m.cert).length : 0
    } catch (e) {
      result.reason = 'manifest.json 解析失败: ' + e.message
    }
  }

  // 检查 .so 文件
  const soListR = await shellExec('unzip -l "' + filePath + '" 2>/dev/null | grep "\.so"')
  if (soListR.code === 0 && soListR.stdout) {
    const lines = soListR.stdout.trim().split('\n')
    for (let line of lines) {
      const parts = line.trim().split(/\s+/)
      if (parts.length >= 4) {
        const fname = parts[parts.length - 1]
        if (fname.endsWith('.so')) {
          result.soFiles.push(fname)
        }
      }
    }
  }

  // 提取 .so 检查架构
  if (result.soFiles.indexOf(SO_KEY) >= 0) {
    const soTmp = tmpDir + '/libjsapi_bridge.so'
    await shellExec('unzip -p "' + filePath + '" ' + SO_KEY + ' > "' + soTmp + '" 2>/dev/null')
    const exists = await fileExists(soTmp)
    if (exists) {
      const sz = await fileSize(soTmp)
      result.soSize = sz
      result.soSizeStr = formatSize(sz)

      // 检查 ELF 头
      const elfR = await shellExec('head -c 20 "' + soTmp + '" | od -A x -t x1z | head -1')
      if (elfR.stdout && elfR.stdout.indexOf('7f 45 4c 46') >= 0) {
        // ELF 文件，第 5 字节是 EI_CLASS
        const classR = await shellExec('head -c 5 "' + soTmp + '" | tail -c 1 | od -A n -t u1')
        const eiClass = parseInt(classR.stdout.trim())
        if (eiClass === 1) {
          result.soArch = '32-bit ARM (已为 CVI)'
          result.canPort = false
          result.reason = '已经是 CVI 架构，无需移植'
        } else if (eiClass === 2) {
          result.soArch = '64-bit (X7P/RK-GST)'
          // 检查是否只有一个 .so
          if (result.soFiles.length === 1) {
            result.canPort = true
          } else {
            result.canPort = false
            result.reason = '存在 ' + result.soFiles.length + ' 个原生库，可能有额外 ARM64 依赖'
          }
        }
      }
    }
  } else if (result.soFiles.length > 0) {
    result.canPort = false
    result.reason = '使用非标准原生库: ' + result.soFiles[0]
  } else {
    result.canPort = false
    result.reason = '未找到原生库'
  }

  // 清理
  await shellExec('rm -rf "' + tmpDir + '"')

  return result
}

// 执行移植
async function portAmr(filePath, cviSoPath, onProgress, onLog) {
  const tmpDir = WORK_DIR + '/port_tmp'
  const outDir = WORK_DIR + '/output'

  // 清理工作目录
  await shellExec('rm -rf "' + tmpDir + '" && mkdir -p "' + tmpDir + '" && mkdir -p "' + outDir + '"')
  onLog('工作目录就绪')

  // 步骤1: 解压
  onProgress(10, '解压文件...')
  onLog('解压: ' + filePath)
  const unzipR = await shellExec('unzip -o "' + filePath + '" -d "' + tmpDir + '" 2>&1')
  if (unzipR.code > 1) {
    // unzip 返回 1 表示有警告（如截断 ZIP），仍可继续
    onLog('解压完成 (有警告，可能是截断 ZIP)')
  } else {
    onLog('解压完成')
  }

  // 步骤2: 读取 manifest
  onProgress(20, '读取 manifest...')
  const manifestPath = tmpDir + '/manifest.json'
  const manifestExists = await fileExists(manifestPath)
  if (!manifestExists) {
    throw new Error('manifest.json 不存在')
  }

  const catR = await shellExec('cat "' + manifestPath + '"')
  let manifest
  try {
    let jsonStr = catR.stdout
    if (jsonStr.charCodeAt(0) === 0xFEFF) {
      jsonStr = jsonStr.substring(1)
    }
    manifest = JSON.parse(jsonStr)
  } catch (e) {
    throw new Error('manifest.json 解析失败: ' + e.message)
  }
  onLog('manifest 读取成功: ' + (manifest.appName || 'unknown'))

  // 步骤3: 检查完整性，移除缺失文件
  onProgress(30, '校验文件完整性...')
  const cert = manifest.cert || {}
  const certKeys = Object.keys(cert)
  let missingCount = 0
  let badCount = 0

  for (let i = 0; i < certKeys.length; i++) {
    const fname = certKeys[i]
    const fpath = tmpDir + '/' + fname
    const exists = await fileExists(fpath)

    if (!exists) {
      delete cert[fname]
      missingCount++
      continue
    }

    const sz = await fileSize(fpath)
    if (sz !== cert[fname].size) {
      delete cert[fname]
      badCount++
    }
  }

  if (missingCount > 0 || badCount > 0) {
    onLog('移除 ' + (missingCount + badCount) + ' 个不完整文件 (缺失:' + missingCount + ', 损坏:' + badCount + ')')
  } else {
    onLog('全部 ' + certKeys.length + ' 个文件校验通过')
  }

  manifest.cert = cert

  // 步骤4: 替换 .so
  onProgress(50, '替换 CVI .so...')
  const soDest = tmpDir + '/' + SO_KEY
  const cpR = await shellExec('cp "' + cviSoPath + '" "' + soDest + '"')
  if (cpR.code !== 0) {
    throw new Error('复制 .so 失败')
  }

  const cviSize = await fileSize(cviSoPath)
  const cviMd5 = await md5File(cviSoPath)

  manifest.cert[SO_KEY] = {
    size: cviSize,
    md5: cviMd5
  }
  onLog('CVI .so 已替换: ' + formatSize(cviSize))

  // 步骤5: 写回 manifest
  onProgress(60, '更新 manifest...')
  const newManifestStr = JSON.stringify(manifest, null, 2)
  // 写入文件
  await shellExec('echo \'' + newManifestStr.replace(/'/g, "'\\''") + '\' > "' + manifestPath + '"')
  onLog('manifest 已更新')

  // 步骤6: 重新打包
  onProgress(70, '重新打包...')
  const baseName = filePath.split('/').pop()
  const nameNoExt = baseName.replace('.amr', '')
  const outName = nameNoExt + '_cvi.amr'
  const outPath = outDir + '/' + outName

  // 删除旧输出
  await shellExec('rm -f "' + outPath + '"')

  // 用 zip 命令重新打包
  const zipR = await shellExec('cd "' + tmpDir + '" && zip -r "' + outPath + '" . 2>&1 | tail -3')
  onLog('打包完成')

  // 步骤7: 验证输出
  onProgress(90, '验证输出...')
  const outExists = await fileExists(outPath)
  if (!outExists) {
    throw new Error('输出文件不存在')
  }

  const outSz = await fileSize(outPath)
  onLog('输出大小: ' + formatSize(outSz))

  // 验证 .so
  const verifyR = await shellExec('unzip -p "' + outPath + '" ' + SO_KEY + ' | md5sum')
  if (verifyR.stdout) {
    const verifyMd5 = verifyR.stdout.split(' ')[0].trim()
    if (verifyMd5 !== cviMd5) {
      throw new Error('.so 校验失败')
    }
    onLog('.so MD5 校验通过')
  }

  onProgress(100, '完成!')
  onLog('移植成功!')

  // 移动到 userdisk 根目录方便访问
  const finalPath = SCAN_DIR + '/' + outName
  await shellExec('cp "' + outPath + '" "' + finalPath + '"')

  return {
    outputPath: finalPath,
    outputName: outName,
    outputSize: outSz,
    outputSizeStr: formatSize(outSz)
  }
}

// 安装应用
async function installAmr(amrPath) {
  const r = await shellExec(
    'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install "' + amrPath + '" 2>&1'
  )
  return {
    code: r.code,
    output: r.stdout + (r.stderr || '')
  }
}

// ========== Vue 组件 ==========

export default {
  name: 'index',
  data() {
    return {
      view: 'list', // list | analyze | porting | result
      fileList: [],
      scanning: false,
      scanTip: '点击「刷新」扫描 .amr 文件',
      selectedFile: null,
      analyzeResult: {
        appName: '',
        appid: '',
        version: '',
        fileCount: 0,
        soArch: '',
        soSize: 0,
        reason: ''
      },
      canPort: false,
      progress: 0,
      currentStep: '',
      portLog: [],
      portSuccess: false,
      outputFile: '',
      outputSize: '',
      errorMsg: '',
      statusText: '就绪',
      cviSoReady: false
    }
  },
  methods: {
    onContentClick() {
      // 占位，防止冒泡问题
    },

    async scanFiles() {
      const self = this
      self.scanning = true
      self.scanTip = '扫描中...'
      self.fileList = []

      try {
        // 初始化工作目录
        await shellExec('mkdir -p "' + WORK_DIR + '"')

        // 检查 CVI .so 是否已存在于工作目录
        const soInWork = WORK_DIR + '/' + CVI_SO_NAME
        const soExists = await fileExists(soInWork)

        if (!soInWork) {
          // 从应用资源复制
          // 注意: 应用资源路径需要在运行时确定
          // 先尝试从应用目录找
          const appDir = '/userdisk/secondary/miniapp/data/mini_app/pkg/' + $falcon.appid + '/a/libs'
          const appSo = appDir + '/' + CVI_SO_NAME
          const appSoExists = await fileExists(appSo)
          if (appSoExists) {
            await shellExec('cp "' + appSo + '" "' + soInWork + '"')
            self.cviSoReady = true
          }
        } else {
          self.cviSoReady = true
        }

        const files = await scanAmrFiles(SCAN_DIR)
        self.fileList = files

        if (files.length === 0) {
          self.scanTip = '未找到 .amr 文件\n请将文件放到 /userdisk 目录'
        } else {
          self.scanTip = '找到 ' + files.length + ' 个文件'
        }
      } catch (e) {
        self.scanTip = '扫描失败: ' + e.message
        console.error('scan error:', e)
      }

      self.scanning = false
    },

    async selectFile(file) {
      const self = this
      self.selectedFile = file
      self.view = 'analyze'
      self.statusText = '分析中...'

      try {
        const result = await analyzeAmr(file.path)
        self.analyzeResult = result
        self.canPort = result.canPort
        self.statusText = result.canPort ? '可以移植' : '不可移植'
      } catch (e) {
        self.analyzeResult.reason = '分析失败: ' + e.message
        self.canPort = false
        self.statusText = '分析失败'
      }
    },

    goBack() {
      const self = this
      self.view = 'list'
      self.statusText = '就绪'
    },

    async startPort() {
      const self = this
      self.view = 'porting'
      self.progress = 0
      self.currentStep = '准备中...'
      self.portLog = []
      self.statusText = '移植中...'

      try {
        const cviSoPath = WORK_DIR + '/' + CVI_SO_NAME

        const result = await portAmr(
          self.selectedFile.path,
          cviSoPath,
          (pct, step) => {
            self.progress = pct
            if (step) self.currentStep = step
          },
          (msg) => {
            self.portLog.push(msg)
            // 保持最新 10 条
            if (self.portLog.length > 10) {
              self.portLog.shift()
            }
          }
        )

        self.portSuccess = true
        self.outputFile = result.outputName
        self.outputSize = result.outputSizeStr
        self.view = 'result'
        self.statusText = '移植成功'

      } catch (e) {
        self.portSuccess = false
        self.errorMsg = e.message
        self.view = 'result'
        self.statusText = '移植失败'
      }
    },

    async installApp() {
      const self = this
      self.statusText = '安装中...'

      try {
        const outPath = SCAN_DIR + '/' + self.outputFile
        const r = await installAmr(outPath)

        if (r.code === 0 && r.output.indexOf('success') >= 0) {
          self.statusText = '安装成功!'
          // 简单提示
        } else {
          self.statusText = '安装: ' + (r.output || 'code=' + r.code)
        }
      } catch (e) {
        self.statusText = '安装失败: ' + e.message
      }
    }
  },

  mounted() {
    const self = this
    // 启动时自动扫描
    self.setTimeout(() => {
      self.scanFiles()
    }, 500)
  }
}
</script>

<style lang="less" scoped>
.page {
  width: 100%;
  height: 100%;
  flex-direction: column;
  background-color: #1a1a2e;
}

/* 标题栏 */
.header {
  width: 100%;
  height: 50px;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  padding-left: 20px;
  padding-right: 20px;
  background-color: #16213e;
  border-bottom-width: 1px;
  border-bottom-color: #0f3460;
}

.title {
  font-size: 22px;
  font-weight: 700;
  color: #e94560;
}

.subtitle {
  font-size: 14px;
  color: #7f8c8d;
}

/* 内容区 */
.content {
  flex: 1;
  flex-direction: column;
  padding: 10px 15px;
}

/* 列表视图 */
.section-title {
  width: 100%;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.section-text {
  font-size: 15px;
  color: #bdc3c7;
  font-weight: 600;
}

.refresh-btn {
  font-size: 13px;
  color: #3498db;
  padding: 4px 10px;
  background-color: #0f3460;
  border-radius: 6px;
}

.scroll-area {
  flex: 1;
  flex-direction: column;
}

.file-item {
  width: 100%;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  background-color: #16213e;
  border-radius: 8px;
  margin-bottom: 6px;
}

.file-name {
  font-size: 15px;
  color: #ecf0f1;
  flex: 1;
}

.file-size {
  font-size: 12px;
  color: #7f8c8d;
}

.empty-tip, .loading-tip {
  flex: 1;
  align-items: center;
  justify-content: center;
}

.empty-tip text, .loading-tip text {
  font-size: 14px;
  color: #7f8c8d;
  text-align: center;
}

/* 分析视图 */
.analyze-view {
  flex: 1;
  flex-direction: column;
}

.back-btn {
  font-size: 14px;
  color: #3498db;
  margin-bottom: 8px;
}

.analyze-title {
  font-size: 18px;
  font-weight: 700;
  color: #ecf0f1;
  margin-bottom: 10px;
}

.info-box {
  width: 100%;
  background-color: #16213e;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 10px;
}

.info-line {
  font-size: 13px;
  color: #bdc3c7;
  margin-bottom: 4px;
}

.status-box {
  width: 100%;
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 12px;
  align-items: center;
}

.status-box.ok {
  background-color: rgba(46, 204, 113, 0.2);
}

.status-box.fail {
  background-color: rgba(231, 76, 60, 0.2);
}

.status-text {
  font-size: 16px;
  font-weight: 700;
}

.status-box.ok .status-text {
  color: #2ecc71;
}

.status-box.fail .status-text {
  color: #e74c3c;
}

.status-reason {
  font-size: 12px;
  color: #bdc3c7;
  margin-top: 4px;
}

/* 按钮 */
.action-btn {
  width: 100%;
  height: 44px;
  border-radius: 10px;
  align-items: center;
  justify-content: center;
  margin-bottom: 8px;
}

.port-btn {
  background-color: #e94560;
}

.action-btn.primary {
  background-color: #e94560;
}

.action-btn.secondary {
  background-color: #2c3e50;
}

.btn-text {
  font-size: 16px;
  font-weight: 700;
  color: #ffffff;
}

/* 移植进度视图 */
.port-view {
  flex: 1;
  flex-direction: column;
  align-items: center;
  padding-top: 20px;
}

.port-title {
  font-size: 18px;
  font-weight: 700;
  color: #ecf0f1;
  margin-bottom: 15px;
}

.progress-bar {
  width: 80%;
  height: 12px;
  background-color: #2c3e50;
  border-radius: 6px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background-color: #e94560;
  border-radius: 6px;
}

.progress-text {
  font-size: 24px;
  font-weight: 700;
  color: #e94560;
  margin-top: 10px;
  margin-bottom: 8px;
}

.port-step {
  font-size: 14px;
  color: #bdc3c7;
  margin-bottom: 12px;
}

.log-area {
  width: 100%;
  flex: 1;
  background-color: #0d1117;
  border-radius: 8px;
  padding: 8px;
  flex-direction: column;
}

.log-line {
  font-size: 11px;
  color: #8b949e;
  font-family: monospace;
  margin-bottom: 2px;
}

/* 结果视图 */
.result-view {
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.result-icon {
  width: 80px;
  height: 80px;
  border-radius: 40px;
  align-items: center;
  justify-content: center;
  margin-bottom: 15px;
}

.result-icon.ok {
  background-color: rgba(46, 204, 113, 0.3);
}

.result-icon.fail {
  background-color: rgba(231, 76, 60, 0.3);
}

.icon-text {
  font-size: 40px;
  font-weight: 700;
}

.result-icon.ok .icon-text {
  color: #2ecc71;
}

.result-icon.fail .icon-text {
  color: #e74c3c;
}

.result-title {
  font-size: 22px;
  font-weight: 700;
  color: #ecf0f1;
  margin-bottom: 10px;
}

.result-info {
  font-size: 14px;
  color: #bdc3c7;
  margin-bottom: 4px;
}

.result-err {
  font-size: 13px;
  color: #e74c3c;
  margin-bottom: 20px;
  text-align: center;
  padding: 0 20px;
}

.result-actions {
  width: 100%;
  flex-direction: row;
  justify-content: space-between;
  padding: 0 20px;
  margin-top: 20px;
}

.result-actions .action-btn {
  width: 45%;
}

/* 底部状态栏 */
.footer {
  width: 100%;
  height: 28px;
  align-items: center;
  justify-content: center;
  background-color: #0d1117;
}

.footer-text {
  font-size: 11px;
  color: #6e7681;
}
</style>
