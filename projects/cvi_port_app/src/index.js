// ===== CVI Port Tool - Simple CLI-style UI =====
// 纯文本界面，用按键操作，不依赖 Vue

// 常量
var CVI_SO_NAME = 'cvi_bridge.so'
var SO_KEY = 'libs/libjsapi_bridge.so'
var WORK_DIR = '/userdisk/cvi_port'
var SCAN_DIR = '/userdisk'

// 状态
var state = 'list' // list | analyze | porting | result
var fileList = []
var selectedIdx = 0
var analyzeResult = null
var progress = 0
var logLines = []
var resultInfo = ''
var errorMsg = ''
var cviSoReady = false

// ===== Shell 工具 =====
function shell(cmd) {
  return new Promise(function(resolve) {
    try {
      $falcon.shell.exec(cmd, function(r) {
        if (r && r.code !== undefined) {
          resolve({ code: r.code, stdout: r.stdout || '', stderr: r.stderr || '' })
        } else {
          resolve({ code: 0, stdout: String(r), stderr: '' })
        }
      })
    } catch (e) {
      resolve({ code: -1, stdout: '', stderr: String(e) })
    }
  })
}

function fileExists(path) {
  return shell('test -f "' + path + '" && echo 1 || echo 0').then(function(r) {
    return r.stdout.trim() === '1'
  })
}

function fileSize(path) {
  return shell('wc -c < "' + path + '"').then(function(r) {
    return parseInt(r.stdout.trim()) || 0
  })
}

function md5sum(path) {
  return shell('md5sum "' + path + '"').then(function(r) {
    return r.stdout.trim().split(' ')[0] || ''
  })
}

function fmtSize(b) {
  if (b < 1024) return b + 'B'
  if (b < 1048576) return (b/1024).toFixed(1) + 'K'
  return (b/1048576).toFixed(2) + 'M'
}

function addLog(msg) {
  logLines.push(msg)
  if (logLines.length > 12) logLines.shift()
  render()
}

// ===== 扫描文件 =====
async function scanFiles() {
  state = 'scanning'
  render()
  
  await shell('mkdir -p "' + WORK_DIR + '"')
  
  // 检查 CVI .so
  var workSo = WORK_DIR + '/' + CVI_SO_NAME
  var soExists = await fileExists(workSo)
  if (!soExists) {
    // 从应用资源复制
    await shell('cp libs/' + CVI_SO_NAME + ' "' + workSo + '" 2>/dev/null')
    soExists = await fileExists(workSo)
  }
  cviSoReady = soExists
  
  // 扫描 .amr 文件
  var r = await shell('find "' + SCAN_DIR + '" -maxdepth 2 -name "*.amr" -type f 2>/dev/null')
  fileList = []
  if (r.stdout) {
    var lines = r.stdout.trim().split('\n')
    for (var i = 0; i < lines.length; i++) {
      var path = lines[i].trim()
      if (!path || !path.endsWith('.amr')) continue
      var sz = await fileSize(path)
      var name = path.substring(path.lastIndexOf('/') + 1)
      fileList.push({ path: path, name: name, size: sz, sizeStr: fmtSize(sz) })
    }
  }
  
  fileList.sort(function(a, b) { return b.size - a.size })
  selectedIdx = 0
  state = 'list'
  render()
}

// ===== 分析文件 =====
async function analyzeFile(file) {
  state = 'analyzing'
  render()
  
  var result = { appName: '', appid: '', version: '', soArch: '', canPort: false, reason: '' }
  
  var tmpDir = WORK_DIR + '/atmp'
  await shell('rm -rf "' + tmpDir + '" && mkdir -p "' + tmpDir + '"')
  
  // 读取 manifest
  var mr = await shell('unzip -p "' + file.path + '" manifest.json 2>/dev/null')
  if (mr.stdout && mr.stdout.indexOf('{') >= 0) {
    try {
      var json = mr.stdout
      if (json.charCodeAt(0) === 0xFEFF) json = json.substring(1)
      var m = JSON.parse(json)
      result.appName = m.appName || ''
      result.appid = m.appid || ''
      result.version = m.version || ''
    } catch(e) { result.reason = 'manifest解析失败' }
  }
  
  // 检查 .so 架构
  var soPath = tmpDir + '/bridge.so'
  await shell('unzip -p "' + file.path + '" ' + SO_KEY + ' > "' + soPath + '" 2>/dev/null')
  var soExists = await fileExists(soPath)
  
  if (soExists) {
    var sz = await fileSize(soPath)
    result.soSize = sz
    
    // 读 ELF class byte
    var cr = await shell('head -c5 "' + soPath + '" | tail -c1 | od -An -tu1')
    var cls = parseInt(cr.stdout.trim())
    
    if (cls === 1) {
      result.soArch = '32-bit (CVI)'
      result.canPort = false
      result.reason = '已是CVI架构'
    } else if (cls === 2) {
      result.soArch = '64-bit (X7P)'
      // 检查是否只有一个 .so
      var lr = await shell('unzip -l "' + file.path + '" 2>/dev/null | grep -c "\.so"')
      var soCount = parseInt(lr.stdout.trim()) || 0
      if (soCount === 1) {
        result.canPort = true
      } else {
        result.canPort = false
        result.reason = soCount + '个原生库'
      }
    }
  } else {
    result.canPort = false
    result.reason = '无libjsapi_bridge.so'
  }
  
  await shell('rm -rf "' + tmpDir + '"')
  analyzeResult = result
  state = 'analyze'
  render()
}

// ===== 移植 =====
async function doPort(file) {
  state = 'porting'
  progress = 0
  logLines = []
  render()
  
  try {
    var cviSoPath = WORK_DIR + '/' + CVI_SO_NAME
    var tmpDir = WORK_DIR + '/ptmp'
    var outDir = WORK_DIR + '/out'
    
    addLog('开始移植: ' + file.name)
    
    // 准备
    progress = 5
    await shell('rm -rf "' + tmpDir + '" "' + outDir + '" && mkdir -p "' + tmpDir + '" "' + outDir + '"')
    addLog('工作目录就绪')
    
    // 解压
    progress = 15
    addLog('解压中...')
    await shell('unzip -o "' + file.path + '" -d "' + tmpDir + '" > /dev/null 2>&1')
    addLog('解压完成')
    
    // 读取 manifest
    progress = 30
    var catR = await shell('cat "' + tmpDir + '/manifest.json"')
    var manifest
    try {
      var js = catR.stdout
      if (js.charCodeAt(0) === 0xFEFF) js = js.substring(1)
      manifest = JSON.parse(js)
    } catch(e) { throw new Error('manifest解析失败') }
    addLog('应用: ' + (manifest.appName || '?'))
    
    // 校验完整性
    progress = 45
    addLog('校验文件...')
    var cert = manifest.cert || {}
    var keys = Object.keys(cert)
    var removed = 0
    for (var i = 0; i < keys.length; i++) {
      var fp = tmpDir + '/' + keys[i]
      var ex = await fileExists(fp)
      if (!ex) { delete cert[keys[i]]; removed++; continue }
      var s = await fileSize(fp)
      if (s !== cert[keys[i]].size) { delete cert[keys[i]]; removed++ }
    }
    if (removed > 0) addLog('移除' + removed + '个不完整文件')
    else addLog('全部校验通过')
    manifest.cert = cert
    
    // 替换 .so
    progress = 60
    addLog('替换CVI .so...')
    await shell('cp "' + cviSoPath + '" "' + tmpDir + '/' + SO_KEY + '"')
    var cviSize = await fileSize(cviSoPath)
    var cviMd5 = await md5sum(cviSoPath)
    manifest.cert[SO_KEY] = { size: cviSize, md5: cviMd5 }
    addLog('已替换: ' + fmtSize(cviSize))
    
    // 写回 manifest
    progress = 75
    addLog('更新manifest...')
    var newM = JSON.stringify(manifest, null, 2)
    // 用 heredoc 方式写入
    var scriptPath = tmpDir + '/_write_manifest.sh'
    await shell('cat > "' + scriptPath + '" << \'ENDOFMANIFEST\'\n' + newM + '\nENDOFMANIFEST')
    await shell('mv "' + scriptPath + '" "' + tmpDir + '/manifest.json"')
    
    // 打包
    progress = 85
    addLog('重新打包...')
    var outName = file.name.replace('.amr', '_cvi.amr')
    var outPath = outDir + '/' + outName
    await shell('cd "' + tmpDir + '" && zip -r "' + outPath + '" . > /dev/null 2>&1')
    
    // 验证
    progress = 95
    addLog('验证输出...')
    var outSz = await fileSize(outPath)
    var vr = await shell('unzip -p "' + outPath + '" ' + SO_KEY + ' | md5sum')
    var vmd5 = vr.stdout.trim().split(' ')[0]
    if (vmd5 !== cviMd5) throw new Error('.so校验失败')
    addLog('校验通过 ✓')
    
    // 移动到 /userdisk
    var finalPath = SCAN_DIR + '/' + outName
    await shell('cp "' + outPath + '" "' + finalPath + '"')
    
    progress = 100
    resultInfo = outName + ' (' + fmtSize(outSz) + ')'
    state = 'result'
    portSuccess = true
    addLog('完成! 保存到: ' + finalPath)
    
  } catch (e) {
    errorMsg = e.message || String(e)
    portSuccess = false
    state = 'result'
    addLog('失败: ' + errorMsg)
  }
  
  render()
}

// ===== 渲染 =====
var rootEl = null

function initUI() {
  // 用 falcon 的 API 创建基础视图
  // 这里我们假设页面根元素已经存在
  rootEl = $falcon.page.getRootView()
  
  // 注册按键事件
  $falcon.on('keydown', function(e) {
    handleKey(e.keyCode || e.code)
  })
  
  // 初始渲染
  render()
  
  // 启动扫描
  setTimeout(scanFiles, 300)
}

function handleKey(key) {
  if (state === 'list') {
    if (key === 19 || key === 38) { // UP
      if (selectedIdx > 0) { selectedIdx--; render() }
    } else if (key === 20 || key === 40) { // DOWN
      if (selectedIdx < fileList.length - 1) { selectedIdx++; render() }
    } else if (key === 23 || key === 66 || key === 13) { // OK/ENTER
      if (fileList[selectedIdx]) {
        analyzeFile(fileList[selectedIdx])
      }
    } else if (key === 82 || key === 111) { // MENU/refresh
      scanFiles()
    }
  } else if (state === 'analyze') {
    if (key === 4 || key === 29 || key === 27) { // BACK
      state = 'list'; render()
    } else if ((key === 23 || key === 66 || key === 13) && analyzeResult && analyzeResult.canPort) {
      doPort(fileList[selectedIdx])
    }
  } else if (state === 'result') {
    if (key === 4 || key === 29 || key === 27) { // BACK
      state = 'list'; render()
    }
  }
}

function render() {
  if (!rootEl) return
  
  // 构建文本内容
  var lines = []
  
  if (state === 'scanning') {
    lines.push('=== CVI移植工具 ===')
    lines.push('')
    lines.push('扫描中...')
  } else if (state === 'list') {
    lines.push('=== CVI移植工具 (' + fileList.length + '个) ===')
    lines.push('')
    if (fileList.length === 0) {
      lines.push('未找到.amr文件')
      lines.push('请放到/userdisk目录')
    } else {
      var start = Math.max(0, selectedIdx - 3)
      var end = Math.min(fileList.length, start + 7)
      for (var i = start; i < end; i++) {
        var f = fileList[i]
        var prefix = (i === selectedIdx) ? '> ' : '  '
        var name = f.name
        if (name.length > 24) name = name.substring(0, 21) + '...'
        lines.push(prefix + name + ' ' + f.sizeStr)
      }
    }
    lines.push('')
    lines.push('↑↓选择 OK确定 MENU刷新')
  } else if (state === 'analyzing') {
    lines.push('=== 分析中 ===')
    lines.push('')
    lines.push('请稍候...')
  } else if (state === 'analyze' && analyzeResult) {
    lines.push('=== ' + analyzeResult.appName + ' ===')
    lines.push('')
    lines.push('版本: ' + analyzeResult.version)
    lines.push('架构: ' + analyzeResult.soArch)
    lines.push('')
    if (analyzeResult.canPort) {
      lines.push('[可移植] ✓')
      lines.push('按OK开始移植')
    } else {
      lines.push('[不可移植] ✗')
      lines.push(analyzeResult.reason)
    }
    lines.push('')
    lines.push('←返回')
  } else if (state === 'porting') {
    lines.push('=== 移植中 ' + progress + '% ===')
    lines.push('')
    // 显示日志最后几行
    var startLine = Math.max(0, logLines.length - 8)
    for (var j = startLine; j < logLines.length; j++) {
      lines.push(logLines[j])
    }
  } else if (state === 'result') {
    if (portSuccess) {
      lines.push('=== 移植成功! ===')
      lines.push('')
      lines.push(resultInfo)
      lines.push('')
      lines.push('已保存到/userdisk')
    } else {
      lines.push('=== 移植失败 ===')
      lines.push('')
      lines.push(errorMsg)
    }
    lines.push('')
    lines.push('←返回列表')
  }
  
  // 状态栏
  lines.push('')
  if (!cviSoReady) {
    lines.push('⚠ CVI .so未就绪')
  }
  
  // 更新文本
  // 假设我们有一个 text 元素用于显示
  // 实际实现需要根据 falcon API 调整
  var textEl = document.getElementById('main_text')
  if (textEl) {
    textEl.setText(lines.join('\n'))
  }
}

// ===== 导出 =====
// 作为 Vue 组件导出（供 falcon 框架使用）
var __indexComponent = {
  name: 'index',
  data: function() {
    return { textContent: '加载中...' }
  },
  mounted: function() {
    initUI()
  },
  render: function() {
    // 空 render，由 JS 直接操作 DOM
    return null
  }
}

// 兼容旧的 main() 入口
globalThis.main = function() {
  return 'CVI移植工具 v1.0'
}
